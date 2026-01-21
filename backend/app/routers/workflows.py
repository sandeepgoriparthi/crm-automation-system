from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.lead import Lead
from app.models.workflow import Workflow, TriggerType
from app.workflows.engine import WorkflowEngine, get_default_workflows

router = APIRouter()


class WorkflowCreate(BaseModel):
    name: str
    description: Optional[str] = None
    trigger_type: str
    conditions: Optional[dict] = {}
    actions: Optional[List[dict]] = []
    is_active: Optional[bool] = True


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    conditions: Optional[dict] = None
    actions: Optional[List[dict]] = None
    is_active: Optional[bool] = None


@router.get("")
async def get_workflows(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    active_only: bool = False,
    db: Session = Depends(get_db)
):
    """Get all workflows."""
    query = db.query(Workflow)

    if active_only:
        query = query.filter(Workflow.is_active == True)

    total = query.count()
    workflows = query.order_by(Workflow.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "workflows": [w.to_dict() for w in workflows],
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/{workflow_id}")
async def get_workflow(workflow_id: int, db: Session = Depends(get_db)):
    """Get a specific workflow by ID."""
    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow.to_dict()


@router.post("")
async def create_workflow(
    workflow_data: WorkflowCreate,
    db: Session = Depends(get_db)
):
    """Create a new workflow."""
    try:
        trigger_type = TriggerType(workflow_data.trigger_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid trigger type. Valid types: {[t.value for t in TriggerType]}"
        )

    workflow = Workflow(
        name=workflow_data.name,
        description=workflow_data.description,
        trigger_type=trigger_type,
        is_active=workflow_data.is_active
    )
    workflow.set_conditions(workflow_data.conditions or {})
    workflow.set_actions(workflow_data.actions or [])

    db.add(workflow)
    db.commit()
    db.refresh(workflow)

    return workflow.to_dict()


@router.put("/{workflow_id}")
async def update_workflow(
    workflow_id: int,
    workflow_data: WorkflowUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing workflow."""
    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    if workflow_data.name is not None:
        workflow.name = workflow_data.name

    if workflow_data.description is not None:
        workflow.description = workflow_data.description

    if workflow_data.conditions is not None:
        workflow.set_conditions(workflow_data.conditions)

    if workflow_data.actions is not None:
        workflow.set_actions(workflow_data.actions)

    if workflow_data.is_active is not None:
        workflow.is_active = workflow_data.is_active

    workflow.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(workflow)

    return workflow.to_dict()


@router.delete("/{workflow_id}")
async def delete_workflow(workflow_id: int, db: Session = Depends(get_db)):
    """Delete a workflow."""
    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    db.delete(workflow)
    db.commit()

    return {"message": "Workflow deleted successfully"}


@router.put("/{workflow_id}/toggle")
async def toggle_workflow(workflow_id: int, db: Session = Depends(get_db)):
    """Toggle workflow active status."""
    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    workflow.is_active = not workflow.is_active
    workflow.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(workflow)

    return {
        "workflow_id": workflow.id,
        "is_active": workflow.is_active,
        "message": f"Workflow {'activated' if workflow.is_active else 'deactivated'}"
    }


@router.post("/{workflow_id}/execute")
async def execute_workflow(
    workflow_id: int,
    lead_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Manually execute a workflow on a specific lead or all matching leads."""
    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    engine = WorkflowEngine(db)

    if lead_id:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        result = await engine.execute_workflow(workflow, lead, force=True)
        return {
            "executed": True,
            "results": [result]
        }
    else:
        # Execute on all leads (limited)
        leads = db.query(Lead).limit(100).all()
        results = []

        for lead in leads:
            result = await engine.execute_workflow(workflow, lead, force=True)
            results.append(result)

        return {
            "executed": True,
            "leads_processed": len(leads),
            "results": results
        }


@router.post("/seed-defaults")
async def seed_default_workflows(db: Session = Depends(get_db)):
    """Seed default workflows if none exist."""
    existing_count = db.query(Workflow).count()

    if existing_count > 0:
        return {
            "message": "Workflows already exist",
            "existing_count": existing_count
        }

    default_workflows = get_default_workflows()
    created = []

    for wf_data in default_workflows:
        try:
            trigger_type = TriggerType(wf_data["trigger_type"])
        except ValueError:
            continue

        workflow = Workflow(
            name=wf_data["name"],
            description=wf_data.get("description"),
            trigger_type=trigger_type,
            is_active=True
        )
        workflow.set_conditions(wf_data.get("conditions", {}))
        workflow.set_actions(wf_data.get("actions", []))

        db.add(workflow)
        created.append(wf_data["name"])

    db.commit()

    return {
        "message": "Default workflows created",
        "created": created,
        "count": len(created)
    }


@router.get("/triggers/types")
async def get_trigger_types():
    """Get available trigger types."""
    return {
        "trigger_types": [
            {
                "value": t.value,
                "label": t.value.replace("_", " ").title(),
                "description": _get_trigger_description(t)
            }
            for t in TriggerType
        ]
    }


def _get_trigger_description(trigger_type: TriggerType) -> str:
    """Get description for trigger type."""
    descriptions = {
        TriggerType.LEAD_CREATED: "Fires when a new lead is created",
        TriggerType.LEAD_UPDATED: "Fires when any lead field is updated",
        TriggerType.SCORE_THRESHOLD: "Fires when lead score crosses a threshold",
        TriggerType.STATUS_CHANGED: "Fires when lead status changes",
        TriggerType.TIME_BASED: "Fires based on time conditions (e.g., stale leads)"
    }
    return descriptions.get(trigger_type, "")


@router.get("/actions/types")
async def get_action_types():
    """Get available action types."""
    return {
        "action_types": [
            {
                "value": "update_status",
                "label": "Update Status",
                "params": ["status"]
            },
            {
                "value": "update_score",
                "label": "Update Score",
                "params": ["operation", "value"]
            },
            {
                "value": "assign_owner",
                "label": "Assign Owner",
                "params": ["owner"]
            },
            {
                "value": "add_tag",
                "label": "Add Tag",
                "params": ["tag"]
            },
            {
                "value": "remove_tag",
                "label": "Remove Tag",
                "params": ["tag"]
            },
            {
                "value": "send_email",
                "label": "Send Email",
                "params": ["template_id", "variables"]
            },
            {
                "value": "sync_to_platform",
                "label": "Sync to Platform",
                "params": ["platform"]
            },
            {
                "value": "create_task",
                "label": "Create Task",
                "params": ["task_type", "description", "due_days"]
            },
            {
                "value": "notify",
                "label": "Send Notification",
                "params": ["channel", "message", "recipients"]
            }
        ]
    }
