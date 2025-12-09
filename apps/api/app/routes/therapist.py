"""
Therapist/Coach API endpoints for managing clients
"""
from datetime import datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.core.database import get_database, get_db_session
from app.core.auth import RequiresAuth
from app.models.user import User, UserType
from app.models.relationship import (
    ClientTherapistRelationship,
    RelationshipStatus,
    ClientListResponse,
    ClientInfo,
    SessionNoteCreate,
    SessionNoteResponse,
    SessionNoteList,
)
from app.models.journal import JournalEntryResponse, JournalEntryList

router = APIRouter(prefix="/therapist", tags=["Therapist"])


async def verify_therapist_user(current_user: RequiresAuth) -> User:
    """Verify that the current user is a therapist or coach"""
    if current_user.user_type not in [UserType.THERAPIST.value, UserType.COACH.value]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only available to therapists and coaches"
        )
    return current_user


@router.get(
    "/clients",
    response_model=ClientListResponse,
    summary="Get list of clients"
)
async def get_clients(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)],
    status_filter: Optional[str] = None
) -> ClientListResponse:
    """
    Get list of all clients who have granted access to this therapist.
    
    Includes client information, relationship status, permissions, and recent activity.
    
    Query Parameters:
    - **status_filter**: Filter by relationship status (active, pending, revoked)
    
    Requires authentication as therapist or coach.
    """
    therapist_id = current_user.id
    
    # Build query for relationships
    query = select(
        ClientTherapistRelationship,
        User
    ).join(
        User,
        ClientTherapistRelationship.client_id == User.id
    ).where(
        ClientTherapistRelationship.therapist_id == therapist_id
    )
    
    # Apply status filter if provided
    if status_filter:
        query = query.where(ClientTherapistRelationship.status == status_filter)
    
    # Execute query
    result = await db.execute(query)
    relationships_with_users = result.all()
    
    # Prepare client list
    clients = []
    active_count = 0
    pending_count = 0
    
    for relationship, client_user in relationships_with_users:
        # Count statuses
        if relationship.status == RelationshipStatus.ACTIVE.value:
            active_count += 1
        elif relationship.status == RelationshipStatus.PENDING.value:
            pending_count += 1
        
        # Get client's journal statistics from MongoDB
        journal_stats = await mongo_db.journal_entries.aggregate([
            {"$match": {"user_id": str(client_user.id)}},
            {"$group": {
                "_id": None,
                "count": {"$sum": 1},
                "last_entry": {"$max": "$created_at"}
            }}
        ]).to_list(length=1)
        
        entry_count = 0
        last_journal_entry = None
        if journal_stats:
            entry_count = journal_stats[0].get("count", 0)
            last_journal_entry = journal_stats[0].get("last_entry")
        
        # Get recent mood from last entry
        recent_mood = None
        if last_journal_entry:
            last_entry = await mongo_db.journal_entries.find_one(
                {"user_id": str(client_user.id)},
                sort=[("created_at", -1)]
            )
            if last_entry and last_entry.get("analysis"):
                sentiment = last_entry["analysis"].get("sentiment", 0.0)
                if sentiment > 0.3:
                    recent_mood = "positive"
                elif sentiment < -0.3:
                    recent_mood = "negative"
                else:
                    recent_mood = "neutral"
        
        # Build client info
        client_info = ClientInfo(
            id=client_user.id,
            name=client_user.name,
            email=client_user.email,
            status=relationship.status,
            since=relationship.created_at,
            permissions=relationship.permissions,
            last_journal_entry=last_journal_entry,
            recent_mood=recent_mood,
            entry_count=entry_count
        )
        clients.append(client_info)
    
    # Sort clients by last activity (most recent first)
    clients.sort(
        key=lambda c: c.last_journal_entry or datetime.min,
        reverse=True
    )
    
    return ClientListResponse(
        clients=clients,
        total=len(clients),
        active=active_count,
        pending=pending_count
    )


