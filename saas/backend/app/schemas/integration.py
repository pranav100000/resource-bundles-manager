from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
from app.models.integration import IntegrationType, IntegrationStatus


class IntegrationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    integration_type: IntegrationType
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    config: Optional[Dict[str, Any]] = None


class IntegrationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    config: Optional[Dict[str, Any]] = None


class IntegrationResponse(BaseModel):
    id: UUID
    name: str
    integration_type: IntegrationType
    status: IntegrationStatus
    config: Optional[Dict[str, Any]]
    webhook_url: Optional[str]
    last_health_check: Optional[datetime]
    last_error: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class IntegrationListResponse(BaseModel):
    id: UUID
    name: str
    integration_type: IntegrationType
    status: IntegrationStatus
    last_health_check: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


class OAuthCallbackRequest(BaseModel):
    code: str
    state: str


class IntegrationTestResponse(BaseModel):
    success: bool
    message: str
    details: Optional[Dict[str, Any]] = None


# API Key schemas
class APIKeyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    scopes: Optional[List[str]] = None
    expires_in_days: Optional[int] = None


class APIKeyResponse(BaseModel):
    id: UUID
    name: str
    key_prefix: str
    scopes: Optional[List[str]]
    rate_limit_per_minute: int
    last_used_at: Optional[datetime]
    usage_count: int
    is_active: bool
    expires_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


class APIKeyCreatedResponse(APIKeyResponse):
    key: str  # Full key, only shown once


class APIKeyListResponse(BaseModel):
    keys: List[APIKeyResponse]
    total: int
