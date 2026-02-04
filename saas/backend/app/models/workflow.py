from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Integer, DateTime, ForeignKey, Enum as SQLEnum, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import enum

from app.database import Base


class WorkflowStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


class WorkflowRunStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"


class TriggerType(str, enum.Enum):
    MANUAL = "manual"
    SCHEDULE = "schedule"
    WEBHOOK = "webhook"
    EVENT = "event"
    API = "api"


class StepType(str, enum.Enum):
    # AI Steps
    AI_TEXT_GENERATION = "ai_text_generation"
    AI_SUMMARIZATION = "ai_summarization"
    AI_CLASSIFICATION = "ai_classification"
    AI_EXTRACTION = "ai_extraction"
    AI_TRANSLATION = "ai_translation"
    AI_SENTIMENT = "ai_sentiment"
    
    # Data Steps
    HTTP_REQUEST = "http_request"
    DATABASE_QUERY = "database_query"
    DATA_TRANSFORM = "data_transform"
    DATA_FILTER = "data_filter"
    DATA_MERGE = "data_merge"
    
    # Integration Steps
    SLACK_MESSAGE = "slack_message"
    EMAIL_SEND = "email_send"
    SALESFORCE_ACTION = "salesforce_action"
    HUBSPOT_ACTION = "hubspot_action"
    GOOGLE_SHEETS = "google_sheets"
    
    # Control Flow
    CONDITION = "condition"
    LOOP = "loop"
    DELAY = "delay"
    PARALLEL = "parallel"
    
    # Custom
    CUSTOM_CODE = "custom_code"
    CUSTOM_WEBHOOK = "custom_webhook"


class Workflow(Base):
    __tablename__ = "workflows"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[WorkflowStatus] = mapped_column(SQLEnum(WorkflowStatus), default=WorkflowStatus.DRAFT)
    
    trigger_type: Mapped[TriggerType] = mapped_column(SQLEnum(TriggerType), default=TriggerType.MANUAL)
    trigger_config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Workflow definition
    steps_config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)  # Full workflow definition
    variables: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)  # Workflow variables
    
    # Execution settings
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=3600)
    retry_count: Mapped[int] = mapped_column(Integer, default=3)
    retry_delay_seconds: Mapped[int] = mapped_column(Integer, default=60)
    
    # Stats
    run_count: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    is_template: Mapped[bool] = mapped_column(Boolean, default=False)
    template_category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="workflows")
    runs: Mapped[List["WorkflowRun"]] = relationship(back_populates="workflow", cascade="all, delete-orphan")
    steps: Mapped[List["WorkflowStep"]] = relationship(back_populates="workflow", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Workflow {self.name}>"


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("workflows.id", ondelete="CASCADE"),
        nullable=False
    )
    triggered_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    status: Mapped[WorkflowRunStatus] = mapped_column(SQLEnum(WorkflowRunStatus), default=WorkflowRunStatus.PENDING)
    trigger_type: Mapped[TriggerType] = mapped_column(SQLEnum(TriggerType), default=TriggerType.MANUAL)
    
    # Input/Output
    input_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    output_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Error handling
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_step_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    
    # Timing
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Cost tracking
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    api_calls_made: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost: Mapped[float] = mapped_column(default=0.0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workflow: Mapped["Workflow"] = relationship(back_populates="runs")
    step_executions: Mapped[List["WorkflowStepExecution"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<WorkflowRun {self.id} - {self.status}>"


class WorkflowStep(Base):
    __tablename__ = "workflow_steps"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("workflows.id", ondelete="CASCADE"),
        nullable=False
    )
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    step_type: Mapped[StepType] = mapped_column(SQLEnum(StepType), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    
    config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    input_mapping: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    output_mapping: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Conditional execution
    condition: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Error handling
    continue_on_error: Mapped[bool] = mapped_column(Boolean, default=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=300)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workflow: Mapped["Workflow"] = relationship(back_populates="steps")
    
    def __repr__(self) -> str:
        return f"<WorkflowStep {self.name} - {self.step_type}>"


class WorkflowStepExecution(Base):
    __tablename__ = "workflow_step_executions"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("workflow_runs.id", ondelete="CASCADE"),
        nullable=False
    )
    step_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    
    status: Mapped[WorkflowRunStatus] = mapped_column(SQLEnum(WorkflowRunStatus), default=WorkflowRunStatus.PENDING)
    
    input_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    output_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Relationships
    run: Mapped["WorkflowRun"] = relationship(back_populates="step_executions")
    
    def __repr__(self) -> str:
        return f"<WorkflowStepExecution {self.step_id} - {self.status}>"


from app.models.user import Organization
