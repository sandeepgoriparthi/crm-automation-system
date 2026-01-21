from typing import Any
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.lead import Lead, LeadStatus
from app.mock_apis.email_platform import email_client
from app.mock_apis.zoho_crm import zoho_client
from app.mock_apis.gohighlevel import ghl_client


class ActionExecutor:
    """Executes workflow actions on leads."""

    def __init__(self, db: Session):
        self.db = db
        self._action_log: list = []

    async def execute(self, action: dict, lead: Lead) -> dict:
        """
        Execute a single workflow action.

        Args:
            action: Action definition with type and params
            lead: Lead to execute action on

        Returns:
            Result dict with success status and details
        """
        action_type = action.get("type")
        params = action.get("params", {})

        try:
            if action_type == "update_status":
                return await self._update_status(lead, params)

            elif action_type == "update_score":
                return await self._update_score(lead, params)

            elif action_type == "assign_owner":
                return await self._assign_owner(lead, params)

            elif action_type == "add_tag":
                return await self._add_tag(lead, params)

            elif action_type == "remove_tag":
                return await self._remove_tag(lead, params)

            elif action_type == "send_email":
                return await self._send_email(lead, params)

            elif action_type == "sync_to_platform":
                return await self._sync_to_platform(lead, params)

            elif action_type == "create_task":
                return await self._create_task(lead, params)

            elif action_type == "notify":
                return await self._notify(lead, params)

            else:
                return {
                    "success": False,
                    "error": f"Unknown action type: {action_type}"
                }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _update_status(self, lead: Lead, params: dict) -> dict:
        """Update lead status."""
        new_status = params.get("status")
        if not new_status:
            return {"success": False, "error": "No status provided"}

        try:
            lead.status = LeadStatus(new_status)
            lead.updated_at = datetime.utcnow()
            self.db.commit()

            self._log_action("update_status", lead.id, {"new_status": new_status})
            return {"success": True, "action": "update_status", "new_status": new_status}

        except ValueError:
            return {"success": False, "error": f"Invalid status: {new_status}"}

    async def _update_score(self, lead: Lead, params: dict) -> dict:
        """Update lead score."""
        operation = params.get("operation", "set")
        value = params.get("value", 0)

        old_score = lead.score

        if operation == "set":
            lead.score = value
        elif operation == "add":
            lead.score = min(100, lead.score + value)
        elif operation == "subtract":
            lead.score = max(0, lead.score - value)
        else:
            return {"success": False, "error": f"Invalid operation: {operation}"}

        lead.updated_at = datetime.utcnow()
        self.db.commit()

        self._log_action("update_score", lead.id, {
            "old_score": old_score,
            "new_score": lead.score,
            "operation": operation
        })

        return {
            "success": True,
            "action": "update_score",
            "old_score": old_score,
            "new_score": lead.score
        }

    async def _assign_owner(self, lead: Lead, params: dict) -> dict:
        """Assign lead to an owner."""
        owner = params.get("owner")
        if not owner:
            return {"success": False, "error": "No owner provided"}

        lead.owner = owner
        lead.updated_at = datetime.utcnow()
        self.db.commit()

        self._log_action("assign_owner", lead.id, {"owner": owner})
        return {"success": True, "action": "assign_owner", "owner": owner}

    async def _add_tag(self, lead: Lead, params: dict) -> dict:
        """Add tag to lead."""
        tag = params.get("tag")
        if not tag:
            return {"success": False, "error": "No tag provided"}

        current_tags = lead.tags.split(",") if lead.tags else []
        current_tags = [t.strip() for t in current_tags if t.strip()]

        if tag not in current_tags:
            current_tags.append(tag)
            lead.tags = ",".join(current_tags)
            lead.updated_at = datetime.utcnow()
            self.db.commit()

        self._log_action("add_tag", lead.id, {"tag": tag})
        return {"success": True, "action": "add_tag", "tag": tag}

    async def _remove_tag(self, lead: Lead, params: dict) -> dict:
        """Remove tag from lead."""
        tag = params.get("tag")
        if not tag:
            return {"success": False, "error": "No tag provided"}

        current_tags = lead.tags.split(",") if lead.tags else []
        current_tags = [t.strip() for t in current_tags if t.strip()]

        if tag in current_tags:
            current_tags.remove(tag)
            lead.tags = ",".join(current_tags)
            lead.updated_at = datetime.utcnow()
            self.db.commit()

        self._log_action("remove_tag", lead.id, {"tag": tag})
        return {"success": True, "action": "remove_tag", "tag": tag}

    async def _send_email(self, lead: Lead, params: dict) -> dict:
        """Send email to lead."""
        template_id = params.get("template_id")
        if not template_id:
            return {"success": False, "error": "No template_id provided"}

        if not lead.email:
            return {"success": False, "error": "Lead has no email"}

        # Build template variables from lead data
        name_parts = lead.name.split() if lead.name else [""]
        variables = {
            "first_name": name_parts[0],
            "last_name": name_parts[-1] if len(name_parts) > 1 else "",
            "lead_name": lead.name,
            "company": lead.company or "your company",
            "company_name": "CRM Automation Demo",
            "score": lead.score
        }
        variables.update(params.get("variables", {}))

        result = await email_client.send_email(
            to_email=lead.email,
            template_id=template_id,
            variables=variables
        )

        self._log_action("send_email", lead.id, {
            "template_id": template_id,
            "result": result
        })

        return {
            "success": result.get("success", False),
            "action": "send_email",
            "message_id": result.get("message_id")
        }

    async def _sync_to_platform(self, lead: Lead, params: dict) -> dict:
        """Sync lead to external platform."""
        platform = params.get("platform")
        if not platform:
            return {"success": False, "error": "No platform specified"}

        lead_data = {
            "first_name": lead.name.split()[0] if lead.name else "",
            "last_name": lead.name.split()[-1] if lead.name and " " in lead.name else "",
            "email": lead.email,
            "phone": lead.phone,
            "company": lead.company,
            "status": lead.status.value if lead.status else "new",
            "score": lead.score
        }

        try:
            if platform == "zoho":
                result = await zoho_client.create_lead(lead_data)
                external_id = result.get("data", [{}])[0].get("details", {}).get("id")

            elif platform == "gohighlevel":
                result = await ghl_client.create_contact(lead_data)
                external_id = result.get("contact", {}).get("id")

            else:
                return {"success": False, "error": f"Unknown platform: {platform}"}

            if external_id:
                lead.external_id = external_id
                lead.synced_at = datetime.utcnow()
                self.db.commit()

            self._log_action("sync_to_platform", lead.id, {
                "platform": platform,
                "external_id": external_id
            })

            return {
                "success": True,
                "action": "sync_to_platform",
                "platform": platform,
                "external_id": external_id
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _create_task(self, lead: Lead, params: dict) -> dict:
        """Create a follow-up task (simulated)."""
        task_type = params.get("task_type", "follow_up")
        description = params.get("description", f"Follow up with {lead.name}")
        due_days = params.get("due_days", 1)

        # In a real system, this would create a task in a task management system
        task = {
            "type": task_type,
            "description": description,
            "lead_id": lead.id,
            "due_days": due_days,
            "created": datetime.utcnow().isoformat()
        }

        self._log_action("create_task", lead.id, task)

        return {
            "success": True,
            "action": "create_task",
            "task": task
        }

    async def _notify(self, lead: Lead, params: dict) -> dict:
        """Send internal notification (simulated)."""
        channel = params.get("channel", "email")
        message = params.get("message", f"Notification for lead: {lead.name}")
        recipients = params.get("recipients", ["admin@company.com"])

        # In a real system, this would send notifications via Slack, email, etc.
        notification = {
            "channel": channel,
            "message": message,
            "recipients": recipients,
            "lead_id": lead.id,
            "sent": datetime.utcnow().isoformat()
        }

        self._log_action("notify", lead.id, notification)

        return {
            "success": True,
            "action": "notify",
            "notification": notification
        }

    def _log_action(self, action_type: str, lead_id: int, details: dict):
        """Log action execution for debugging/auditing."""
        self._action_log.append({
            "action_type": action_type,
            "lead_id": lead_id,
            "details": details,
            "timestamp": datetime.utcnow().isoformat()
        })

    def get_action_log(self) -> list:
        """Get action execution log."""
        return self._action_log