@router.get(
    "/clients/{client_id}",
    response_model=ClientInfo,
    summary="Get specific client details"
)
async def get_client_details(
    client_id: int,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)]
) -> ClientInfo:
    """
    Get detailed information about a specific client.
    
    Requires active relationship with the client.
    """
    therapist_id = current_user.id
    
    # Check if relationship exists and is active
    query = select(
        ClientTherapistRelationship,
        User
    ).join(
        User,
        ClientTherapistRelationship.client_id == User.id
    ).where(
        and_(
            ClientTherapistRelationship.therapist_id == therapist_id,
            ClientTherapistRelationship.client_id == client_id
        )
    )
    
    result = await db.execute(query)
    relationship_data = result.first()
    
    if not relationship_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found or no relationship exists"
        )
    
    relationship, client_user = relationship_data
    
    # Get journal statistics
    journal_stats = await mongo_db.journal_entries.aggregate([
        {"$match": {"user_id": str(client_user.id)}},
        {"$group": {
            "_id": None,
            "count": {"$sum": 1},
            "last_entry": {"$max": "$created_at"}
        }}
    ]).to_list(length=1)
    
    entry_count = 0
    last_journal_entry = None
    if journal_stats:
        entry_count = journal_stats[0].get("count", 0)
        last_journal_entry = journal_stats[0].get("last_entry")
    
    # Get recent mood
    recent_mood = None
    if last_journal_entry:
        last_entry = await mongo_db.journal_entries.find_one(
            {"user_id": str(client_user.id)},
            sort=[("created_at", -1)]
        )
        if last_entry and last_entry.get("analysis"):
            sentiment = last_entry["analysis"].get("sentiment", 0.0)
            if sentiment > 0.3:
                recent_mood = "positive"
            elif sentiment < -0.3:
                recent_mood = "negative"
            else:
                recent_mood = "neutral"
    
    return ClientInfo(
        id=client_user.id,
        name=client_user.name,
        email=client_user.email,
        status=relationship.status,
        since=relationship.created_at,
        permissions=relationship.permissions,
        last_journal_entry=last_journal_entry,
        recent_mood=recent_mood,
        entry_count=entry_count
    )


# ==================== Permission Verification Utility ====================

async def verify_client_access(
    therapist_id: int,
    client_id: int,
    required_permission: str,
    db: AsyncSession
) -> ClientTherapistRelationship:
    """
    Verify therapist has active relationship with client and required permission.
    
    Args:
        therapist_id: ID of the therapist
        client_id: ID of the client
        required_permission: Permission key to check (e.g., 'read_journals')
        db: Database session
        
    Returns:
        ClientTherapistRelationship if access granted
        
    Raises:
        HTTPException: If no relationship or permission denied
    """
    # Get relationship
    query = select(ClientTherapistRelationship).where(
        and_(
            ClientTherapistRelationship.therapist_id == therapist_id,
            ClientTherapistRelationship.client_id == client_id
        )
    )
    result = await db.execute(query)
    relationship = result.scalar_one_or_none()
    
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No relationship found with this client"
        )
    
    if relationship.status != RelationshipStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Relationship status is '{relationship.status}'"
        )
    
    # Check permission
    if not relationship.permissions.get(required_permission, False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Permission '{required_permission}' not granted"
        )
    
    return relationship


# ==================== Journal Access Endpoints ====================

@router.get(
    "/clients/{client_id}/journals",
    response_model=JournalEntryList,
    summary="Get client's journal entries"
)
async def get_client_journals(
    client_id: int,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)],
    page: int = 1,
    limit: int = 20
) -> JournalEntryList:
    """
    Get paginated list of client's journal entries.
    
    Requires:
    - Active relationship with client
    - 'read_journals' permission
    
    Query Parameters:
    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 20, max: 100)
    
    Returns list of journal entries with analysis results.
    """
    therapist_id = current_user.id
    
    # Verify access and permission
    await verify_client_access(therapist_id, client_id, "read_journals", db)
    
    # Validate pagination
    if limit > 100:
        limit = 100
    if page < 1:
        page = 1
    
    skip = (page - 1) * limit
    
    # Get total count
    total = await mongo_db.journal_entries.count_documents(
        {"user_id": str(client_id)}
    )
    
    # Get entries
    cursor = mongo_db.journal_entries.find(
        {"user_id": str(client_id)}
    ).sort("created_at", -1).skip(skip).limit(limit)
    
    entries = []
    async for doc in cursor:
        entry = JournalEntryResponse(
            id=str(doc["_id"]),
            user_id=doc["user_id"],
            text=doc["text"],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            enc_blob=doc.get("enc_blob"),
            analysis=doc.get("analysis")
        )
        entries.append(entry)
    
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    
    return JournalEntryList(
        entries=entries,
        total=total,
        page=page,
        page_size=limit,
        total_pages=total_pages
    )


