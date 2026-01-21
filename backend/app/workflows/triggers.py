from typing import Any
from datetime import datetime, timedelta

from app.models.lead import Lead
from app.models.workflow import TriggerType


class TriggerEvaluator:
    """Evaluates workflow trigger conditions against lead data."""

    @staticmethod
    def evaluate(
        trigger_type: TriggerType,
        conditions: dict,
        lead: Lead,
        event_data: dict = None
    ) -> bool:
        """
        Evaluate if a trigger condition is met.

        Args:
            trigger_type: Type of trigger to evaluate
            conditions: Trigger conditions from workflow
            lead: Lead to evaluate against
            event_data: Additional event context

        Returns:
            True if trigger conditions are met
        """
        event_data = event_data or {}

        if trigger_type == TriggerType.LEAD_CREATED:
            return TriggerEvaluator._eval_lead_created(conditions, lead, event_data)

        elif trigger_type == TriggerType.LEAD_UPDATED:
            return TriggerEvaluator._eval_lead_updated(conditions, lead, event_data)

        elif trigger_type == TriggerType.SCORE_THRESHOLD:
            return TriggerEvaluator._eval_score_threshold(conditions, lead)

        elif trigger_type == TriggerType.STATUS_CHANGED:
            return TriggerEvaluator._eval_status_changed(conditions, lead, event_data)

        elif trigger_type == TriggerType.TIME_BASED:
            return TriggerEvaluator._eval_time_based(conditions, lead)

        return False

    @staticmethod
    def _eval_lead_created(conditions: dict, lead: Lead, event_data: dict) -> bool:
        """Evaluate lead_created trigger."""
        if event_data.get("event") != "created":
            return False

        # Check source filter
        if "source" in conditions:
            if lead.source and lead.source.value != conditions["source"]:
                return False

        # Check company domain filter
        if "email_domain" in conditions:
            if lead.email:
                domain = lead.email.split("@")[-1]
                if domain not in conditions["email_domain"]:
                    return False

        return True

    @staticmethod
    def _eval_lead_updated(conditions: dict, lead: Lead, event_data: dict) -> bool:
        """Evaluate lead_updated trigger."""
        if event_data.get("event") != "updated":
            return False

        # Check if specific fields were updated
        if "fields" in conditions:
            changed_fields = event_data.get("changed_fields", [])
            required_fields = conditions["fields"]
            if not any(f in changed_fields for f in required_fields):
                return False

        return True

    @staticmethod
    def _eval_score_threshold(conditions: dict, lead: Lead) -> bool:
        """Evaluate score_threshold trigger."""
        threshold = conditions.get("threshold", 80)
        operator = conditions.get("operator", ">=")

        if operator == ">=":
            return lead.score >= threshold
        elif operator == ">":
            return lead.score > threshold
        elif operator == "<=":
            return lead.score <= threshold
        elif operator == "<":
            return lead.score < threshold
        elif operator == "==":
            return lead.score == threshold

        return False

    @staticmethod
    def _eval_status_changed(conditions: dict, lead: Lead, event_data: dict) -> bool:
        """Evaluate status_changed trigger."""
        if event_data.get("event") != "updated":
            return False

        if "status" not in event_data.get("changed_fields", []):
            return False

        # Check from_status filter
        if "from_status" in conditions:
            old_status = event_data.get("old_values", {}).get("status")
            if old_status != conditions["from_status"]:
                return False

        # Check to_status filter
        if "to_status" in conditions:
            if lead.status and lead.status.value != conditions["to_status"]:
                return False

        return True

    @staticmethod
    def _eval_time_based(conditions: dict, lead: Lead) -> bool:
        """Evaluate time_based trigger (stale leads, etc.)."""
        days_inactive = conditions.get("days_inactive", 30)

        if not lead.updated_at:
            return False

        cutoff = datetime.utcnow() - timedelta(days=days_inactive)
        return lead.updated_at < cutoff

    @staticmethod
    def evaluate_conditions(conditions: dict, lead: Lead) -> bool:
        """
        Evaluate additional field-level conditions.

        Supports:
        - field_equals: {"field": "value"}
        - field_contains: {"field": "substring"}
        - field_in: {"field": ["val1", "val2"]}
        """
        # Field equals conditions
        if "field_equals" in conditions:
            for field, expected in conditions["field_equals"].items():
                actual = getattr(lead, field, None)
                if actual is None:
                    return False
                # Handle enum values
                if hasattr(actual, "value"):
                    actual = actual.value
                if actual != expected:
                    return False

        # Field contains conditions
        if "field_contains" in conditions:
            for field, substring in conditions["field_contains"].items():
                actual = getattr(lead, field, None)
                if actual is None or substring.lower() not in str(actual).lower():
                    return False

        # Field in list conditions
        if "field_in" in conditions:
            for field, valid_values in conditions["field_in"].items():
                actual = getattr(lead, field, None)
                if actual is None:
                    return False
                if hasattr(actual, "value"):
                    actual = actual.value
                if actual not in valid_values:
                    return False

        return True
