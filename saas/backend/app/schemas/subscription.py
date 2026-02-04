from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
from app.models.subscription import PlanTier, SubscriptionStatus


class PlanInfo(BaseModel):
    tier: PlanTier
    name: str
    price_monthly: int
    workflow_limit: int
    api_calls_limit: int
    storage_limit_mb: int
    team_member_limit: int
    features: List[str]


class SubscriptionResponse(BaseModel):
    id: UUID
    organization_id: UUID
    plan: PlanTier
    status: SubscriptionStatus
    current_period_start: Optional[datetime]
    current_period_end: Optional[datetime]
    cancel_at_period_end: bool
    
    # Limits
    workflow_limit: int
    api_calls_limit: int
    storage_limit_mb: int
    team_member_limit: int
    
    # Usage
    workflow_count: int
    api_calls_used: int
    storage_used_mb: int
    
    created_at: datetime
    
    class Config:
        from_attributes = True


class SubscriptionWithUsage(SubscriptionResponse):
    usage_percentage: Dict[str, float]  # e.g., {"workflows": 0.8, "api_calls": 0.5}


class CreateCheckoutSessionRequest(BaseModel):
    plan: PlanTier
    success_url: str
    cancel_url: str


class CreateCheckoutSessionResponse(BaseModel):
    checkout_url: str
    session_id: str


class CreatePortalSessionRequest(BaseModel):
    return_url: str


class CreatePortalSessionResponse(BaseModel):
    portal_url: str


class UsageRecordResponse(BaseModel):
    id: UUID
    usage_type: str
    quantity: int
    total_cost: float
    recorded_at: datetime
    billing_period: str
    
    class Config:
        from_attributes = True


class UsageSummary(BaseModel):
    billing_period: str
    total_api_calls: int
    total_workflow_runs: int
    total_ai_tokens: int
    total_storage_mb: int
    estimated_cost: float
    records: List[UsageRecordResponse]


class InvoiceResponse(BaseModel):
    id: str
    amount_due: int
    amount_paid: int
    currency: str
    status: str
    invoice_pdf: Optional[str]
    created: datetime
    due_date: Optional[datetime]
