"""
Client API endpoints for managing therapist/coach relationships
"""
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db_session, get_database
from app.core.auth import RequiresAuth
from app.models.user import User, UserType
from app.models.relationship import (
    ClientTherapistRelationship,
    RelationshipStatus,
    InviteTherapistRequest,
    InvitationResponse,
    RelationshipResponse,
    TherapistListResponse,
    TherapistInfo,
    UpdatePermissionsRequest,
    SessionNoteResponse,
    SessionNoteList,
)

router = APIRouter(prefix="/client", tags=["Client"])


@router.post(
    "/invite-therapist",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Invite a therapist or coach"
)
async def invite_therapist(
    request: InviteTherapistRequest,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: RequiresAuth
) -> InvitationResponse:
    """
    Invite a therapist or coach to access your journal data.
    
    - **therapist_email**: Email of the therapist to invite
    - **permissions**: What data the therapist can access
    
    Creates a pending relationship that becomes active once therapist accepts.
    
    Requires authentication.
    """
    client_id = current_user.id
    
    # Find therapist by email
    query = select(User).where(User.email == request.therapist_email)
    result = await db.execute(query)
    therapist = result.scalar_one_or_none()
    
    if not therapist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No user found with email {request.therapist_email}"
        )
    
    # Verify the user is a therapist or coach
    if therapist.user_type not in [UserType.THERAPIST.value, UserType.COACH.value]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User {request.therapist_email} is not a therapist or coach"
        )
    
    # Check if you're trying to invite yourself
    if therapist.id == client_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot invite yourself as a therapist"
        )
    
    # Check if relationship already exists
    existing_query = select(ClientTherapistRelationship).where(
        and_(
            ClientTherapistRelationship.client_id == client_id,
            ClientTherapistRelationship.therapist_id == therapist.id
        )
    )
    existing_result = await db.execute(existing_query)
    existing_relationship = existing_result.scalar_one_or_none()
    
    if existing_relationship:
        if existing_relationship.status == RelationshipStatus.ACTIVE.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You already have an active relationship with this therapist"
            )
        elif existing_relationship.status == RelationshipStatus.PENDING.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You already have a pending invitation with this therapist"
            )
        else:  # REVOKED
            # Reactivate the relationship
            existing_relationship.status = RelationshipStatus.ACTIVE.value
            existing_relationship.permissions = request.permissions.model_dump()
            await db.commit()
            await db.refresh(existing_relationship)
            
            return InvitationResponse(
                message="Therapist access restored successfully",
                relationship=RelationshipResponse.model_validate(existing_relationship)
            )
    
    # Create new relationship
    relationship = ClientTherapistRelationship(
        client_id=client_id,
        therapist_id=therapist.id,
        status=RelationshipStatus.ACTIVE.value,  # Active immediately (no acceptance needed)
        permissions=request.permissions.model_dump()
    )
    
    db.add(relationship)
    await db.commit()
    await db.refresh(relationship)
    
    return InvitationResponse(
        message=f"Successfully granted access to {therapist.name}",
        relationship=RelationshipResponse.model_validate(relationship)
    )


@router.get(
    "/therapists",
    response_model=TherapistListResponse,
    summary="Get list of therapists"
)
async def get_therapists(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: RequiresAuth
) -> TherapistListResponse:
    """
    Get list of all therapists/coaches who have access to your data.
    
    Shows relationship status and permissions for each therapist.
    
    Requires authentication.
    """
    client_id = current_user.id
    
    # Get all relationships with therapist details
    query = select(
        ClientTherapistRelationship,
        User
    ).join(
        User,
        ClientTherapistRelationship.therapist_id == User.id
    ).where(
        ClientTherapistRelationship.client_id == client_id
    )
    
    result = await db.execute(query)
    relationships_with_therapists = result.all()
    
    therapists = []
    active_count = 0
    pending_count = 0
    
    for relationship, therapist_user in relationships_with_therapists:
        if relationship.status == RelationshipStatus.ACTIVE.value:
            active_count += 1
        elif relationship.status == RelationshipStatus.PENDING.value:
            pending_count += 1
        
        therapist_info = TherapistInfo(
            id=therapist_user.id,
            name=therapist_user.name,
            email=therapist_user.email,
            user_type=therapist_user.user_type,
            status=relationship.status,
            since=relationship.created_at,
            permissions=relationship.permissions
        )
        therapists.append(therapist_info)
    
    # Sort by creation date (most recent first)
    therapists.sort(key=lambda t: t.since, reverse=True)
    
    return TherapistListResponse(
        therapists=therapists,
        total=len(therapists),
        active=active_count,
        pending=pending_count
    )


