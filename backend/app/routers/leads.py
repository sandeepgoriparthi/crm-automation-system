from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from app.database import get_db
from app.models.lead import Lead, LeadSource, LeadStatus
from app.workflows.engine import WorkflowEngine

router = APIRouter()


class LeadCreate(BaseModel):
    email: EmailStr
    name: str
    phone: Optional[str] = None
    company: Optional[str] = None
    source: Optional[str] = "manual"
    status: Optional[str] = "new"
    score: Optional[int] = 0
    tags: Optional[str] = ""
    owner: Optional[str] = None


class LeadUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    status: Optional[str] = None
    score: Optional[int] = None
    tags: Optional[str] = None
    owner: Optional[str] = None


class LeadScoreRequest(BaseModel):
    auto_score: bool = True
    manual_score: Optional[int] = None


@router.get("")
async def get_leads(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    source: Optional[str] = None,
    search: Optional[str] = None,
    min_score: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get all leads with optional filtering."""
    query = db.query(Lead)

    if status:
        try:
            query = query.filter(Lead.status == LeadStatus(status))
        except ValueError:
            pass

    if source:
        try:
            query = query.filter(Lead.source == LeadSource(source))
        except ValueError:
            pass

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (Lead.name.ilike(search_term)) |
            (Lead.email.ilike(search_term)) |
            (Lead.company.ilike(search_term))
        )

    if min_score is not None:
        query = query.filter(Lead.score >= min_score)

    total = query.count()
    leads = query.order_by(Lead.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "leads": [lead.to_dict() for lead in leads],
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/{lead_id}")
async def get_lead(lead_id: int, db: Session = Depends(get_db)):
    """Get a specific lead by ID."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead.to_dict()


@router.post("")
async def create_lead(lead_data: LeadCreate, db: Session = Depends(get_db)):
    """Create a new lead."""
    # Check for existing email
    existing = db.query(Lead).filter(Lead.email == lead_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Lead with this email already exists")

    try:
        source = LeadSource(lead_data.source) if lead_data.source else LeadSource.MANUAL
    except ValueError:
        source = LeadSource.MANUAL

    try:
        status = LeadStatus(lead_data.status) if lead_data.status else LeadStatus.NEW
    except ValueError:
        status = LeadStatus.NEW

    lead = Lead(
        email=lead_data.email,
        name=lead_data.name,
        phone=lead_data.phone,
        company=lead_data.company,
        source=source,
        status=status,
        score=lead_data.score or 0,
        tags=lead_data.tags or "",
        owner=lead_data.owner
    )

    db.add(lead)
    db.commit()
    db.refresh(lead)

    # Trigger workflows for new lead
    engine = WorkflowEngine(db)
    await engine.process_event("created", lead, {"event": "created"})

    return lead.to_dict()


@router.put("/{lead_id}")
async def update_lead(
    lead_id: int,
    lead_data: LeadUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing lead."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    old_values = lead.to_dict()
    changed_fields = []

    if lead_data.name is not None:
        lead.name = lead_data.name
        changed_fields.append("name")

    if lead_data.phone is not None:
        lead.phone = lead_data.phone
        changed_fields.append("phone")

    if lead_data.company is not None:
        lead.company = lead_data.company
        changed_fields.append("company")

    if lead_data.status is not None:
        try:
            lead.status = LeadStatus(lead_data.status)
            changed_fields.append("status")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid status")

    if lead_data.score is not None:
        lead.score = lead_data.score
        changed_fields.append("score")

    if lead_data.tags is not None:
        lead.tags = lead_data.tags
        changed_fields.append("tags")

    if lead_data.owner is not None:
        lead.owner = lead_data.owner
        changed_fields.append("owner")

    lead.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(lead)

    # Trigger workflows for updated lead
    engine = WorkflowEngine(db)
    await engine.process_event("updated", lead, {
        "event": "updated",
        "changed_fields": changed_fields,
        "old_values": old_values
    })

    return lead.to_dict()


@router.delete("/{lead_id}")
async def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    """Delete a lead."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    db.delete(lead)
    db.commit()

    return {"message": "Lead deleted successfully"}


@router.post("/{lead_id}/score")
async def score_lead(
    lead_id: int,
    request: LeadScoreRequest,
    db: Session = Depends(get_db)
):
    """Calculate or set lead score."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    old_score = lead.score

    if request.auto_score:
        engine = WorkflowEngine(db)
        new_score = await engine.evaluate_lead_score(lead)
        lead.score = new_score
    elif request.manual_score is not None:
        lead.score = max(0, min(100, request.manual_score))

    lead.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(lead)

    # Trigger score threshold workflows if score increased significantly
    if lead.score >= 80 and old_score < 80:
        engine = WorkflowEngine(db)
        await engine.process_event("updated", lead, {
            "event": "updated",
            "changed_fields": ["score"],
            "old_values": {"score": old_score}
        })

    return {
        "lead_id": lead.id,
        "old_score": old_score,
        "new_score": lead.score,
        "method": "auto" if request.auto_score else "manual"
    }


@router.get("/stats/by-status")
async def get_leads_by_status(db: Session = Depends(get_db)):
    """Get lead count grouped by status."""
    from sqlalchemy import func

    results = db.query(
        Lead.status,
        func.count(Lead.id).label("count")
    ).group_by(Lead.status).all()

    return {
        "stats": [
            {"status": r.status.value if r.status else "unknown", "count": r.count}
            for r in results
        ]
    }


@router.get("/stats/by-source")
async def get_leads_by_source(db: Session = Depends(get_db)):
    """Get lead count grouped by source."""
    from sqlalchemy import func

    results = db.query(
        Lead.source,
        func.count(Lead.id).label("count")
    ).group_by(Lead.source).all()

    return {
        "stats": [
            {"source": r.source.value if r.source else "unknown", "count": r.count}
            for r in results
        ]
    }
