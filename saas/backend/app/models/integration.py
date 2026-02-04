from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, ForeignKey, Enum as SQLEnum, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import enum
import secrets

from app.database import Base


class IntegrationType(str, enum.Enum):
    SLACK = "slack"
    SALESFORCE = "salesforce"
    HUBSPOT = "hubspot"
    GOOGLE_WORKSPACE = "google_workspace"
    MICROSOFT_365 = "microsoft_365"
    JIRA = "jira"
    ZENDESK = "zendesk"
    SHOPIFY = "shopify"
    STRIPE = "stripe"
    TWILIO = "twilio"
    SENDGRID = "sendgrid"
    AWS = "aws"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    POSTGRES = "postgres"
    MYSQL = "mysql"
    MONGODB = "mongodb"
    WEBHOOK = "webhook"
    CUSTOM = "custom"


class IntegrationStatus(str, enum.Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    PENDING = "pending"


class Integration(Base):
    __tablename__ = "integrations"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    integration_type: Mapped[IntegrationType] = mapped_column(SQLEnum(IntegrationType), nullable=False)
    status: Mapped[IntegrationStatus] = mapped_column(SQLEnum(IntegrationStatus), default=IntegrationStatus.PENDING)
    
    # OAuth tokens (encrypted in production)
    access_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    refresh_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # API credentials (encrypted in production)
    api_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    api_secret: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Configuration
    config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    webhook_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Health check
    last_health_check: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="integrations")
    
    def __repr__(self) -> str:
        return f"<Integration {self.name} - {self.integration_type}>"


class APIKey(Base):
    __tablename__ = "api_keys"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(12), nullable=False)  # First 8 chars for identification
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False)  # Hashed full key
    
    # Permissions
    scopes: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)  # e.g., ["workflows:read", "workflows:write"]
    
    # Rate limiting
    rate_limit_per_minute: Mapped[int] = mapped_column(default=60)
    
    # Usage
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    usage_count: Mapped[int] = mapped_column(default=0)
    
    # Lifecycle
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="api_keys")
    
    @staticmethod
    def generate_key() -> tuple[str, str]:
        """Generate a new API key and return (full_key, prefix)"""
        key = f"fai_{secrets.token_urlsafe(32)}"
        prefix = key[:12]
        return key, prefix
    
    def __repr__(self) -> str:
        return f"<APIKey {self.name} - {self.key_prefix}...>"


from app.models.user import Organization