@router.patch(
    "/therapists/{therapist_id}/permissions",
    response_model=RelationshipResponse,
    summary="Update therapist permissions"
)
async def update_therapist_permissions(
    therapist_id: int,
    request: UpdatePermissionsRequest,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: RequiresAuth
) -> RelationshipResponse:
    """
    Update what data a therapist can access.
    
    You can enable/disable:
    - **read_journals**: Access to read your journal entries
    - **view_analytics**: Access to your mood trends and analytics
    - **add_notes**: Ability to add session notes
    
    Requires authentication.
    """
    client_id = current_user.id
    
    # Find the relationship
    query = select(ClientTherapistRelationship).where(
        and_(
            ClientTherapistRelationship.client_id == client_id,
            ClientTherapistRelationship.therapist_id == therapist_id
        )
    )
    result = await db.execute(query)
    relationship = result.scalar_one_or_none()
    
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No relationship found with this therapist"
        )
    
    if relationship.status == RelationshipStatus.REVOKED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update permissions for revoked relationship. Invite therapist again instead."
        )
    
    # Update permissions
    relationship.permissions = request.permissions.model_dump()
    await db.commit()
    await db.refresh(relationship)
    
    return RelationshipResponse.model_validate(relationship)


@router.delete(
    "/therapists/{therapist_id}",
    status_code=status.HTTP_200_OK,
    summary="Revoke therapist access"
)
async def revoke_therapist_access(
    therapist_id: int,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: RequiresAuth
) -> dict:
    """
    Revoke a therapist's access to your data.
    
    This will prevent them from viewing your journals and analytics.
    Session notes they created will remain visible to you.
    
    Requires authentication.
    """
    client_id = current_user.id
    
    # Find the relationship
    query = select(ClientTherapistRelationship).where(
        and_(
            ClientTherapistRelationship.client_id == client_id,
            ClientTherapistRelationship.therapist_id == therapist_id
        )
    )
    result = await db.execute(query)
    relationship = result.scalar_one_or_none()
    
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No relationship found with this therapist"
        )
    
    if relationship.status == RelationshipStatus.REVOKED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Access already revoked"
        )
    
    # Revoke access
    relationship.status = RelationshipStatus.REVOKED.value
    await db.commit()
    
    return {
        "message": "Therapist access revoked successfully",
        "therapist_id": therapist_id
    }


@router.get(
    "/session-notes",
    response_model=SessionNoteList,
    summary="Get all session notes about me",
    description="Client can view all session notes written about them by their therapists"
)
async def get_my_session_notes(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth,
    page: int = 1,
    limit: int = 20
):
    """
    Get all session notes written about the authenticated client.
    
    Returns notes from all therapists who have written notes about this client,
    sorted by session_date (newest first).
    
    Clients can see:
    - Session date
    - Therapist's notes
    - Mood observations
    - Tags
    - Who wrote the note (therapist_id)
    """
    # Validate pagination
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20
    
    skip = (page - 1) * limit
    
    # Query all notes for this client
    query = {"client_id": current_user.id}
    
    # Get total count
    total = await mongo_db.session_notes.count_documents(query)
    
    # Get paginated notes
    cursor = mongo_db.session_notes.find(query).sort("session_date", -1).skip(skip).limit(limit)
    notes = await cursor.to_list(length=limit)
    
    # Format responses
    note_responses = [
        SessionNoteResponse(
            id=str(note["_id"]),
            therapist_id=note["therapist_id"],
            client_id=note["client_id"],
            session_date=note["session_date"],
            content=note["content"],
            mood_observation=note.get("mood_observation"),
            tags=note.get("tags", []),
            created_at=note["created_at"],
            updated_at=note.get("updated_at")
        )
        for note in notes
    ]
    
    # Calculate pages
    pages = (total + limit - 1) // limit if total > 0 else 0
    
    return SessionNoteList(
        notes=note_responses,
        total=total,
        page=page,
        pages=pages
    )