@router.get(
    "/clients/{client_id}/journals/{entry_id}",
    response_model=JournalEntryResponse,
    summary="Get specific journal entry"
)
async def get_client_journal_entry(
    client_id: int,
    entry_id: str,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)]
) -> JournalEntryResponse:
    """
    Get a specific journal entry by ID.
    
    Requires:
    - Active relationship with client
    - 'read_journals' permission
    
    Returns the journal entry with full analysis.
    """
    from bson import ObjectId
    from bson.errors import InvalidId
    
    therapist_id = current_user.id
    
    # Verify access and permission
    await verify_client_access(therapist_id, client_id, "read_journals", db)
    
    # Validate ObjectId
    try:
        oid = ObjectId(entry_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid entry ID format"
        )
    
    # Get entry
    entry_doc = await mongo_db.journal_entries.find_one(
        {"_id": oid, "user_id": str(client_id)}
    )
    
    if not entry_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journal entry not found"
        )
    
    return JournalEntryResponse(
        id=str(entry_doc["_id"]),
        user_id=entry_doc["user_id"],
        text=entry_doc["text"],
        created_at=entry_doc["created_at"],
        updated_at=entry_doc["updated_at"],
        enc_blob=entry_doc.get("enc_blob"),
        analysis=entry_doc.get("analysis")
    )


# ==================== Analytics Access Endpoints ====================

@router.get(
    "/clients/{client_id}/analytics/mood-trend",
    summary="Get client's mood trend"
)
async def get_client_mood_trend(
    client_id: int,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)],
    days: int = 30
):
    """
    Get client's mood trend over time.
    
    Requires:
    - Active relationship with client
    - 'view_analytics' permission
    
    Query Parameters:
    - **days**: Number of days to analyze (7-365, default: 30)
    
    Returns sentiment scores over time with statistics.
    """
    from datetime import timedelta
    
    therapist_id = current_user.id
    
    # Verify access and permission
    await verify_client_access(therapist_id, client_id, "view_analytics", db)
    
    # Validate days
    if days < 7:
        days = 7
    elif days > 365:
        days = 365
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Aggregate mood data
    pipeline = [
        {
            "$match": {
                "user_id": str(client_id),
                "created_at": {"$gte": start_date, "$lte": end_date},
                "analysis": {"$exists": True, "$ne": None},
                "analysis.sentiment": {"$exists": True}
            }
        },
        {
            "$project": {
                "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "sentiment": "$analysis.sentiment",
                "created_at": 1
            }
        },
        {
            "$sort": {"created_at": 1}
        }
    ]
    
    results = await mongo_db.journal_entries.aggregate(pipeline).to_list(length=None)
    
    if not results:
        return {
            "period": {"start": start_date.isoformat(), "end": end_date.isoformat(), "days": days},
            "data_points": [],
            "statistics": {"count": 0, "average": 0.0, "trend": "insufficient_data"}
        }
    
    # Process results
    data_points = [
        {
            "date": r.get("date", ""),
            "sentiment": r.get("sentiment", 0.0),
            "mood": "positive" if r.get("sentiment", 0.0) > 0.3 else ("negative" if r.get("sentiment", 0.0) < -0.3 else "neutral")
        }
        for r in results if r.get("sentiment") is not None
    ]
    
    # Calculate statistics
    sentiments = [r["sentiment"] for r in results]
    avg_sentiment = sum(sentiments) / len(sentiments)
    
    # Determine trend
    if len(sentiments) >= 4:
        mid = len(sentiments) // 2
        first_half_avg = sum(sentiments[:mid]) / mid
        second_half_avg = sum(sentiments[mid:]) / (len(sentiments) - mid)
        trend_direction = "improving" if second_half_avg > first_half_avg + 0.1 else (
            "declining" if second_half_avg < first_half_avg - 0.1 else "stable"
        )
    else:
        trend_direction = "insufficient_data"
    
    return {
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
            "days": days
        },
        "data_points": data_points,
        "statistics": {
            "count": len(results),
            "average": round(avg_sentiment, 2),
            "trend": trend_direction
        }
    }


