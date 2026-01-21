from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.lead import Lead, LeadStatus, LeadSource
from app.models.workflow import Workflow
from app.models.sync_log import SyncLog, SyncStatus

router = APIRouter()


@router.get("/metrics")
async def get_metrics(db: Session = Depends(get_db)):
    """Get key dashboard metrics."""
    # Total leads
    total_leads = db.query(Lead).count()

    # Active leads (not converted or lost)
    active_leads = db.query(Lead).filter(
        Lead.status.notin_([LeadStatus.CONVERTED, LeadStatus.LOST])
    ).count()

    # Hot leads (score >= 80)
    hot_leads = db.query(Lead).filter(Lead.score >= 80).count()

    # Conversion rate
    converted_leads = db.query(Lead).filter(
        Lead.status == LeadStatus.CONVERTED
    ).count()
    conversion_rate = round(converted_leads / total_leads * 100, 1) if total_leads > 0 else 0

    # New leads this week
    week_ago = datetime.utcnow() - timedelta(days=7)
    new_this_week = db.query(Lead).filter(Lead.created_at >= week_ago).count()

    # Average score
    avg_score = db.query(func.avg(Lead.score)).scalar() or 0

    return {
        "total_leads": total_leads,
        "active_leads": active_leads,
        "hot_leads": hot_leads,
        "conversion_rate": conversion_rate,
        "new_this_week": new_this_week,
        "average_score": round(avg_score, 1),
        "converted_leads": converted_leads
    }


@router.get("/pipeline")
async def get_pipeline(db: Session = Depends(get_db)):
    """Get leads grouped by pipeline stage."""
    stages = [
        LeadStatus.NEW,
        LeadStatus.CONTACTED,
        LeadStatus.QUALIFIED,
        LeadStatus.CONVERTED,
        LeadStatus.LOST
    ]

    pipeline = []
    for status in stages:
        count = db.query(Lead).filter(Lead.status == status).count()
        value = db.query(func.sum(Lead.score)).filter(Lead.status == status).scalar() or 0

        pipeline.append({
            "status": status.value,
            "label": status.value.replace("_", " ").title(),
            "count": count,
            "value": value
        })

    return {"pipeline": pipeline}


