from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.user import User, Organization, OrganizationMember, UserRole
from app.models.workflow import Workflow, WorkflowRun, WorkflowStep, WorkflowStatus, WorkflowRunStatus
from app.models.subscription import Subscription
from app.schemas.workflow import (
    WorkflowCreate, WorkflowUpdate, WorkflowResponse, WorkflowListResponse,
    WorkflowRunRequest, WorkflowRunResponse, WorkflowRunListResponse,
    WorkflowTemplateResponse
)
from app.api.deps import get_current_user, get_organization, get_organization_member, require_role
from app.services.workflow_engine import WorkflowEngine

router = APIRouter(prefix="/organizations/{org_id}/workflows", tags=["Workflows"])


@router.get("/", response_model=List[WorkflowListResponse])
async def list_workflows(
    org_id: UUID,
    status_filter: Optional[WorkflowStatus] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """List all workflows for an organization"""
    query = select(Workflow).where(
        Workflow.organization_id == org_id,
        Workflow.is_template == False
    )
    
    if status_filter:
        query = query.where(Workflow.status == status_filter)
    
    if search:
        query = query.where(Workflow.name.ilike(f"%{search}%"))
    
    query = query.order_by(Workflow.updated_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    result = await db.execute(query)
    workflows = result.scalars().all()
    
    return workflows


@router.post("/", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    org_id: UUID,
    workflow_data: WorkflowCreate,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new workflow"""
    # Check workflow limit
    result = await db.execute(
        select(Subscription).where(Subscription.organization_id == org_id)
    )
    subscription = result.scalar_one_or_none()
    
    if subscription and subscription.workflow_limit != -1:
        if subscription.workflow_count >= subscription.workflow_limit:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail="Workflow limit reached. Please upgrade your plan."
            )
    
    # Create workflow
    workflow = Workflow(
        organization_id=org_id,
        created_by=current_user.id,
        name=workflow_data.name,
        description=workflow_data.description,
        trigger_type=workflow_data.trigger_type,
        trigger_config=workflow_data.trigger_config,
        variables=workflow_data.variables,
        timeout_seconds=workflow_data.timeout_seconds,
        retry_count=workflow_data.retry_count,
    )
    db.add(workflow)
    await db.flush()
    
    # Create steps
    steps_config = []
    for i, step_data in enumerate(workflow_data.steps):
        step = WorkflowStep(
            workflow_id=workflow.id,
            name=step_data.name,
            step_type=step_data.step_type,
            order_index=i,
            config=step_data.config,
            input_mapping=step_data.input_mapping,
            output_mapping=step_data.output_mapping,
            condition=step_data.condition,
            continue_on_error=step_data.continue_on_error,
            timeout_seconds=step_data.timeout_seconds,
        )
        db.add(step)
        steps_config.append(step_data.model_dump())
    
    workflow.steps_config = {"steps": steps_config}
    
    # Update subscription count
    if subscription:
        subscription.workflow_count += 1
    
    await db.commit()
    await db.refresh(workflow)
    
    return workflow


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    org_id: UUID,
    workflow_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get workflow details"""
    result = await db.execute(
        select(Workflow).where(
            Workflow.id == workflow_id,
            Workflow.organization_id == org_id
        )
    )
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    return workflow


@router.patch("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    org_id: UUID,
    workflow_id: UUID,
    update_data: WorkflowUpdate,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Update a workflow"""
    result = await db.execute(
        select(Workflow).where(
            Workflow.id == workflow_id,
            Workflow.organization_id == org_id
        )
    )
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    update_dict = update_data.model_dump(exclude_unset=True)
    
    # Handle steps update
    if "steps" in update_dict:
        # Delete existing steps
        await db.execute(
            select(WorkflowStep).where(WorkflowStep.workflow_id == workflow_id)
        )
        
        steps_config = []
        for i, step_data in enumerate(update_dict.pop("steps")):
            step = WorkflowStep(
                workflow_id=workflow.id,
                name=step_data["name"],
                step_type=step_data["step_type"],
                order_index=i,
                config=step_data.get("config"),
                input_mapping=step_data.get("input_mapping"),
                output_mapping=step_data.get("output_mapping"),
                condition=step_data.get("condition"),
                continue_on_error=step_data.get("continue_on_error", False),
                timeout_seconds=step_data.get("timeout_seconds", 300),
            )
            db.add(step)
            steps_config.append(step_data)
        
        workflow.steps_config = {"steps": steps_config}
    
    for key, value in update_dict.items():
        setattr(workflow, key, value)
    
    await db.commit()
    await db.refresh(workflow)
    
    return workflow


@router.delete("/{workflow_id}")
async def delete_workflow(
    org_id: UUID,
    workflow_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Delete a workflow"""
    result = await db.execute(
        select(Workflow).where(
            Workflow.id == workflow_id,
            Workflow.organization_id == org_id
        )
    )
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    await db.delete(workflow)
    
    # Update subscription count
    result = await db.execute(
        select(Subscription).where(Subscription.organization_id == org_id)
    )
    subscription = result.scalar_one_or_none()
    if subscription and subscription.workflow_count > 0:
        subscription.workflow_count -= 1
    
    await db.commit()
    
    return {"message": "Workflow deleted"}


@router.post("/{workflow_id}/run", response_model=WorkflowRunResponse)
async def run_workflow(
    org_id: UUID,
    workflow_id: UUID,
    run_request: WorkflowRunRequest,
    background_tasks: BackgroundTasks,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Execute a workflow"""
    result = await db.execute(
        select(Workflow).where(
            Workflow.id == workflow_id,
            Workflow.organization_id == org_id
        )
    )
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    if workflow.status != WorkflowStatus.ACTIVE and workflow.status != WorkflowStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot run workflow with status: {workflow.status}"
        )
    
    # Execute workflow
    engine = WorkflowEngine(db)
    run = await engine.execute_workflow(
        workflow=workflow,
        input_data=run_request.input_data,
        triggered_by=current_user.id
    )
    
    return run


@router.get("/{workflow_id}/runs", response_model=WorkflowRunListResponse)
async def list_workflow_runs(
    org_id: UUID,
    workflow_id: UUID,
    status_filter: Optional[WorkflowRunStatus] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """List workflow run history"""
    # Verify workflow belongs to org
    result = await db.execute(
        select(Workflow).where(
            Workflow.id == workflow_id,
            Workflow.organization_id == org_id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    
    # Get runs
    query = select(WorkflowRun).where(WorkflowRun.workflow_id == workflow_id)
    
    if status_filter:
        query = query.where(WorkflowRun.status == status_filter)
    
    # Count total
    count_result = await db.execute(
        select(func.count(WorkflowRun.id)).where(WorkflowRun.workflow_id == workflow_id)
    )
    total = count_result.scalar()
    
    query = query.order_by(WorkflowRun.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    result = await db.execute(query)
    runs = result.scalars().all()
    
    return WorkflowRunListResponse(
        runs=runs,
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{workflow_id}/runs/{run_id}", response_model=WorkflowRunResponse)
async def get_workflow_run(
    org_id: UUID,
    workflow_id: UUID,
    run_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get details of a specific workflow run"""
    result = await db.execute(
        select(WorkflowRun).where(
            WorkflowRun.id == run_id,
            WorkflowRun.workflow_id == workflow_id
        )
    )
    run = result.scalar_one_or_none()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow run not found"
        )
    
    return run


# Templates endpoint
@router.get("/templates/", response_model=List[WorkflowTemplateResponse])
async def list_workflow_templates(
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """List available workflow templates"""
    query = select(Workflow).where(Workflow.is_template == True)
    
    if category:
        query = query.where(Workflow.template_category == category)
    
    result = await db.execute(query)
    templates = result.scalars().all()
    
    return templates
