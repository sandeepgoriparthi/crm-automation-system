from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Enum as SQLEnum
import enum
import json

from app.database import Base


class TriggerType(str, enum.Enum):
    LEAD_CREATED = "lead_created"
    LEAD_UPDATED = "lead_updated"
    SCORE_THRESHOLD = "score_threshold"
    STATUS_CHANGED = "status_changed"
    TIME_BASED = "time_based"


class Workflow(Base):
    __tablename__ = "workflows"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    trigger_type = Column(SQLEnum(TriggerType), nullable=False)
    conditions = Column(Text, default="{}")  # JSON string
    actions = Column(Text, default="[]")  # JSON string
    is_active = Column(Boolean, default=True)
    execution_count = Column(Integer, default=0)
    last_run = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def get_conditions(self):
        try:
            return json.loads(self.conditions) if self.conditions else {}
        except json.JSONDecodeError:
            return {}

    def set_conditions(self, conditions_dict):
        self.conditions = json.dumps(conditions_dict)

    def get_actions(self):
        try:
            return json.loads(self.actions) if self.actions else []
        except json.JSONDecodeError:
            return []

    def set_actions(self, actions_list):
        self.actions = json.dumps(actions_list)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "trigger_type": self.trigger_type.value if self.trigger_type else None,
            "conditions": self.get_conditions(),
            "actions": self.get_actions(),
            "is_active": self.is_active,
            "execution_count": self.execution_count,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
