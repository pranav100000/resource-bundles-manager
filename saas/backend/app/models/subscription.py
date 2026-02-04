from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, DateTime, ForeignKey, Enum as SQLEnum, Numeric, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
import enum

from app.database import Base


class PlanTier(str, enum.Enum):
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class SubscriptionStatus(str, enum.Enum):
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    TRIALING = "trialing"
    UNPAID = "unpaid"


class Subscription(Base):
    __tablename__ = "subscriptions"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("organizations.id", ondelete="CASCADE"), 
        unique=True,
        nullable=False
    )
    
    plan: Mapped[PlanTier] = mapped_column(SQLEnum(PlanTier), default=PlanTier.FREE)
    status: Mapped[SubscriptionStatus] = mapped_column(SQLEnum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE)
    
    stripe_subscription_id: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True)
    stripe_price_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Billing cycle
    current_period_start: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    current_period_end: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    cancel_at_period_end: Mapped[bool] = mapped_column(default=False)
    canceled_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Usage limits based on plan
    workflow_limit: Mapped[int] = mapped_column(Integer, default=5)  # Free tier
    api_calls_limit: Mapped[int] = mapped_column(Integer, default=1000)  # Per month
    storage_limit_mb: Mapped[int] = mapped_column(Integer, default=100)
    team_member_limit: Mapped[int] = mapped_column(Integer, default=1)
    
    # Current usage
    workflow_count: Mapped[int] = mapped_column(Integer, default=0)
    api_calls_used: Mapped[int] = mapped_column(Integer, default=0)
    storage_used_mb: Mapped[int] = mapped_column(Integer, default=0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="subscription")
    usage_records: Mapped[list["UsageRecord"]] = relationship(back_populates="subscription", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Subscription {self.organization_id} - {self.plan}>"


class UsageRecord(Base):
    __tablename__ = "usage_records"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subscription_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("subscriptions.id", ondelete="CASCADE"),
        nullable=False
    )
    
    usage_type: Mapped[str] = mapped_column(String(50), nullable=False)  # api_call, workflow_run, storage, ai_tokens
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[float] = mapped_column(Numeric(10, 6), default=0)
    total_cost: Mapped[float] = mapped_column(Numeric(10, 4), default=0)
    
    metadata: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    billing_period: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    
    # Relationships
    subscription: Mapped["Subscription"] = relationship(back_populates="usage_records")
    
    def __repr__(self) -> str:
        return f"<UsageRecord {self.usage_type} - {self.quantity}>"


# Plan configurations
PLAN_CONFIGS = {
    PlanTier.FREE: {
        "price_monthly": 0,
        "workflow_limit": 5,
        "api_calls_limit": 1000,
        "storage_limit_mb": 100,
        "team_member_limit": 1,
        "features": ["basic_workflows", "email_support"],
    },
    PlanTier.STARTER: {
        "price_monthly": 49,
        "workflow_limit": 25,
        "api_calls_limit": 10000,
        "storage_limit_mb": 1000,
        "team_member_limit": 5,
        "features": ["basic_workflows", "advanced_workflows", "integrations", "email_support", "priority_support"],
    },
    PlanTier.PROFESSIONAL: {
        "price_monthly": 199,
        "workflow_limit": 100,
        "api_calls_limit": 100000,
        "storage_limit_mb": 10000,
        "team_member_limit": 25,
        "features": ["basic_workflows", "advanced_workflows", "integrations", "ai_features", "analytics", "priority_support", "slack_support"],
    },
    PlanTier.ENTERPRISE: {
        "price_monthly": 999,
        "workflow_limit": -1,  # Unlimited
        "api_calls_limit": -1,
        "storage_limit_mb": -1,
        "team_member_limit": -1,
        "features": ["all", "custom_integrations", "dedicated_support", "sla", "audit_logs", "sso"],
    },
}


from app.models.user import Organization
