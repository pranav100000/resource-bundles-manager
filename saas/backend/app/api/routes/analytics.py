from typing import Optional
from uuid import UUID
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.user import Organization, OrganizationMember
from app.models.workflow import Workflow, WorkflowRun, WorkflowRunStatus
from app.models.subscription import UsageRecord
from app.api.deps import get_organization

router = APIRouter(prefix="/organizations/{org_id}/analytics", tags=["Analytics"])


class DashboardStats(BaseModel):
    total_workflows: int
    active_workflows: int
    total_runs: int
    successful_runs: int
    failed_runs: int
    success_rate: float
    total_tokens_used: int
    total_api_calls: int
    estimated_cost: float


class TimeSeriesPoint(BaseModel):
    date: str
    value: int


class WorkflowStats(BaseModel):
    workflow_id: UUID
    workflow_name: str
    run_count: int
    success_count: int
    failure_count: int
    avg_duration_ms: float
    total_tokens: int


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    org_id: UUID,
    days: int = Query(30, ge=1, le=365),
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard statistics"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Get workflow counts
    result = await db.execute(
        select(func.count(Workflow.id))
        .where(Workflow.organization_id == org_id)
    )
    total_workflows = result.scalar() or 0
    
    result = await db.execute(
        select(func.count(Workflow.id))
        .where(
            Workflow.organization_id == org_id,
            Workflow.status == "active"
        )
    )
    active_workflows = result.scalar() or 0
    
    # Get run statistics
    result = await db.execute(
        select(
            func.count(WorkflowRun.id),
            func.sum(func.cast(WorkflowRun.status == WorkflowRunStatus.COMPLETED, Integer)),
            func.sum(func.cast(WorkflowRun.status == WorkflowRunStatus.FAILED, Integer)),
            func.sum(WorkflowRun.tokens_used),
            func.sum(WorkflowRun.api_calls_made),
            func.sum(WorkflowRun.estimated_cost),
        )
        .join(Workflow, WorkflowRun.workflow_id == Workflow.id)
        .where(
            Workflow.organization_id == org_id,
            WorkflowRun.created_at >= start_date
        )
    )
    row = result.one()
    
    total_runs = row[0] or 0
    successful_runs = row[1] or 0
    failed_runs = row[2] or 0
    total_tokens = row[3] or 0
    total_api_calls = row[4] or 0
    estimated_cost = float(row[5] or 0)
    
    success_rate = (successful_runs / total_runs * 100) if total_runs > 0 else 0
    
    return DashboardStats(
        total_workflows=total_workflows,
        active_workflows=active_workflows,
        total_runs=total_runs,
        successful_runs=successful_runs,
        failed_runs=failed_runs,
        success_rate=round(success_rate, 2),
        total_tokens_used=total_tokens,
        total_api_calls=total_api_calls,
        estimated_cost=round(estimated_cost, 4),
    )


@router.get("/runs/timeseries")
async def get_runs_timeseries(
    org_id: UUID,
    days: int = Query(30, ge=1, le=365),
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get workflow runs over time"""
    from sqlalchemy import Integer
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # This is PostgreSQL specific - for other DBs would need different approach
    result = await db.execute(
        select(
            func.date_trunc('day', WorkflowRun.created_at).label('date'),
            func.count(WorkflowRun.id).label('total'),
            func.sum(func.cast(WorkflowRun.status == WorkflowRunStatus.COMPLETED, Integer)).label('success'),
            func.sum(func.cast(WorkflowRun.status == WorkflowRunStatus.FAILED, Integer)).label('failed'),
        )
        .join(Workflow, WorkflowRun.workflow_id == Workflow.id)
        .where(
            Workflow.organization_id == org_id,
            WorkflowRun.created_at >= start_date
        )
        .group_by(func.date_trunc('day', WorkflowRun.created_at))
        .order_by(func.date_trunc('day', WorkflowRun.created_at))
    )
    
    data = []
    for row in result.all():
        data.append({
            "date": row.date.strftime("%Y-%m-%d") if row.date else None,
            "total": row.total or 0,
            "success": row.success or 0,
            "failed": row.failed or 0,
        })
    
    return {"data": data}


@router.get("/workflows/top")
async def get_top_workflows(
    org_id: UUID,
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(10, ge=1, le=50),
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get top workflows by run count"""
    from sqlalchemy import Integer
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    result = await db.execute(
        select(
            Workflow.id,
            Workflow.name,
            func.count(WorkflowRun.id).label('run_count'),
            func.sum(func.cast(WorkflowRun.status == WorkflowRunStatus.COMPLETED, Integer)).label('success_count'),
            func.sum(func.cast(WorkflowRun.status == WorkflowRunStatus.FAILED, Integer)).label('failure_count'),
            func.avg(WorkflowRun.duration_ms).label('avg_duration'),
            func.sum(WorkflowRun.tokens_used).label('total_tokens'),
        )
        .join(WorkflowRun, Workflow.id == WorkflowRun.workflow_id)
        .where(
            Workflow.organization_id == org_id,
            WorkflowRun.created_at >= start_date
        )
        .group_by(Workflow.id, Workflow.name)
        .order_by(func.count(WorkflowRun.id).desc())
        .limit(limit)
    )
    
    workflows = []
    for row in result.all():
        workflows.append(WorkflowStats(
            workflow_id=row.id,
            workflow_name=row.name,
            run_count=row.run_count or 0,
            success_count=row.success_count or 0,
            failure_count=row.failure_count or 0,
            avg_duration_ms=float(row.avg_duration or 0),
            total_tokens=row.total_tokens or 0,
        ))
    
    return {"workflows": workflows}


@router.get("/usage/breakdown")
async def get_usage_breakdown(
    org_id: UUID,
    billing_period: Optional[str] = None,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get usage breakdown by type"""
    from app.models.subscription import Subscription
    
    if not billing_period:
        billing_period = datetime.utcnow().strftime("%Y-%m")
    
    result = await db.execute(
        select(Subscription).where(Subscription.organization_id == org_id)
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        return {"breakdown": []}
    
    result = await db.execute(
        select(
            UsageRecord.usage_type,
            func.sum(UsageRecord.quantity).label('total_quantity'),
            func.sum(UsageRecord.total_cost).label('total_cost'),
        )
        .where(
            UsageRecord.subscription_id == subscription.id,
            UsageRecord.billing_period == billing_period
        )
        .group_by(UsageRecord.usage_type)
    )
    
    breakdown = []
    for row in result.all():
        breakdown.append({
            "type": row.usage_type,
            "quantity": row.total_quantity or 0,
            "cost": float(row.total_cost or 0),
        })
    
    return {"billing_period": billing_period, "breakdown": breakdown}
