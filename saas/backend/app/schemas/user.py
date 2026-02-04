from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from app.models.user import UserRole


class UserBase(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)
    organization_name: Optional[str] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    avatar_url: Optional[str] = None


class UserResponse(UserBase):
    id: UUID
    avatar_url: Optional[str] = None
    is_active: bool
    is_verified: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserWithOrganizations(UserResponse):
    organizations: List["OrganizationBrief"] = []


# Organization schemas
class OrganizationBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    website: Optional[str] = None
    industry: Optional[str] = None
    size: Optional[str] = None


class OrganizationCreate(OrganizationBase):
    pass


class OrganizationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    logo_url: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    size: Optional[str] = None


class OrganizationBrief(BaseModel):
    id: UUID
    name: str
    slug: str
    logo_url: Optional[str] = None
    role: UserRole
    
    class Config:
        from_attributes = True


class OrganizationResponse(OrganizationBase):
    id: UUID
    slug: str
    logo_url: Optional[str] = None
    is_active: bool
    created_at: datetime
    member_count: int = 0
    
    class Config:
        from_attributes = True


class OrganizationMemberResponse(BaseModel):
    id: UUID
    user_id: UUID
    role: UserRole
    joined_at: datetime
    user: UserResponse
    
    class Config:
        from_attributes = True


class InviteMemberRequest(BaseModel):
    email: EmailStr
    role: UserRole = UserRole.MEMBER


class UpdateMemberRoleRequest(BaseModel):
    role: UserRole


UserWithOrganizations.model_rebuild()
