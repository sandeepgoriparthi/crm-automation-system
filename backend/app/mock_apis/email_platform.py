import asyncio
import random
from datetime import datetime
from typing import Optional
import uuid


class EmailPlatformClient:
    """Mock Email Platform API client (simulates SendGrid/Mailchimp style API)."""

    def __init__(self, failure_rate: float = 0.02):
        self.failure_rate = failure_rate
        self._emails_sent: list = []
        self._templates: dict = {
            "welcome": {
                "id": "tmpl_welcome",
                "name": "Welcome Email",
                "subject": "Welcome to {{company_name}}!",
                "body": "Hi {{first_name}}, thanks for joining us!"
            },
            "follow_up": {
                "id": "tmpl_follow_up",
                "name": "Follow-up Email",
                "subject": "Following up on your interest",
                "body": "Hi {{first_name}}, just checking in..."
            },
            "hot_lead_alert": {
                "id": "tmpl_hot_lead",
                "name": "Hot Lead Alert",
                "subject": "Hot Lead Alert: {{lead_name}}",
                "body": "A lead has reached score {{score}}!"
            },
            "reactivation": {
                "id": "tmpl_reactivation",
                "name": "Reactivation Email",
                "subject": "We miss you, {{first_name}}!",
                "body": "It's been a while since we heard from you..."
            }
        }

    async def _simulate_latency(self):
        """Simulate realistic API latency."""
        await asyncio.sleep(random.uniform(0.03, 0.15))

    def _should_fail(self) -> bool:
        """Determine if request should fail based on failure rate."""
        return random.random() < self.failure_rate

    async def send_email(
        self,
        to_email: str,
        template_id: str,
        variables: Optional[dict] = None
    ) -> dict:
        """Send email using template."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Email delivery temporarily unavailable")

        template = None
        for tmpl in self._templates.values():
            if tmpl["id"] == template_id:
                template = tmpl
                break

        if not template:
            return {
                "success": False,
                "error": f"Template {template_id} not found"
            }

        email_id = str(uuid.uuid4())
        variables = variables or {}

        # Simulate template rendering
        subject = template["subject"]
        body = template["body"]
        for key, value in variables.items():
            subject = subject.replace(f"{{{{{key}}}}}", str(value))
            body = body.replace(f"{{{{{key}}}}}", str(value))

        email_record = {
            "id": email_id,
            "to": to_email,
            "template_id": template_id,
            "subject": subject,
            "status": "delivered",
            "sent_at": datetime.utcnow().isoformat()
        }

        self._emails_sent.append(email_record)

        return {
            "success": True,
            "message_id": email_id,
            "status": "queued"
        }

    async def send_raw_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        from_email: str = "noreply@crmautomation.demo"
    ) -> dict:
        """Send raw email without template."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Email delivery temporarily unavailable")

        email_id = str(uuid.uuid4())

        email_record = {
            "id": email_id,
            "to": to_email,
            "from": from_email,
            "subject": subject,
            "status": "delivered",
            "sent_at": datetime.utcnow().isoformat()
        }

        self._emails_sent.append(email_record)

        return {
            "success": True,
            "message_id": email_id,
            "status": "queued"
        }

    async def get_templates(self) -> dict:
        """Get available email templates."""
        await self._simulate_latency()

        return {
            "templates": list(self._templates.values()),
            "count": len(self._templates)
        }

    async def get_email_status(self, message_id: str) -> Optional[dict]:
        """Get email delivery status."""
        await self._simulate_latency()

        for email in self._emails_sent:
            if email["id"] == message_id:
                # Simulate various delivery statuses
                statuses = ["delivered", "opened", "clicked"]
                email["status"] = random.choice(statuses)
                return {"email": email, "success": True}

        return {"success": False, "error": "Email not found"}

    async def get_sent_emails(
        self,
        to_email: Optional[str] = None,
        limit: int = 50
    ) -> dict:
        """Get sent email history."""
        await self._simulate_latency()

        emails = self._emails_sent
        if to_email:
            emails = [e for e in emails if e["to"] == to_email]

        return {
            "emails": emails[-limit:],
            "total": len(emails)
        }


# Singleton instance
email_client = EmailPlatformClient()