@router.get("/activity")
async def get_activity(
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Get recent activity feed."""
    activities = []

    # Recent leads
    recent_leads = db.query(Lead).order_by(
        Lead.created_at.desc()
    ).limit(limit // 3).all()

    for lead in recent_leads:
        activities.append({
            "type": "lead_created",
            "message": f"New lead: {lead.name} ({lead.email})",
            "timestamp": lead.created_at.isoformat(),
            "data": {"lead_id": lead.id, "email": lead.email}
        })

    # Recent workflow executions
    recent_workflows = db.query(Workflow).filter(
        Workflow.last_run != None
    ).order_by(Workflow.last_run.desc()).limit(limit // 3).all()

    for wf in recent_workflows:
        activities.append({
            "type": "workflow_executed",
            "message": f"Workflow triggered: {wf.name}",
            "timestamp": wf.last_run.isoformat() if wf.last_run else None,
            "data": {"workflow_id": wf.id, "name": wf.name}
        })

    # Recent syncs
    recent_syncs = db.query(SyncLog).order_by(
        SyncLog.created_at.desc()
    ).limit(limit // 3).all()

    for sync in recent_syncs:
        status_emoji = "completed" if sync.status == SyncStatus.SUCCESS else "failed"
        activities.append({
            "type": "sync_completed",
            "message": f"Sync {status_emoji}: {sync.source_platform} -> {sync.target_platform} ({sync.records_processed} records)",
            "timestamp": sync.created_at.isoformat(),
            "data": {
                "sync_id": sync.id,
                "source": sync.source_platform,
                "target": sync.target_platform,
                "status": sync.status.value if sync.status else None
            }
        })

    # Sort all activities by timestamp
    activities.sort(key=lambda x: x["timestamp"] or "", reverse=True)

    return {"activities": activities[:limit]}


@router.get("/charts/conversion")
async def get_conversion_chart(db: Session = Depends(get_db)):
    """Get conversion funnel data for charts."""
    statuses = [
        ("New", LeadStatus.NEW),
        ("Contacted", LeadStatus.CONTACTED),
        ("Qualified", LeadStatus.QUALIFIED),
        ("Converted", LeadStatus.CONVERTED)
    ]

    data = []
    for label, status in statuses:
        count = db.query(Lead).filter(Lead.status == status).count()
        data.append({"stage": label, "count": count})

    return {"data": data}


@router.get("/charts/leads-by-source")
async def get_leads_by_source(db: Session = Depends(get_db)):
    """Get leads grouped by source for pie chart."""
    results = db.query(
        Lead.source,
        func.count(Lead.id).label("count")
    ).group_by(Lead.source).all()

    data = []
    colors = {
        "zoho": "#dc2626",
        "gohighlevel": "#2563eb",
        "manual": "#16a34a"
    }

    for result in results:
        source = result.source.value if result.source else "unknown"
        data.append({
            "source": source.title(),
            "count": result.count,
            "color": colors.get(source, "#6b7280")
        })

    return {"data": data}


@router.get("/charts/leads-over-time")
async def get_leads_over_time(
    days: int = 30,
    db: Session = Depends(get_db)
):
    """Get leads created over time for line chart."""
    start_date = datetime.utcnow() - timedelta(days=days)

    # Get daily counts
    data = []
    for i in range(days):
        date = start_date + timedelta(days=i)
        next_date = date + timedelta(days=1)

        count = db.query(Lead).filter(
            Lead.created_at >= date,
            Lead.created_at < next_date
        ).count()

        data.append({
            "date": date.strftime("%Y-%m-%d"),
            "count": count
        })

    return {"data": data, "days": days}


@router.get("/charts/score-distribution")
async def get_score_distribution(db: Session = Depends(get_db)):
    """Get lead score distribution for histogram."""
    ranges = [
        (0, 20, "0-20"),
        (20, 40, "20-40"),
        (40, 60, "40-60"),
        (60, 80, "60-80"),
        (80, 101, "80-100")
    ]

    data = []
    for min_score, max_score, label in ranges:
        count = db.query(Lead).filter(
            Lead.score >= min_score,
            Lead.score < max_score
        ).count()
        data.append({"range": label, "count": count})

    return {"data": data}


@router.get("/workflows/summary")
async def get_workflows_summary(db: Session = Depends(get_db)):
    """Get workflow execution summary."""
    total_workflows = db.query(Workflow).count()
    active_workflows = db.query(Workflow).filter(Workflow.is_active == True).count()

    total_executions = db.query(func.sum(Workflow.execution_count)).scalar() or 0

    # Most active workflows
    top_workflows = db.query(Workflow).order_by(
        Workflow.execution_count.desc()
    ).limit(5).all()

    return {
        "total_workflows": total_workflows,
        "active_workflows": active_workflows,
        "total_executions": total_executions,
        "top_workflows": [
            {
                "id": w.id,
                "name": w.name,
                "executions": w.execution_count,
                "last_run": w.last_run.isoformat() if w.last_run else None
            }
            for w in top_workflows
        ]
    }


@router.get("/sync/summary")
async def get_sync_summary(db: Session = Depends(get_db)):
    """Get sync operations summary."""
    total_syncs = db.query(SyncLog).count()
    successful_syncs = db.query(SyncLog).filter(
        SyncLog.status == SyncStatus.SUCCESS
    ).count()

    total_records = db.query(func.sum(SyncLog.records_processed)).scalar() or 0

    # Recent sync status
    recent_syncs = db.query(SyncLog).order_by(
        SyncLog.created_at.desc()
    ).limit(5).all()

    return {
        "total_syncs": total_syncs,
        "successful_syncs": successful_syncs,
        "success_rate": round(successful_syncs / total_syncs * 100, 1) if total_syncs > 0 else 0,
        "total_records_synced": total_records,
        "recent_syncs": [sync.to_dict() for sync in recent_syncs]
    }
