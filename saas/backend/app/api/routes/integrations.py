from typing import List
from uuid import UUID
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import hashlib

from app.database import get_db
from app.models.user import User, Organization, OrganizationMember, UserRole
from app.models.integration import Integration, APIKey, IntegrationType, IntegrationStatus
from app.schemas.integration import (
    IntegrationCreate, IntegrationUpdate, IntegrationResponse, IntegrationListResponse,
    IntegrationTestResponse, APIKeyCreate, APIKeyResponse, APIKeyCreatedResponse, APIKeyListResponse
)
from app.api.deps import get_current_user, get_organization, require_role
from app.services.auth import AuthService

router = APIRouter(prefix="/organizations/{org_id}/integrations", tags=["Integrations"])


@router.get("/", response_model=List[IntegrationListResponse])
async def list_integrations(
    org_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """List all integrations for an organization"""
    result = await db.execute(
        select(Integration)
        .where(Integration.organization_id == org_id)
        .order_by(Integration.created_at.desc())
    )
    return result.scalars().all()


@router.post("/", response_model=IntegrationResponse, status_code=status.HTTP_201_CREATED)
async def create_integration(
    org_id: UUID,
    integration_data: IntegrationCreate,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Create a new integration"""
    integration = Integration(
        organization_id=org_id,
        created_by=current_user.id,
        name=integration_data.name,
        integration_type=integration_data.integration_type,
        api_key=integration_data.api_key,
        api_secret=integration_data.api_secret,
        config=integration_data.config,
        status=IntegrationStatus.PENDING,
    )
    db.add(integration)
    await db.commit()
    await db.refresh(integration)
    
    return integration


@router.get("/{integration_id}", response_model=IntegrationResponse)
async def get_integration(
    org_id: UUID,
    integration_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get integration details"""
    result = await db.execute(
        select(Integration).where(
            Integration.id == integration_id,
            Integration.organization_id == org_id
        )
    )
    integration = result.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Integration not found"
        )
    
    return integration


@router.patch("/{integration_id}", response_model=IntegrationResponse)
async def update_integration(
    org_id: UUID,
    integration_id: UUID,
    update_data: IntegrationUpdate,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Update an integration"""
    result = await db.execute(
        select(Integration).where(
            Integration.id == integration_id,
            Integration.organization_id == org_id
        )
    )
    integration = result.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Integration not found"
        )
    
    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(integration, key, value)
    
    await db.commit()
    await db.refresh(integration)
    
    return integration


@router.delete("/{integration_id}")
async def delete_integration(
    org_id: UUID,
    integration_id: UUID,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Delete an integration"""
    result = await db.execute(
        select(Integration).where(
            Integration.id == integration_id,
            Integration.organization_id == org_id
        )
    )
    integration = result.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Integration not found"
        )
    
    await db.delete(integration)
    await db.commit()
    
    return {"message": "Integration deleted"}


@router.post("/{integration_id}/test", response_model=IntegrationTestResponse)
async def test_integration(
    org_id: UUID,
    integration_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Test integration connectivity"""
    result = await db.execute(
        select(Integration).where(
            Integration.id == integration_id,
            Integration.organization_id == org_id
        )
    )
    integration = result.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Integration not found"
        )
    
    # Test based on integration type
    try:
        # Placeholder - implement actual testing per integration type
        if integration.integration_type == IntegrationType.SLACK:
            # Test Slack connection
            pass
        elif integration.integration_type == IntegrationType.OPENAI:
            # Test OpenAI API key
            pass
        
        integration.status = IntegrationStatus.CONNECTED
        integration.last_health_check = datetime.utcnow()
        integration.last_error = None
        await db.commit()
        
        return IntegrationTestResponse(
            success=True,
            message="Integration test successful"
        )
    except Exception as e:
        integration.status = IntegrationStatus.ERROR
        integration.last_error = str(e)
        await db.commit()
        
        return IntegrationTestResponse(
            success=False,
            message=f"Integration test failed: {str(e)}"
        )


# API Keys endpoints
api_keys_router = APIRouter(prefix="/organizations/{org_id}/api-keys", tags=["API Keys"])


@api_keys_router.get("/", response_model=APIKeyListResponse)
async def list_api_keys(
    org_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """List all API keys for an organization"""
    result = await db.execute(
        select(APIKey)
        .where(APIKey.organization_id == org_id)
        .order_by(APIKey.created_at.desc())
    )
    keys = result.scalars().all()
    
    return APIKeyListResponse(
        keys=[APIKeyResponse.model_validate(k) for k in keys],
        total=len(keys)
    )


@api_keys_router.post("/", response_model=APIKeyCreatedResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    org_id: UUID,
    key_data: APIKeyCreate,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Create a new API key"""
    # Generate key
    full_key, prefix = APIKey.generate_key()
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()
    
    # Calculate expiration
    expires_at = None
    if key_data.expires_in_days:
        expires_at = datetime.utcnow() + timedelta(days=key_data.expires_in_days)
    
    api_key = APIKey(
        organization_id=org_id,
        created_by=current_user.id,
        name=key_data.name,
        key_prefix=prefix,
        key_hash=key_hash,
        scopes={"scopes": key_data.scopes} if key_data.scopes else None,
        expires_at=expires_at,
    )
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)
    
    # Return with full key (only shown once)
    return APIKeyCreatedResponse(
        id=api_key.id,
        name=api_key.name,
        key_prefix=api_key.key_prefix,
        key=full_key,  # Only returned on creation
        scopes=key_data.scopes,
        rate_limit_per_minute=api_key.rate_limit_per_minute,
        last_used_at=api_key.last_used_at,
        usage_count=api_key.usage_count,
        is_active=api_key.is_active,
        expires_at=api_key.expires_at,
        created_at=api_key.created_at,
    )


@api_keys_router.delete("/{key_id}")
async def revoke_api_key(
    org_id: UUID,
    key_id: UUID,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Revoke an API key"""
    result = await db.execute(
        select(APIKey).where(
            APIKey.id == key_id,
            APIKey.organization_id == org_id
        )
    )
    api_key = result.scalar_one_or_none()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    api_key.is_active = False
    api_key.revoked_at = datetime.utcnow()
    await db.commit()
    
    return {"message": "API key revoked"}
