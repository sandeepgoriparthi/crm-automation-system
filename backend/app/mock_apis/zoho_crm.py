import asyncio
import random
from datetime import datetime
from typing import Optional


class ZohoCRMClient:
    """Mock Zoho CRM API client with simulated responses."""

    def __init__(self, failure_rate: float = 0.05):
        self.failure_rate = failure_rate
        self._leads_store: dict = {}
        self._lead_counter = 1000

    async def _simulate_latency(self):
        """Simulate realistic API latency."""
        await asyncio.sleep(random.uniform(0.05, 0.2))

    def _should_fail(self) -> bool:
        """Determine if request should fail based on failure rate."""
        return random.random() < self.failure_rate

    async def get_leads(self, page: int = 1, per_page: int = 20) -> dict:
        """Fetch leads from mock Zoho CRM."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Zoho CRM API temporarily unavailable")

        leads = list(self._leads_store.values())
        start = (page - 1) * per_page
        end = start + per_page

        return {
            "data": leads[start:end],
            "info": {
                "page": page,
                "per_page": per_page,
                "count": len(leads[start:end]),
                "more_records": end < len(leads)
            }
        }

    async def get_lead(self, lead_id: str) -> Optional[dict]:
        """Fetch single lead by ID."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Zoho CRM API temporarily unavailable")

        return self._leads_store.get(lead_id)

    async def create_lead(self, lead_data: dict) -> dict:
        """Create a new lead in mock Zoho CRM."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Failed to create lead in Zoho CRM")

        lead_id = f"zoho_{self._lead_counter}"
        self._lead_counter += 1

        lead = {
            "id": lead_id,
            "First_Name": lead_data.get("first_name", ""),
            "Last_Name": lead_data.get("last_name", ""),
            "Email": lead_data.get("email"),
            "Phone": lead_data.get("phone"),
            "Company": lead_data.get("company"),
            "Lead_Status": lead_data.get("status", "New"),
            "Lead_Score": lead_data.get("score", 0),
            "Lead_Source": "API",
            "Created_Time": datetime.utcnow().isoformat(),
            "Modified_Time": datetime.utcnow().isoformat()
        }

        self._leads_store[lead_id] = lead

        return {
            "data": [{"code": "SUCCESS", "details": lead}],
            "status": "success"
        }

    async def update_lead(self, lead_id: str, lead_data: dict) -> dict:
        """Update existing lead in mock Zoho CRM."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Failed to update lead in Zoho CRM")

        if lead_id not in self._leads_store:
            return {
                "data": [{"code": "INVALID_DATA", "message": "Lead not found"}],
                "status": "error"
            }

        lead = self._leads_store[lead_id]
        if "first_name" in lead_data:
            lead["First_Name"] = lead_data["first_name"]
        if "last_name" in lead_data:
            lead["Last_Name"] = lead_data["last_name"]
        if "email" in lead_data:
            lead["Email"] = lead_data["email"]
        if "phone" in lead_data:
            lead["Phone"] = lead_data["phone"]
        if "company" in lead_data:
            lead["Company"] = lead_data["company"]
        if "status" in lead_data:
            lead["Lead_Status"] = lead_data["status"]
        if "score" in lead_data:
            lead["Lead_Score"] = lead_data["score"]

        lead["Modified_Time"] = datetime.utcnow().isoformat()

        return {
            "data": [{"code": "SUCCESS", "details": lead}],
            "status": "success"
        }

    async def delete_lead(self, lead_id: str) -> dict:
        """Delete lead from mock Zoho CRM."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Failed to delete lead in Zoho CRM")

        if lead_id in self._leads_store:
            del self._leads_store[lead_id]
            return {"data": [{"code": "SUCCESS"}], "status": "success"}

        return {
            "data": [{"code": "INVALID_DATA", "message": "Lead not found"}],
            "status": "error"
        }

    async def search_leads(self, criteria: dict) -> dict:
        """Search leads by criteria."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Zoho CRM search failed")

        results = []
        for lead in self._leads_store.values():
            match = True
            if "email" in criteria and lead.get("Email") != criteria["email"]:
                match = False
            if "company" in criteria and lead.get("Company") != criteria["company"]:
                match = False
            if match:
                results.append(lead)

        return {"data": results, "info": {"count": len(results)}}


# Singleton instance
zoho_client = ZohoCRMClient()