@router.get(
    "/clients/{client_id}/analytics/themes",
    summary="Get client's theme distribution"
)
async def get_client_themes(
    client_id: int,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)],
    days: int = 30
):
    """
    Get distribution of themes in client's journal entries.
    
    Requires:
    - Active relationship with client
    - 'view_analytics' permission
    
    Query Parameters:
    - **days**: Number of days to analyze (7-365, default: 30)
    
    Returns theme frequency and percentages.
    """
    from datetime import timedelta
    from collections import Counter
    
    therapist_id = current_user.id
    
    # Verify access and permission
    await verify_client_access(therapist_id, client_id, "view_analytics", db)
    
    # Validate days
    if days < 7:
        days = 7
    elif days > 365:
        days = 365
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get entries with themes
    cursor = mongo_db.journal_entries.find(
        {
            "user_id": str(client_id),
            "created_at": {"$gte": start_date, "$lte": end_date},
            "analysis": {"$exists": True, "$ne": None},
            "analysis.themes": {"$exists": True, "$ne": None}
        }
    )
    
    # Collect all themes
    all_themes = []
    total_entries = 0
    async for doc in cursor:
        analysis = doc.get("analysis")
        if analysis and isinstance(analysis, dict):
            themes = analysis.get("themes", [])
            if themes and isinstance(themes, list):
                all_themes.extend(themes)
                total_entries += 1
    
    if not all_themes:
        return {
            "period": {"start": start_date.isoformat(), "end": end_date.isoformat(), "days": days},
            "total_entries": 0,
            "themes": []
        }
    
    # Count themes
    theme_counts = Counter(all_themes)
    total_theme_occurrences = sum(theme_counts.values())
    
    # Format results
    themes = [
        {
            "theme": theme,
            "count": count,
            "percentage": round((count / total_theme_occurrences) * 100, 1)
        }
        for theme, count in theme_counts.most_common()
    ]
    
    return {
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
            "days": days
        },
        "total_entries": total_entries,
        "themes": themes
    }


# ============================================================================
# SESSION NOTES ENDPOINTS (Phase 2)
# ============================================================================

@router.post(
    "/clients/{client_id}/notes",
    response_model=SessionNoteResponse,
    summary="Create session note for client",
    description="Create a new session note for a client. Requires 'add_notes' permission."
)
async def create_session_note(
    client_id: int,
    note_data: SessionNoteCreate,
    current_user: Annotated[User, Depends(verify_therapist_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)]
):
    """
    Create a session note for a client.
    
    Requires:
    - Active relationship with client
    - 'add_notes' permission enabled
    
    The note is stored in MongoDB with:
    - Therapist ID
    - Client ID
    - Session date
    - Note content
    - Mood observation (optional)
    - Tags (optional)
    - Timestamps
    """
    # Verify access and permission
    await verify_client_access(
        current_user.id,
        client_id,
        "add_notes",
        db
    )
    
    # Prepare note document
    note_doc = {
        "therapist_id": current_user.id,
        "client_id": client_id,
        "session_date": note_data.session_date,
        "content": note_data.content,
        "mood_observation": note_data.mood_observation,
        "tags": note_data.tags or [],
        "created_at": datetime.utcnow(),
        "updated_at": None
    }
    
    # Insert into MongoDB
    result = await mongo_db.session_notes.insert_one(note_doc)
    note_doc["_id"] = result.inserted_id
    
    # Return response
    return SessionNoteResponse(
        id=str(result.inserted_id),
        therapist_id=note_doc["therapist_id"],
        client_id=note_doc["client_id"],
        session_date=note_doc["session_date"],
        content=note_doc["content"],
        mood_observation=note_doc["mood_observation"],
        tags=note_doc["tags"],
        created_at=note_doc["created_at"],
        updated_at=note_doc["updated_at"]
    )


@router.get(
    "/clients/{client_id}/notes",
    response_model=SessionNoteList,
    summary="Get session notes for client",
    description="Retrieve session notes for a client. Requires 'add_notes' permission."
)
async def get_client_session_notes(
    client_id: int,
    current_user: Annotated[User, Depends(verify_therapist_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    page: int = 1,
    limit: int = 20
):
    """
    Get all session notes for a specific client.
    
    Requires:
    - Active relationship with client
    - 'add_notes' permission enabled
    
    Returns paginated list of notes sorted by session_date (newest first).
    """
    # Verify access and permission
    await verify_client_access(
        current_user.id,
        client_id,
        "add_notes",
        db
    )
    
    # Validate pagination parameters
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20
    
    skip = (page - 1) * limit
    
    # Query MongoDB
    query = {
        "therapist_id": current_user.id,
        "client_id": client_id
    }
    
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
