from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.sync_log import SyncLog, SyncStatus
from app.sync.pipeline import SyncPipeline
from app.sync.conflict_resolver import ConflictStrategy

router = APIRouter()


class SyncRequest(BaseModel):
    source_platform: str
    target_platform: str = "local"
    conflict_strategy: Optional[str] = "last_write_wins"
    lead_ids: Optional[List[int]] = None


class BidirectionalSyncRequest(BaseModel):
    platform: str
    conflict_strategy: Optional[str] = "last_write_wins"


@router.post("/run")
async def run_sync(request: SyncRequest, db: Session = Depends(get_db)):
    """
    Run a sync operation between platforms.

    Valid platforms: zoho, gohighlevel, local
    """
    valid_platforms = ["zoho", "gohighlevel", "local"]

    if request.source_platform not in valid_platforms:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid source platform. Valid: {valid_platforms}"
        )

    if request.target_platform not in valid_platforms:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid target platform. Valid: {valid_platforms}"
        )

    try:
        strategy = ConflictStrategy(request.conflict_strategy)
    except ValueError:
        strategy = ConflictStrategy.LAST_WRITE_WINS

    pipeline = SyncPipeline(db, conflict_strategy=strategy)

    if request.source_platform == "local":
        # Sync from local to external platform
        sync_log = await pipeline.sync_to_platform(
            request.target_platform,
            lead_ids=request.lead_ids
        )
    else:
        # Sync from external platform to local
        sync_log = await pipeline.sync_from_platform(
            request.source_platform,
            request.target_platform
        )

    return sync_log.to_dict()


@router.post("/bidirectional")
async def run_bidirectional_sync(
    request: BidirectionalSyncRequest,
    db: Session = Depends(get_db)
):
    """
    Run bidirectional sync with a platform.

    This will:
    1. Pull new/updated records from the platform
    2. Push local changes to the platform
    """
    valid_platforms = ["zoho", "gohighlevel"]

    if request.platform not in valid_platforms:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid platform. Valid: {valid_platforms}"
        )

    try:
        strategy = ConflictStrategy(request.conflict_strategy)
    except ValueError:
        strategy = ConflictStrategy.LAST_WRITE_WINS

    pipeline = SyncPipeline(db, conflict_strategy=strategy)
    result = await pipeline.bidirectional_sync(request.platform)

    return result


@router.get("/logs")
async def get_sync_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    platform: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get sync logs with optional filtering."""
    query = db.query(SyncLog)

    if status:
        try:
            query = query.filter(SyncLog.status == SyncStatus(status))
        except ValueError:
            pass

    if platform:
        query = query.filter(
            (SyncLog.source_platform == platform) |
            (SyncLog.target_platform == platform)
        )

    total = query.count()
    logs = query.order_by(SyncLog.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "logs": [log.to_dict() for log in logs],
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/logs/{log_id}")
async def get_sync_log(log_id: int, db: Session = Depends(get_db)):
    """Get a specific sync log by ID."""
    log = db.query(SyncLog).filter(SyncLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Sync log not found")
    return log.to_dict()


@router.get("/status")
async def get_sync_status(db: Session = Depends(get_db)):
    """Get current sync status and statistics."""
    pipeline = SyncPipeline(db)
    return pipeline.get_sync_status()


@router.get("/platforms")
async def get_platforms():
    """Get available sync platforms."""
    return {
        "platforms": [
            {
                "id": "zoho",
                "name": "Zoho CRM",
                "description": "Sync leads with Zoho CRM",
                "supported_operations": ["import", "export", "bidirectional"]
            },
            {
                "id": "gohighlevel",
                "name": "GoHighLevel",
                "description": "Sync contacts with GoHighLevel",
                "supported_operations": ["import", "export", "bidirectional"]
            }
        ]
    }


@router.get("/strategies")
async def get_conflict_strategies():
    """Get available conflict resolution strategies."""
    return {
        "strategies": [
            {
                "value": "last_write_wins",
                "label": "Last Write Wins",
                "description": "Most recently updated record wins"
            },
            {
                "value": "source_wins",
                "label": "Source Wins",
                "description": "Source platform record always wins"
            },
            {
                "value": "target_wins",
                "label": "Target Wins",
                "description": "Target platform record always wins"
            },
            {
                "value": "merge",
                "label": "Merge",
                "description": "Merge non-conflicting fields, use source for conflicts"
            },
            {
                "value": "manual",
                "label": "Manual Review",
                "description": "Flag conflicts for manual resolution"
            }
        ]
    }


@router.delete("/logs/{log_id}")
async def delete_sync_log(log_id: int, db: Session = Depends(get_db)):
    """Delete a sync log."""
    log = db.query(SyncLog).filter(SyncLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Sync log not found")

    db.delete(log)
    db.commit()

    return {"message": "Sync log deleted successfully"}


@router.get("/stats")
async def get_sync_stats(db: Session = Depends(get_db)):
    """Get sync statistics."""
    from sqlalchemy import func

    total_syncs = db.query(SyncLog).count()

    successful_syncs = db.query(SyncLog).filter(
        SyncLog.status == SyncStatus.SUCCESS
    ).count()

    failed_syncs = db.query(SyncLog).filter(
        SyncLog.status == SyncStatus.FAILED
    ).count()

    records_synced = db.query(func.sum(SyncLog.records_processed)).scalar() or 0

    # Get syncs by platform
    platform_stats = db.query(
        SyncLog.source_platform,
        func.count(SyncLog.id).label("count")
    ).group_by(SyncLog.source_platform).all()

    return {
        "total_syncs": total_syncs,
        "successful_syncs": successful_syncs,
        "failed_syncs": failed_syncs,
        "total_records_processed": records_synced,
        "success_rate": round(successful_syncs / total_syncs * 100, 1) if total_syncs > 0 else 0,
        "by_platform": [
            {"platform": stat.source_platform, "count": stat.count}
            for stat in platform_stats
        ]
    }
