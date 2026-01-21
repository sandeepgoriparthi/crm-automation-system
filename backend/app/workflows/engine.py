from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.lead import Lead
from app.models.workflow import Workflow, TriggerType
from app.workflows.triggers import TriggerEvaluator
from app.workflows.actions import ActionExecutor


class WorkflowEngine:
    """
    Workflow execution engine that evaluates triggers and executes actions.
    """

    def __init__(self, db: Session):
        self.db = db
        self._execution_history: list = []

    async def process_event(
        self,
        event_type: str,
        lead: Lead,
        event_data: dict = None
    ) -> List[dict]:
        """
        Process an event and execute matching workflows.

        Args:
            event_type: Type of event (created, updated, etc.)
            lead: Lead involved in the event
            event_data: Additional event context

        Returns:
            List of execution results
        """
        event_data = event_data or {}
        event_data["event"] = event_type

        # Get active workflows
        workflows = self.db.query(Workflow).filter(
            Workflow.is_active == True
        ).all()

        results = []

        for workflow in workflows:
            # Check if workflow trigger matches event
            trigger_type = workflow.trigger_type
            conditions = workflow.get_conditions()

            # Evaluate trigger
            if TriggerEvaluator.evaluate(trigger_type, conditions, lead, event_data):
                # Check additional conditions
                if TriggerEvaluator.evaluate_conditions(conditions, lead):
                    # Execute workflow
                    result = await self.execute_workflow(workflow, lead)
                    results.append(result)

        return results

    async def execute_workflow(
        self,
        workflow: Workflow,
        lead: Lead,
        force: bool = False
    ) -> dict:
        """
        Execute a specific workflow on a lead.

        Args:
            workflow: Workflow to execute
            lead: Lead to execute workflow on
            force: Execute even if workflow is inactive

        Returns:
            Execution result dict
        """
        if not workflow.is_active and not force:
            return {
                "workflow_id": workflow.id,
                "workflow_name": workflow.name,
                "success": False,
                "error": "Workflow is inactive"
            }

        actions = workflow.get_actions()
        action_executor = ActionExecutor(self.db)
        action_results = []

        for action in actions:
            result = await action_executor.execute(action, lead)
            action_results.append(result)

            # Stop on action failure if configured
            if not result.get("success") and action.get("stop_on_failure", False):
                break

        # Update workflow stats
        workflow.execution_count += 1
        workflow.last_run = datetime.utcnow()
        self.db.commit()

        execution_result = {
            "workflow_id": workflow.id,
            "workflow_name": workflow.name,
            "lead_id": lead.id,
            "lead_email": lead.email,
            "success": all(r.get("success", False) for r in action_results),
            "actions_executed": len(action_results),
            "action_results": action_results,
            "executed_at": datetime.utcnow().isoformat()
        }

        self._execution_history.append(execution_result)

        return execution_result

    async def evaluate_lead_score(self, lead: Lead) -> int:
        """
        Calculate lead score based on various factors.

        Scoring rules:
        - Email domain (corporate vs free): +20 for corporate
        - Has company: +15
        - Has phone: +10
        - Source platform: +5-15 based on source
        """
        score = 0

        # Email domain scoring
        if lead.email:
            domain = lead.email.split("@")[-1].lower()
            free_domains = ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com"]
            if domain not in free_domains:
                score += 20

        # Company provided
        if lead.company:
            score += 15
            # Bonus for known enterprise domains
            enterprise_keywords = ["inc", "corp", "llc", "ltd", "enterprise"]
            if any(kw in lead.company.lower() for kw in enterprise_keywords):
                score += 10

        # Phone provided
        if lead.phone:
            score += 10

        # Source scoring
        source_scores = {
            "zoho": 15,
            "gohighlevel": 10,
            "manual": 5
        }
        if lead.source:
            score += source_scores.get(lead.source.value, 0)

        # Cap at 100
        return min(100, score)

    async def run_scheduled_workflows(self) -> List[dict]:
        """
        Run time-based workflows (e.g., stale lead reactivation).
        Called periodically by a scheduler.
        """
        results = []

        # Get time-based workflows
        workflows = self.db.query(Workflow).filter(
            Workflow.is_active == True,
            Workflow.trigger_type == TriggerType.TIME_BASED
        ).all()

        for workflow in workflows:
            conditions = workflow.get_conditions()

            # Get leads matching time conditions
            leads = self._get_stale_leads(conditions)

            for lead in leads:
                if TriggerEvaluator.evaluate_conditions(conditions, lead):
                    result = await self.execute_workflow(workflow, lead)
                    results.append(result)

        return results

    def _get_stale_leads(self, conditions: dict) -> List[Lead]:
        """Get leads that haven't been updated in specified days."""
        from datetime import timedelta

        days_inactive = conditions.get("days_inactive", 30)
        cutoff = datetime.utcnow() - timedelta(days=days_inactive)

        # Get leads that need reactivation
        return self.db.query(Lead).filter(
            Lead.updated_at < cutoff,
            Lead.status.notin_(["converted", "lost"])
        ).limit(100).all()

    def get_execution_history(self) -> list:
        """Get workflow execution history."""
        return self._execution_history

    def clear_execution_history(self):
        """Clear execution history."""
        self._execution_history = []


def get_default_workflows() -> List[dict]:
    """
    Return default workflow configurations for seeding.
    """
    return [
        {
            "name": "Lead Scoring",
            "description": "Automatically score leads based on profile completeness and source",
            "trigger_type": "lead_created",
            "conditions": {},
            "actions": [
                {"type": "update_score", "params": {"operation": "set", "value": 50}}
            ]
        },
        {
            "name": "New Lead Welcome",
            "description": "Send welcome email to new leads",
            "trigger_type": "lead_created",
            "conditions": {"field_equals": {"status": "new"}},
            "actions": [
                {"type": "send_email", "params": {"template_id": "tmpl_welcome"}},
                {"type": "add_tag", "params": {"tag": "welcomed"}}
            ]
        },
        {
            "name": "Hot Lead Alert",
            "description": "Notify sales team when lead score exceeds 80",
            "trigger_type": "score_threshold",
            "conditions": {"threshold": 80, "operator": ">="},
            "actions": [
                {"type": "add_tag", "params": {"tag": "hot-lead"}},
                {"type": "notify", "params": {
                    "channel": "email",
                    "message": "Hot lead detected!",
                    "recipients": ["sales@company.com"]
                }},
                {"type": "assign_owner", "params": {"owner": "Senior Sales Rep"}}
            ]
        },
        {
            "name": "Qualified Lead Processing",
            "description": "Process leads when they become qualified",
            "trigger_type": "status_changed",
            "conditions": {"to_status": "qualified"},
            "actions": [
                {"type": "update_score", "params": {"operation": "add", "value": 20}},
                {"type": "send_email", "params": {"template_id": "tmpl_follow_up"}},
                {"type": "create_task", "params": {
                    "task_type": "call",
                    "description": "Schedule discovery call",
                    "due_days": 2
                }}
            ]
        },
        {
            "name": "Stale Lead Reactivation",
            "description": "Re-engage leads inactive for 30+ days",
            "trigger_type": "time_based",
            "conditions": {
                "days_inactive": 30,
                "field_in": {"status": ["new", "contacted"]}
            },
            "actions": [
                {"type": "send_email", "params": {"template_id": "tmpl_reactivation"}},
                {"type": "add_tag", "params": {"tag": "reactivation-attempt"}}
            ]
        }
    ]
