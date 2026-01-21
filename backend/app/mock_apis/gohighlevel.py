import asyncio
import random
from datetime import datetime
from typing import Optional


class GoHighLevelClient:
    """Mock GoHighLevel API client with simulated responses."""

    def __init__(self, failure_rate: float = 0.05):
        self.failure_rate = failure_rate
        self._contacts_store: dict = {}
        self._contact_counter = 2000

    async def _simulate_latency(self):
        """Simulate realistic API latency."""
        await asyncio.sleep(random.uniform(0.05, 0.2))

    def _should_fail(self) -> bool:
        """Determine if request should fail based on failure rate."""
        return random.random() < self.failure_rate

    async def get_contacts(self, page: int = 1, limit: int = 20) -> dict:
        """Fetch contacts from mock GoHighLevel."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("GoHighLevel API temporarily unavailable")

        contacts = list(self._contacts_store.values())
        start = (page - 1) * limit
        end = start + limit

        return {
            "contacts": contacts[start:end],
            "meta": {
                "currentPage": page,
                "nextPage": page + 1 if end < len(contacts) else None,
                "total": len(contacts)
            }
        }

    async def get_contact(self, contact_id: str) -> Optional[dict]:
        """Fetch single contact by ID."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("GoHighLevel API temporarily unavailable")

        contact = self._contacts_store.get(contact_id)
        if contact:
            return {"contact": contact}
        return None

    async def create_contact(self, contact_data: dict) -> dict:
        """Create a new contact in mock GoHighLevel."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Failed to create contact in GoHighLevel")

        contact_id = f"ghl_{self._contact_counter}"
        self._contact_counter += 1

        contact = {
            "id": contact_id,
            "firstName": contact_data.get("first_name", ""),
            "lastName": contact_data.get("last_name", ""),
            "email": contact_data.get("email"),
            "phone": contact_data.get("phone"),
            "companyName": contact_data.get("company"),
            "tags": contact_data.get("tags", []),
            "source": contact_data.get("source", "API"),
            "dateAdded": datetime.utcnow().isoformat(),
            "dateUpdated": datetime.utcnow().isoformat()
        }

        self._contacts_store[contact_id] = contact

        return {"contact": contact, "success": True}

    async def update_contact(self, contact_id: str, contact_data: dict) -> dict:
        """Update existing contact in mock GoHighLevel."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Failed to update contact in GoHighLevel")

        if contact_id not in self._contacts_store:
            return {"success": False, "error": "Contact not found"}

        contact = self._contacts_store[contact_id]
        if "first_name" in contact_data:
            contact["firstName"] = contact_data["first_name"]
        if "last_name" in contact_data:
            contact["lastName"] = contact_data["last_name"]
        if "email" in contact_data:
            contact["email"] = contact_data["email"]
        if "phone" in contact_data:
            contact["phone"] = contact_data["phone"]
        if "company" in contact_data:
            contact["companyName"] = contact_data["company"]
        if "tags" in contact_data:
            contact["tags"] = contact_data["tags"]

        contact["dateUpdated"] = datetime.utcnow().isoformat()

        return {"contact": contact, "success": True}

    async def delete_contact(self, contact_id: str) -> dict:
        """Delete contact from mock GoHighLevel."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Failed to delete contact in GoHighLevel")

        if contact_id in self._contacts_store:
            del self._contacts_store[contact_id]
            return {"success": True}

        return {"success": False, "error": "Contact not found"}

    async def add_tag(self, contact_id: str, tag: str) -> dict:
        """Add tag to contact."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("Failed to add tag in GoHighLevel")

        if contact_id not in self._contacts_store:
            return {"success": False, "error": "Contact not found"}

        contact = self._contacts_store[contact_id]
        if "tags" not in contact:
            contact["tags"] = []
        if tag not in contact["tags"]:
            contact["tags"].append(tag)

        contact["dateUpdated"] = datetime.utcnow().isoformat()

        return {"success": True, "contact": contact}

    async def search_contacts(self, query: str) -> dict:
        """Search contacts by query string."""
        await self._simulate_latency()

        if self._should_fail():
            raise Exception("GoHighLevel search failed")

        results = []
        query_lower = query.lower()
        for contact in self._contacts_store.values():
            if (query_lower in contact.get("email", "").lower() or
                query_lower in contact.get("firstName", "").lower() or
                query_lower in contact.get("lastName", "").lower() or
                query_lower in contact.get("companyName", "").lower()):
                results.append(contact)

        return {"contacts": results, "meta": {"total": len(results)}}


# Singleton instance
ghl_client = GoHighLevelClient()
