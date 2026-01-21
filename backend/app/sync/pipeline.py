import asyncio
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models.lead import Lead, LeadSource
from app.models.sync_log import SyncLog, SyncStatus
from app.mock_apis.zoho_crm import zoho_client
from app.mock_apis.gohighlevel import ghl_client
from app.sync.conflict_resolver import ConflictResolver, ConflictStrategy


class SyncPipeline:
    """
    Orchestrates data synchronization between platforms.
    """

    def __init__(
        self,
        db: Session,
        conflict_strategy: ConflictStrategy = ConflictStrategy.LAST_WRITE_WINS
    ):
        self.db = db
        self.conflict_resolver = ConflictResolver(conflict_strategy)
        self.max_retries = 3
        self.retry_delay_base = 1.0  # seconds

    async def sync_from_platform(
        self,
        source_platform: str,
        target_platform: str = "local"
    ) -> SyncLog:
        """
        Sync leads from external platform to local database.

        Args:
            source_platform: Platform to sync from (zoho, gohighlevel)
            target_platform: Target platform (local by default)

        Returns:
            SyncLog with sync results
        """
        sync_log = SyncLog(
            source_platform=source_platform,
            target_platform=target_platform,
            record_type="lead",
            status=SyncStatus.IN_PROGRESS
        )
        self.db.add(sync_log)
        self.db.commit()

        try:
            if source_platform == "zoho":
                records = await self._fetch_zoho_leads()
            elif source_platform == "gohighlevel":
                records = await self._fetch_ghl_contacts()
            else:
                raise ValueError(f"Unknown platform: {source_platform}")

            sync_log.records_processed = len(records)

            for record in records:
                result = await self._process_incoming_record(
                    record, source_platform
                )
                if result == "created":
                    sync_log.records_created += 1
                elif result == "updated":
                    sync_log.records_updated += 1
                elif result == "failed":
                    sync_log.records_failed += 1

            sync_log.status = SyncStatus.SUCCESS
            sync_log.completed_at = datetime.utcnow()

        except Exception as e:
            sync_log.status = SyncStatus.FAILED
            sync_log.error_message = str(e)
            sync_log.completed_at = datetime.utcnow()

        self.db.commit()
        return sync_log

    async def sync_to_platform(
        self,
        target_platform: str,
        lead_ids: Optional[list] = None
    ) -> SyncLog:
        """
        Sync leads from local database to external platform.

        Args:
            target_platform: Platform to sync to (zoho, gohighlevel)
            lead_ids: Specific lead IDs to sync (None = all unsynced)

        Returns:
            SyncLog with sync results
        """
        sync_log = SyncLog(
            source_platform="local",
            target_platform=target_platform,
            record_type="lead",
            status=SyncStatus.IN_PROGRESS
        )
        self.db.add(sync_log)
        self.db.commit()

        try:
            # Get leads to sync
            if lead_ids:
                leads = self.db.query(Lead).filter(Lead.id.in_(lead_ids)).all()
            else:
                # Get leads not yet synced or updated since last sync
                leads = self.db.query(Lead).filter(
                    (Lead.synced_at == None) |
                    (Lead.updated_at > Lead.synced_at)
                ).limit(100).all()

            sync_log.records_processed = len(leads)

            for lead in leads:
                result = await self._sync_lead_to_platform(lead, target_platform)
                if result == "created":
                    sync_log.records_created += 1
                elif result == "updated":
                    sync_log.records_updated += 1
                elif result == "failed":
                    sync_log.records_failed += 1

            sync_log.status = SyncStatus.SUCCESS
            sync_log.completed_at = datetime.utcnow()

        except Exception as e:
            sync_log.status = SyncStatus.FAILED
            sync_log.error_message = str(e)
            sync_log.completed_at = datetime.utcnow()

        self.db.commit()
        return sync_log

    async def bidirectional_sync(
        self,
        platform: str
    ) -> dict:
        """
        Perform bidirectional sync between local and platform.

        Args:
            platform: Platform to sync with

        Returns:
            Dict with both sync results
        """
        # First pull from platform
        incoming_log = await self.sync_from_platform(platform, "local")

        # Then push to platform
        outgoing_log = await self.sync_to_platform(platform)

        return {
            "incoming": incoming_log.to_dict(),
            "outgoing": outgoing_log.to_dict(),
            "total_processed": (
                incoming_log.records_processed +
                outgoing_log.records_processed
            ),
            "total_created": (
                incoming_log.records_created +
                outgoing_log.records_created
            ),
            "total_updated": (
                incoming_log.records_updated +
                outgoing_log.records_updated
            ),
            "total_failed": (
                incoming_log.records_failed +
                outgoing_log.records_failed
            )
        }

    async def _fetch_zoho_leads(self) -> list:
        """Fetch leads from Zoho with retry logic."""
        for attempt in range(self.max_retries):
            try:
                result = await zoho_client.get_leads(page=1, per_page=100)
                return result.get("data", [])
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(self.retry_delay_base * (2 ** attempt))
        return []

    async def _fetch_ghl_contacts(self) -> list:
        """Fetch contacts from GoHighLevel with retry logic."""
        for attempt in range(self.max_retries):
            try:
                result = await ghl_client.get_contacts(page=1, limit=100)
                return result.get("contacts", [])
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(self.retry_delay_base * (2 ** attempt))
        return []

    async def _process_incoming_record(
        self,
        record: dict,
        source_platform: str
    ) -> str:
        """
        Process an incoming record from external platform.

        Returns: "created", "updated", or "failed"
        """
        try:
            # Normalize record to common format
            normalized = self._normalize_record(record, source_platform)
            email = normalized.get("email")

            if not email:
                return "failed"

            # Check if lead exists
            existing_lead = self.db.query(Lead).filter(
                Lead.email == email
            ).first()

            if existing_lead:
                # Resolve conflicts and update
                existing_dict = existing_lead.to_dict()
                resolution = self.conflict_resolver.resolve_record(
                    normalized, existing_dict
                )

                resolved = resolution["resolved_record"]
                if resolved.get("name"):
                    existing_lead.name = resolved["name"]
                if resolved.get("phone"):
                    existing_lead.phone = resolved["phone"]
                if resolved.get("company"):
                    existing_lead.company = resolved["company"]

                existing_lead.updated_at = datetime.utcnow()
                existing_lead.synced_at = datetime.utcnow()
                self.db.commit()
                return "updated"
            else:
                # Create new lead
                source_enum = {
                    "zoho": LeadSource.ZOHO,
                    "gohighlevel": LeadSource.GOHIGHLEVEL
                }.get(source_platform, LeadSource.MANUAL)

                new_lead = Lead(
                    email=email,
                    name=normalized.get("name", "Unknown"),
                    phone=normalized.get("phone"),
                    company=normalized.get("company"),
                    source=source_enum,
                    external_id=normalized.get("external_id"),
                    synced_at=datetime.utcnow()
                )
                self.db.add(new_lead)
                self.db.commit()
                return "created"

        except Exception as e:
            self.db.rollback()
            return "failed"

    async def _sync_lead_to_platform(
        self,
        lead: Lead,
        target_platform: str
    ) -> str:
        """
        Sync a single lead to external platform.

        Returns: "created", "updated", or "failed"
        """
        lead_data = {
            "first_name": lead.name.split()[0] if lead.name else "",
            "last_name": lead.name.split()[-1] if lead.name and " " in lead.name else "",
            "email": lead.email,
            "phone": lead.phone,
            "company": lead.company,
            "status": lead.status.value if lead.status else "new",
            "score": lead.score
        }

        for attempt in range(self.max_retries):
            try:
                if target_platform == "zoho":
                    if lead.external_id and lead.external_id.startswith("zoho_"):
                        await zoho_client.update_lead(lead.external_id, lead_data)
                        result = "updated"
                    else:
                        response = await zoho_client.create_lead(lead_data)
                        external_id = response.get("data", [{}])[0].get("details", {}).get("id")
                        if external_id:
                            lead.external_id = external_id
                        result = "created"

                elif target_platform == "gohighlevel":
                    if lead.external_id and lead.external_id.startswith("ghl_"):
                        await ghl_client.update_contact(lead.external_id, lead_data)
                        result = "updated"
                    else:
                        response = await ghl_client.create_contact(lead_data)
                        external_id = response.get("contact", {}).get("id")
                        if external_id:
                            lead.external_id = external_id
                        result = "created"
                else:
                    return "failed"

                lead.synced_at = datetime.utcnow()
                self.db.commit()
                return result

            except Exception as e:
                if attempt == self.max_retries - 1:
                    return "failed"
                await asyncio.sleep(self.retry_delay_base * (2 ** attempt))

        return "failed"

    def _normalize_record(self, record: dict, source_platform: str) -> dict:
        """Normalize record from various platforms to common format."""
        if source_platform == "zoho":
            first_name = record.get("First_Name", "")
            last_name = record.get("Last_Name", "")
            return {
                "email": record.get("Email"),
                "name": f"{first_name} {last_name}".strip() or "Unknown",
                "phone": record.get("Phone"),
                "company": record.get("Company"),
                "external_id": record.get("id"),
                "updated_at": record.get("Modified_Time")
            }

        elif source_platform == "gohighlevel":
            first_name = record.get("firstName", "")
            last_name = record.get("lastName", "")
            return {
                "email": record.get("email"),
                "name": f"{first_name} {last_name}".strip() or "Unknown",
                "phone": record.get("phone"),
                "company": record.get("companyName"),
                "external_id": record.get("id"),
                "updated_at": record.get("dateUpdated")
            }

        return record

    def get_sync_status(self) -> dict:
        """Get current sync status and statistics."""
        recent_logs = self.db.query(SyncLog).order_by(
            SyncLog.created_at.desc()
        ).limit(10).all()

        total_synced = self.db.query(Lead).filter(
            Lead.synced_at != None
        ).count()

        pending_sync = self.db.query(Lead).filter(
            (Lead.synced_at == None) |
            (Lead.updated_at > Lead.synced_at)
        ).count()

        last_sync = recent_logs[0] if recent_logs else None

        return {
            "total_synced_leads": total_synced,
            "pending_sync": pending_sync,
            "last_sync": last_sync.to_dict() if last_sync else None,
            "recent_syncs": [log.to_dict() for log in recent_logs]
        }
