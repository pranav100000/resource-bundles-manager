from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
import stripe
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import get_settings
from app.models.user import Organization
from app.models.subscription import Subscription, PlanTier, SubscriptionStatus, PLAN_CONFIGS, UsageRecord

settings = get_settings()
stripe.api_key = settings.STRIPE_SECRET_KEY


class BillingService:
    PRICE_IDS = {
        PlanTier.STARTER: settings.STRIPE_PRICE_STARTER,
        PlanTier.PROFESSIONAL: settings.STRIPE_PRICE_PROFESSIONAL,
        PlanTier.ENTERPRISE: settings.STRIPE_PRICE_ENTERPRISE,
    }
    
    @staticmethod
    async def get_or_create_stripe_customer(
        db: AsyncSession,
        organization: Organization,
        email: str
    ) -> str:
        """Get existing Stripe customer or create new one"""
        if organization.stripe_customer_id:
            return organization.stripe_customer_id
        
        customer = stripe.Customer.create(
            email=email,
            name=organization.name,
            metadata={
                "organization_id": str(organization.id),
            }
        )
        
        organization.stripe_customer_id = customer.id
        await db.commit()
        
        return customer.id
    
    @staticmethod
    async def create_checkout_session(
        db: AsyncSession,
        organization: Organization,
        email: str,
        plan: PlanTier,
        success_url: str,
        cancel_url: str
    ) -> Dict[str, str]:
        """Create Stripe checkout session for subscription"""
        customer_id = await BillingService.get_or_create_stripe_customer(db, organization, email)
        
        price_id = BillingService.PRICE_IDS.get(plan)
        if not price_id:
            raise ValueError(f"No price configured for plan: {plan}")
        
        session = stripe.checkout.Session.create(
            customer=customer_id,
            payment_method_types=["card"],
            line_items=[{
                "price": price_id,
                "quantity": 1,
            }],
            mode="subscription",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "organization_id": str(organization.id),
                "plan": plan.value,
            },
            subscription_data={
                "metadata": {
                    "organization_id": str(organization.id),
                }
            }
        )
        
        return {
            "checkout_url": session.url,
            "session_id": session.id,
        }
    
    @staticmethod
    async def create_portal_session(
        organization: Organization,
        return_url: str
    ) -> str:
        """Create Stripe billing portal session"""
        if not organization.stripe_customer_id:
            raise ValueError("Organization has no Stripe customer")
        
        session = stripe.billing_portal.Session.create(
            customer=organization.stripe_customer_id,
            return_url=return_url,
        )
        
        return session.url
    
    @staticmethod
    async def handle_checkout_completed(
        db: AsyncSession,
        session: stripe.checkout.Session
    ) -> None:
        """Handle successful checkout completion"""
        organization_id = UUID(session.metadata.get("organization_id"))
        plan_str = session.metadata.get("plan")
        plan = PlanTier(plan_str)
        
        result = await db.execute(
            select(Subscription).where(Subscription.organization_id == organization_id)
        )
        subscription = result.scalar_one_or_none()
        
        plan_config = PLAN_CONFIGS[plan]
        
        if subscription:
            subscription.plan = plan
            subscription.status = SubscriptionStatus.ACTIVE
            subscription.stripe_subscription_id = session.subscription
            subscription.workflow_limit = plan_config["workflow_limit"]
            subscription.api_calls_limit = plan_config["api_calls_limit"]
            subscription.storage_limit_mb = plan_config["storage_limit_mb"]
            subscription.team_member_limit = plan_config["team_member_limit"]
        else:
            subscription = Subscription(
                organization_id=organization_id,
                plan=plan,
                status=SubscriptionStatus.ACTIVE,
                stripe_subscription_id=session.subscription,
                workflow_limit=plan_config["workflow_limit"],
                api_calls_limit=plan_config["api_calls_limit"],
                storage_limit_mb=plan_config["storage_limit_mb"],
                team_member_limit=plan_config["team_member_limit"],
            )
            db.add(subscription)
        
        await db.commit()
    
    @staticmethod
    async def handle_subscription_updated(
        db: AsyncSession,
        stripe_subscription: stripe.Subscription
    ) -> None:
        """Handle subscription update from Stripe webhook"""
        result = await db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == stripe_subscription.id
            )
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            return
        
        # Map Stripe status to our status
        status_map = {
            "active": SubscriptionStatus.ACTIVE,
            "past_due": SubscriptionStatus.PAST_DUE,
            "canceled": SubscriptionStatus.CANCELED,
            "trialing": SubscriptionStatus.TRIALING,
            "unpaid": SubscriptionStatus.UNPAID,
        }
        
        subscription.status = status_map.get(stripe_subscription.status, SubscriptionStatus.ACTIVE)
        subscription.current_period_start = datetime.fromtimestamp(stripe_subscription.current_period_start)
        subscription.current_period_end = datetime.fromtimestamp(stripe_subscription.current_period_end)
        subscription.cancel_at_period_end = stripe_subscription.cancel_at_period_end
        
        if stripe_subscription.canceled_at:
            subscription.canceled_at = datetime.fromtimestamp(stripe_subscription.canceled_at)
        
        await db.commit()
    
    @staticmethod
    async def record_usage(
        db: AsyncSession,
        subscription_id: UUID,
        usage_type: str,
        quantity: int = 1,
        unit_price: float = 0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> UsageRecord:
        """Record usage for billing"""
        import json
        
        billing_period = datetime.utcnow().strftime("%Y-%m")
        
        record = UsageRecord(
            subscription_id=subscription_id,
            usage_type=usage_type,
            quantity=quantity,
            unit_price=unit_price,
            total_cost=quantity * unit_price,
            metadata=json.dumps(metadata) if metadata else None,
            billing_period=billing_period,
        )
        
        db.add(record)
        await db.commit()
        
        return record
    
    @staticmethod
    async def get_invoices(customer_id: str, limit: int = 10) -> list:
        """Get customer invoices from Stripe"""
        invoices = stripe.Invoice.list(customer=customer_id, limit=limit)
        return invoices.data
