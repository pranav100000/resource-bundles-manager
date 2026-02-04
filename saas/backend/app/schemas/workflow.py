from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
from app.models.workflow import WorkflowStatus, WorkflowRunStatus, TriggerType, StepType


class WorkflowStepConfig(BaseModel):
    id: Optional[str] = None
    name: str
    step_type: StepType
    config: Dict[str, Any] = {}
    input_mapping: Optional[Dict[str, str]] = None
    output_mapping: Optional[Dict[str, str]] = None
    condition: Optional[str] = None
    continue_on_error: bool = False
    timeout_seconds: int = 300


class TriggerConfig(BaseModel):
    type: TriggerType
    schedule: Optional[str] = None  # Cron expression for schedule trigger
    webhook_path: Optional[str] = None
    event_type: Optional[str] = None


class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    trigger_type: TriggerType = TriggerType.MANUAL
    trigger_config: Optional[Dict[str, Any]] = None
    steps: List[WorkflowStepConfig] = []
    variables: Optional[Dict[str, Any]] = None
    timeout_seconds: int = 3600
    retry_count: int = 3


class WorkflowUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[WorkflowStatus] = None
    trigger_type: Optional[TriggerType] = None
    trigger_config: Optional[Dict[str, Any]] = None
    steps: Optional[List[WorkflowStepConfig]] = None
    variables: Optional[Dict[str, Any]] = None
    timeout_seconds: Optional[int] = None
    retry_count: Optional[int] = None


class WorkflowResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    status: WorkflowStatus
    trigger_type: TriggerType
    trigger_config: Optional[Dict[str, Any]]
    steps_config: Optional[Dict[str, Any]]
    variables: Optional[Dict[str, Any]]
    run_count: int
    success_count: int
    failure_count: int
    last_run_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class WorkflowListResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    status: WorkflowStatus
    trigger_type: TriggerType
    run_count: int
    success_count: int
    failure_count: int
    last_run_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


class WorkflowRunRequest(BaseModel):
    input_data: Optional[Dict[str, Any]] = None


class WorkflowRunResponse(BaseModel):
    id: UUID
    workflow_id: UUID
    status: WorkflowRunStatus
    trigger_type: TriggerType
    input_data: Optional[Dict[str, Any]]
    output_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[int]
    tokens_used: int
    api_calls_made: int
    estimated_cost: float
    created_at: datetime
    
    class Config:
        from_attributes = True


class WorkflowRunListResponse(BaseModel):
    runs: List[WorkflowRunResponse]
    total: int
    page: int
    per_page: int


class WorkflowStepExecutionResponse(BaseModel):
    id: UUID
    step_id: UUID
    status: WorkflowRunStatus
    input_data: Optional[Dict[str, Any]]
    output_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[int]
    
    class Config:
        from_attributes = True


# Template schemas
class WorkflowTemplateResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    template_category: Optional[str]
    trigger_type: TriggerType
    steps_config: Optional[Dict[str, Any]]
    
    class Config:
        from_attributes = True
