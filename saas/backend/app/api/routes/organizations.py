from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.user import User, Organization, OrganizationMember, UserRole
from app.schemas.user import (
    OrganizationResponse, OrganizationUpdate, OrganizationMemberResponse,
    InviteMemberRequest, UpdateMemberRoleRequest, OrganizationBrief
)
from app.api.deps import get_current_user, get_organization, get_organization_member, require_role

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("/", response_model=List[OrganizationBrief])
async def list_my_organizations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all organizations the user belongs to"""
    result = await db.execute(
        select(Organization, OrganizationMember.role)
        .join(OrganizationMember, Organization.id == OrganizationMember.organization_id)
        .where(OrganizationMember.user_id == current_user.id)
    )
    
    organizations = []
    for org, role in result.all():
        organizations.append(OrganizationBrief(
            id=org.id,
            name=org.name,
            slug=org.slug,
            logo_url=org.logo_url,
            role=role,
        ))
    
    return organizations


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization_details(
    org_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """Get organization details"""
    # Get member count
    result = await db.execute(
        select(func.count(OrganizationMember.id))
        .where(OrganizationMember.organization_id == org_id)
    )
    member_count = result.scalar()
    
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        website=org.website,
        industry=org.industry,
        size=org.size,
        logo_url=org.logo_url,
        is_active=org.is_active,
        created_at=org.created_at,
        member_count=member_count,
    )


@router.patch("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: UUID,
    update_data: OrganizationUpdate,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Update organization (admin/owner only)"""
    update_dict = update_data.model_dump(exclude_unset=True)
    
    for key, value in update_dict.items():
        setattr(org, key, value)
    
    await db.commit()
    await db.refresh(org)
    
    return org


@router.get("/{org_id}/members", response_model=List[OrganizationMemberResponse])
async def list_organization_members(
    org_id: UUID,
    org: Organization = Depends(get_organization),
    db: AsyncSession = Depends(get_db)
):
    """List all members of an organization"""
    result = await db.execute(
        select(OrganizationMember, User)
        .join(User, OrganizationMember.user_id == User.id)
        .where(OrganizationMember.organization_id == org_id)
    )
    
    members = []
    for membership, user in result.all():
        members.append(OrganizationMemberResponse(
            id=membership.id,
            user_id=membership.user_id,
            role=membership.role,
            joined_at=membership.joined_at,
            user=user,
        ))
    
    return members


@router.post("/{org_id}/members/invite")
async def invite_member(
    org_id: UUID,
    invite: InviteMemberRequest,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Invite a new member to the organization"""
    # Check if user exists
    result = await db.execute(select(User).where(User.email == invite.email))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User with this email not found. They need to register first."
        )
    
    # Check if already a member
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user.id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already a member of this organization"
        )
    
    # Create membership
    new_membership = OrganizationMember(
        user_id=user.id,
        organization_id=org_id,
        role=invite.role,
        invited_by=current_user.id,
    )
    db.add(new_membership)
    await db.commit()
    
    # TODO: Send invitation email
    
    return {"message": f"User {invite.email} has been added to the organization"}


@router.patch("/{org_id}/members/{member_id}")
async def update_member_role(
    org_id: UUID,
    member_id: UUID,
    update: UpdateMemberRoleRequest,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER)),
    db: AsyncSession = Depends(get_db)
):
    """Update a member's role (owner only)"""
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.id == member_id,
            OrganizationMember.organization_id == org_id
        )
    )
    target_member = result.scalar_one_or_none()
    
    if not target_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )
    
    # Prevent changing own role
    if target_member.user_id == membership.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own role"
        )
    
    target_member.role = update.role
    await db.commit()
    
    return {"message": "Member role updated"}


@router.delete("/{org_id}/members/{member_id}")
async def remove_member(
    org_id: UUID,
    member_id: UUID,
    org: Organization = Depends(get_organization),
    membership: OrganizationMember = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Remove a member from the organization"""
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.id == member_id,
            OrganizationMember.organization_id == org_id
        )
    )
    target_member = result.scalar_one_or_none()
    
    if not target_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )
    
    # Prevent removing owner
    if target_member.role == UserRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove the organization owner"
        )
    
    # Prevent self-removal via this endpoint
    if target_member.user_id == membership.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use the leave endpoint to leave the organization"
        )
    
    await db.delete(target_member)
    await db.commit()
    
    return {"message": "Member removed from organization"}
