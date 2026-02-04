from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import stripe

from app.database import get_db
from app.config import get_settings
from app.models.user import User, Organization, OrganizationMember, UserRole
from app.models.subscription import Subscription, PlanTier, PLAN_CONFIGS, UsageRecord
from app.schemas.subscription import (
    SubscriptionResponse, SubscriptionWithUsage, PlanInfo,
    CreateCheckoutSessionRequest, CreateCheckoutSessionResponse,
    CreatePortalSessionRequest, CreatePortalSessionResponse,
    UsageSummary, UsageRecordResponse, InvoiceResponse
)
from app.api.deps import get_current_user, get_organization, require_role
from app.services.billing import BillingService

router = APIRouter(prefix="/organizations/{org_id}/billing", tags=["Billing"])
settings = get_settings()


@router.get("/plans", response_model=List[PlanInfo])
async def list_plans():
    """List available subscription plans"""
    plans = []
    for tier, config in PLAN_CONFIGS.items():
        plans.append(PlanInfo(
            tier=tier,
            name=tier.value.title(),
            price_monthly=config["price_monthly"],
            workflow_limit=config["workflow_limit"],
            api_calls_limit=config["api_calls_limit"],
            storage_limit_mb=config["storage_limit_mb"],
            team_member_limit=config["team_member_limit"],
            features=config["features"],
        ))
    return plans


@router.get("/subscription", response_model=SubscriptionWithUsage)
async def get_subscription(
    org_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get current subscription details with usage"""
    result = await db.execute(
        select(Subscription).where(Subscription.organization_id == org_id)
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No subscription found"
        )
    
    # Calculate usage percentages
    usage_percentage = {}
    
    if subscription.workflow_limit > 0:
        usage_percentage["workflows"] = subscription.workflow_count / subscription.workflow_limit
    else:
        usage_percentage["workflows"] = 0
    
    if subscription.api_calls_limit > 0:
        usage_percentage["api_calls"] = subscription.api_calls_used / subscription.api_calls_limit
    else:
        usage_percentage["api_calls"] = 0
    
    if subscription.storage_limit_mb > 0:
        usage_percentage["storage"] = subscription.storage_used_mb / subscription.storage_limit_mb
    else:
        usage_percentage["storage"] = 0
    
    return SubscriptionWithUsage(
        id=subscription.id,
        organization_id=subscription.organization_id,
        plan=subscription.plan,
        status=subscription.status,
        current_period_start=subscription.current_period_start,
        current_period_end=subscription.current_period_end,
        cancel_at_period_end=subscription.cancel_at_period_end,
        workflow_limit=subscription.workflow_limit,
        api_calls_limit=subscription.api_calls_limit,
        storage_limit_mb=subscription.storage_limit_mb,
        team_member_limit=subscription.team_member_limit,
        workflow_count=subscription.workflow_count,
        api_calls_used=subscription.api_calls_used,
        storage_used_mb=subscription.storage_used_mb,
        created_at=subscription.created_at,
        usage_percentage=usage_percentage,
    )


@router.post("/checkout", response_model=CreateCheckoutSessionResponse)
async def create_checkout_session(
    org_id: UUID,
    request: CreateCheckoutSessionRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Create Stripe checkout session for subscription upgrade"""
    if request.plan == PlanTier.FREE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot checkout for free plan"
        )
    
    try:
        result = await BillingService.create_checkout_session(
            db=db,
            organization=org,
            email=current_user.email,
            plan=request.plan,
            success_url=request.success_url,
            cancel_url=request.cancel_url,
        )
        return CreateCheckoutSessionResponse(**result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/portal", response_model=CreatePortalSessionResponse)
async def create_portal_session(
    org_id: UUID,
    request: CreatePortalSessionRequest,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
):
    """Create Stripe billing portal session"""
    try:
        portal_url = await BillingService.create_portal_session(
            organization=org,
            return_url=request.return_url,
        )
        return CreatePortalSessionResponse(portal_url=portal_url)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/usage", response_model=UsageSummary)
async def get_usage_summary(
    org_id: UUID,
    billing_period: str = None,  # YYYY-MM format
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get usage summary for a billing period"""
    from datetime import datetime
    
    if not billing_period:
        billing_period = datetime.utcnow().strftime("%Y-%m")
    
    result = await db.execute(
        select(Subscription).where(Subscription.organization_id == org_id)
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No subscription found"
        )
    
    # Get usage records
    result = await db.execute(
        select(UsageRecord)
        .where(
            UsageRecord.subscription_id == subscription.id,
            UsageRecord.billing_period == billing_period
        )
        .order_by(UsageRecord.recorded_at.desc())
    )
    records = result.scalars().all()
    
    # Aggregate usage
    total_api_calls = sum(r.quantity for r in records if r.usage_type == "api_call")
    total_workflow_runs = sum(r.quantity for r in records if r.usage_type == "workflow_run")
    total_ai_tokens = sum(r.quantity for r in records if r.usage_type == "ai_tokens")
    estimated_cost = sum(float(r.total_cost) for r in records)
    
    return UsageSummary(
        billing_period=billing_period,
        total_api_calls=total_api_calls,
        total_workflow_runs=total_workflow_runs,
        total_ai_tokens=total_ai_tokens,
        total_storage_mb=subscription.storage_used_mb,
        estimated_cost=estimated_cost,
        records=[UsageRecordResponse.model_validate(r) for r in records[:50]],
    )


@router.get("/invoices", response_model=List[InvoiceResponse])
async def list_invoices(
    org_id: UUID,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
):
    """List invoices from Stripe"""
    if not org.stripe_customer_id:
        return []
    
    try:
        invoices = await BillingService.get_invoices(org.stripe_customer_id)
        return [
            InvoiceResponse(
                id=inv.id,
                amount_due=inv.amount_due,
                amount_paid=inv.amount_paid,
                currency=inv.currency,
                status=inv.status,
                invoice_pdf=inv.invoice_pdf,
                created=inv.created,
                due_date=inv.due_date,
            )
            for inv in invoices
        ]
    except Exception:
        return []


# Webhook endpoint (no auth required - verified by signature)
webhook_router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@webhook_router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias="Stripe-Signature"),
    db: AsyncSession = Depends(get_db)
):
    """Handle Stripe webhooks"""
    payload = await request.body()
    
    try:
        event = stripe.Webhook.construct_event(
            payload,
            stripe_signature,
            settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Handle events
    if event.type == "checkout.session.completed":
        await BillingService.handle_checkout_completed(db, event.data.object)
    
    elif event.type == "customer.subscription.updated":
        await BillingService.handle_subscription_updated(db, event.data.object)
    
    elif event.type == "customer.subscription.deleted":
        await BillingService.handle_subscription_updated(db, event.data.object)
    
    return {"status": "success"}
