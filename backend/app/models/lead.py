from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum
from sqlalchemy.orm import validates
import enum

from app.database import Base


class LeadSource(str, enum.Enum):
    ZOHO = "zoho"
    GOHIGHLEVEL = "gohighlevel"
    MANUAL = "manual"


class LeadStatus(str, enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    CONVERTED = "converted"
    LOST = "lost"


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    company = Column(String(255), nullable=True)
    source = Column(SQLEnum(LeadSource), default=LeadSource.MANUAL)
    status = Column(SQLEnum(LeadStatus), default=LeadStatus.NEW)
    score = Column(Integer, default=0)
    tags = Column(String(500), default="")
    owner = Column(String(255), nullable=True)
    external_id = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    synced_at = Column(DateTime, nullable=True)

    @validates("score")
    def validate_score(self, key, score):
        if score < 0:
            return 0
        if score > 100:
            return 100
        return score

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "phone": self.phone,
            "company": self.company,
            "source": self.source.value if self.source else None,
            "status": self.status.value if self.status else None,
            "score": self.score,
            "tags": self.tags.split(",") if self.tags else [],
            "owner": self.owner,
            "external_id": self.external_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "synced_at": self.synced_at.isoformat() if self.synced_at else None,
        }
