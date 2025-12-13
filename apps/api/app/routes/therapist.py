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
from app.models.goals import (
    GoalCreate,
    GoalResponse,
    GoalList,
    GoalWithProgress,
    ProgressResponse,
    TherapistGoalNote,
)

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


# ============================================================================
# GOAL TRACKING ENDPOINTS
# ============================================================================

@router.get(
    "/clients/{client_id}/goals",
    response_model=GoalList,
    summary="View client goals",
    description="View all goals for a client. Requires 'view_goals' permission."
)
async def get_client_goals(
    client_id: int,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)],
    status: Optional[str] = None,
    page: int = 1,
    limit: int = 20
):
    """
    View all goals for a specific client.
    
    Requires:
    - Active relationship with client
    - 'view_goals' permission enabled
    
    Query Parameters:
    - **status**: Filter by status (active, completed, paused, abandoned)
    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 20, max: 100)
    
    Returns paginated list of client's goals.
    """
    # Verify access and permission
    await verify_client_access(
        current_user.id,
        client_id,
        "view_goals",
        db
    )
    
    # Validate pagination
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20
    
    skip = (page - 1) * limit
    
    # Build query
    query = {"user_id": client_id}
    if status:
        query["status"] = status
    
    # Get total count
    total = await mongo_db.goals.count_documents(query)
    
    # Get goals
    cursor = mongo_db.goals.find(query).sort("created_at", -1).skip(skip).limit(limit)
    goals = []
    
    async for doc in cursor:
        goals.append(GoalResponse(
            id=str(doc["_id"]),
            user_id=doc["user_id"],
            title=doc["title"],
            description=doc["description"],
            category=doc["category"],
            target_date=doc.get("target_date"),
            status=doc["status"],
            progress=doc["progress"],
            milestones=doc.get("milestones", []),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            created_by=doc["created_by"],
            completed_at=doc.get("completed_at")
        ))
    
    # Calculate pages
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    
    return GoalList(
        goals=goals,
        total=total,
        page=page,
        page_size=limit,
        total_pages=total_pages
    )


@router.get(
    "/clients/{client_id}/goals/{goal_id}",
    response_model=GoalWithProgress,
    summary="View client goal with progress",
    description="View a specific client goal with complete progress history. Requires 'view_goals' permission."
)
async def get_client_goal_detail(
    client_id: int,
    goal_id: str,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)]
):
    """
    View detailed information about a specific client goal.
    
    Requires:
    - Active relationship with client
    - 'view_goals' permission enabled
    
    Returns:
    - Complete goal details
    - Full progress history
    - Any therapist notes on the goal
    """
    from bson.errors import InvalidId
    
    # Verify access and permission
    await verify_client_access(
        current_user.id,
        client_id,
        "view_goals",
        db
    )
    
    # Validate ObjectId
    try:
        oid = ObjectId(goal_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid goal ID format"
        )
    
    # Get goal
    goal_doc = await mongo_db.goals.find_one({"_id": oid, "user_id": client_id})
    
    if not goal_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found"
        )
    
    # Get progress history
    progress_cursor = mongo_db.goal_progress.find(
        {"goal_id": goal_id}
    ).sort("created_at", 1)
    
    progress_history = []
    async for prog in progress_cursor:
        progress_history.append(ProgressResponse(
            id=str(prog["_id"]),
            goal_id=prog["goal_id"],
            user_id=prog["user_id"],
            progress=prog["progress"],
            note=prog["note"],
            journal_entry_id=prog.get("journal_entry_id"),
            created_at=prog["created_at"],
            created_by=prog["created_by"]
        ))
    
    # Format goal response
    goal = GoalResponse(
        id=str(goal_doc["_id"]),
        user_id=goal_doc["user_id"],
        title=goal_doc["title"],
        description=goal_doc["description"],
        category=goal_doc["category"],
        target_date=goal_doc.get("target_date"),
        status=goal_doc["status"],
        progress=goal_doc["progress"],
        milestones=goal_doc.get("milestones", []),
        created_at=goal_doc["created_at"],
        updated_at=goal_doc["updated_at"],
        created_by=goal_doc["created_by"],
        completed_at=goal_doc.get("completed_at")
    )
    
    return GoalWithProgress(
        goal=goal,
        progress_history=progress_history
    )


@router.post(
    "/clients/{client_id}/goals",
    response_model=GoalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Suggest a goal to client",
    description="Therapist suggests a new goal for the client. Requires 'suggest_goals' permission."
)
async def suggest_goal_to_client(
    client_id: int,
    goal_data: GoalCreate,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)]
):
    """
    Suggest a new goal for your client.
    
    Requires:
    - Active relationship with client
    - 'suggest_goals' permission enabled
    
    The goal will be created for the client with a note indicating it was
    suggested by their therapist. Clients can modify or delete suggested goals.
    """
    # Verify access and permission
    await verify_client_access(
        current_user.id,
        client_id,
        "suggest_goals",
        db
    )
    
    # Create goal for client
    goal_doc = {
        "user_id": client_id,
        "title": goal_data.title,
        "description": goal_data.description,
        "category": goal_data.category.value,
        "target_date": goal_data.target_date,
        "status": "active",
        "progress": 0,
        "milestones": [m.model_dump() for m in goal_data.milestones] if goal_data.milestones else [],
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "created_by": f"therapist:{current_user.id}",
        "completed_at": None
    }
    
    # Insert into MongoDB
    result = await mongo_db.goals.insert_one(goal_doc)
    
    # Return response
    return GoalResponse(
        id=str(result.inserted_id),
        user_id=goal_doc["user_id"],
        title=goal_doc["title"],
        description=goal_doc["description"],
        category=goal_doc["category"],
        target_date=goal_doc["target_date"],
        status=goal_doc["status"],
        progress=goal_doc["progress"],
        milestones=goal_data.milestones or [],
        created_at=goal_doc["created_at"],
        updated_at=goal_doc["updated_at"],
        created_by=goal_doc["created_by"],
        completed_at=goal_doc["completed_at"]
    )


@router.post(
    "/clients/{client_id}/goals/{goal_id}/notes",
    response_model=ProgressResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add therapist note on goal progress",
    description="Add your professional note on client's goal progress. Requires 'view_goals' permission."
)
async def add_therapist_goal_note(
    client_id: int,
    goal_id: str,
    note_data: TherapistGoalNote,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: Annotated[User, Depends(verify_therapist_user)]
):
    """
    Add a professional note on the client's goal progress.
    
    Requires:
    - Active relationship with client
    - 'view_goals' permission enabled
    
    This creates a progress entry marked as coming from the therapist,
    allowing you to document your observations about the client's progress.
    """
    from bson.errors import InvalidId
    
    # Verify access and permission
    await verify_client_access(
        current_user.id,
        client_id,
        "view_goals",
        db
    )
    
    # Validate goal ObjectId
    try:
        oid = ObjectId(goal_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid goal ID format"
        )
    
    # Check goal exists
    goal_doc = await mongo_db.goals.find_one({"_id": oid, "user_id": client_id})
    
    if not goal_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found"
        )
    
    # Create progress note (therapist doesn't change the progress %, just adds observation)
    progress_doc = {
        "goal_id": goal_id,
        "user_id": client_id,
        "progress": goal_doc["progress"],  # Keep current progress
        "note": note_data.note,
        "journal_entry_id": None,
        "created_at": datetime.utcnow(),
        "created_by": f"therapist:{current_user.id}"
    }
    
    result = await mongo_db.goal_progress.insert_one(progress_doc)
    
    # Return response
    return ProgressResponse(
        id=str(result.inserted_id),
        goal_id=goal_id,
        user_id=client_id,
        progress=progress_doc["progress"],
        note=progress_doc["note"],
        journal_entry_id=None,
        created_at=progress_doc["created_at"],
        created_by=progress_doc["created_by"]
    )


# ============================================================================
# THERAPIST GOAL ANALYTICS ENDPOINTS
# ============================================================================

@router.get(
    "/clients/{client_id}/goals/analytics",
    summary="Get client goal analytics"
)
async def get_client_goal_analytics(
    client_id: int,
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[RequiresAuth, Depends(verify_therapist_user)]
):
    """
    Get comprehensive goal analytics for a specific client.
    
    Requires: view_goals permission
    
    Returns:
    - Goal completion statistics
    - Progress trends
    - Category performance
    - Stalled goals alert
    - Therapist-suggested goals status
    """
    from collections import Counter
    
    # Verify access
    await verify_client_access(
        current_user.id,
        client_id,
        "view_goals",
        db
    )
    
    # Get all client goals
    all_goals = await mongo_db.goals.find({"user_id": client_id}).to_list(length=None)
    
    if not all_goals:
        return {
            "client_id": client_id,
            "total_goals": 0,
            "message": "Client has not set any goals yet"
        }
    
    # Basic statistics
    status_counts = Counter(g["status"] for g in all_goals)
    category_counts = Counter(g["category"] for g in all_goals)
    
    completed_goals = [g for g in all_goals if g["status"] == "completed"]
    completion_rate = (len(completed_goals) / len(all_goals)) * 100 if all_goals else 0
    
    # Active goals analysis
    active_goals = [g for g in all_goals if g["status"] == "active"]
    avg_progress = sum(g["progress"] for g in active_goals) / len(active_goals) if active_goals else 0
    
    # Check for stalled goals
    stalled_goals = []
    for goal in active_goals:
        progress_history = await mongo_db.goal_progress.find({
            "goal_id": str(goal["_id"])
        }).sort("created_at", -1).limit(1).to_list(length=1)
        
        if progress_history:
            days_since_update = (datetime.utcnow() - progress_history[0]["created_at"]).days
            if days_since_update >= 14:
                stalled_goals.append({
                    "id": str(goal["_id"]),
                    "title": goal["title"],
                    "days_since_update": days_since_update,
                    "current_progress": goal["progress"]
                })
        elif (datetime.utcnow() - goal["created_at"]).days >= 14:
            stalled_goals.append({
                "id": str(goal["_id"]),
                "title": goal["title"],
                "days_since_update": (datetime.utcnow() - goal["created_at"]).days,
                "current_progress": goal["progress"]
            })
    
    # Therapist-suggested goals
    therapist_suggested = [g for g in all_goals if g.get("created_by", "").startswith("therapist:")]
    suggested_completed = [g for g in therapist_suggested if g["status"] == "completed"]
    
    # Recent completions
    recent_completions = sorted(
        [g for g in completed_goals if g.get("completed_at")],
        key=lambda x: x["completed_at"],
        reverse=True
    )[:5]
    
    return {
        "client_id": client_id,
        "overview": {
            "total_goals": len(all_goals),
            "by_status": dict(status_counts),
            "by_category": dict(category_counts),
            "completion_rate": round(completion_rate, 2),
            "average_progress": round(avg_progress, 2)
        },
        "active_goals": {
            "count": len(active_goals),
            "average_progress": round(avg_progress, 2),
            "stalled_count": len(stalled_goals)
        },
        "stalled_goals": stalled_goals,
        "therapist_suggested_goals": {
            "total_suggested": len(therapist_suggested),
            "completed": len(suggested_completed),
            "active": len([g for g in therapist_suggested if g["status"] == "active"]),
            "acceptance_rate": round((len(therapist_suggested) / len(all_goals) * 100) if all_goals else 0, 2)
        },
        "recent_completions": [
            {
                "id": str(g["_id"]),
                "title": g["title"],
                "category": g["category"],
                "completed_at": g["completed_at"].isoformat(),
                "days_to_complete": (g["completed_at"] - g["created_at"]).days
            }
            for g in recent_completions
        ]
    }


@router.get(
    "/dashboard/goals-summary",
    summary="Get goals summary across all clients"
)
async def get_therapist_dashboard_goals_summary(
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[RequiresAuth, Depends(verify_therapist_user)]
):
    """
    Get aggregated goal statistics across all clients for therapist dashboard.
    
    Returns:
    - Total goals across all clients
    - Completion rates
    - Clients with stalled goals
    - Recent goal completions
    - Most successful goal categories
    """
    from collections import Counter, defaultdict
    
    # Get all clients
    result = await db.execute(
        select(ClientTherapistRelationship).where(
            and_(
                ClientTherapistRelationship.therapist_id == current_user.id,
                ClientTherapistRelationship.status == RelationshipStatus.ACTIVE
            )
        )
    )
    relationships = result.scalars().all()
    
    if not relationships:
        return {
            "message": "No active clients",
            "total_clients": 0
        }
    
    client_ids = [r.client_id for r in relationships]
    
    # Get all goals for all clients
    all_goals = await mongo_db.goals.find({
        "user_id": {"$in": client_ids}
    }).to_list(length=None)
    
    if not all_goals:
        return {
            "total_clients": len(client_ids),
            "total_goals": 0,
            "message": "No goals set by clients yet"
        }
    
    # Aggregate statistics
    total_goals = len(all_goals)
    completed_goals = [g for g in all_goals if g["status"] == "completed"]
    active_goals = [g for g in all_goals if g["status"] == "active"]
    
    overall_completion_rate = (len(completed_goals) / total_goals * 100) if total_goals else 0
    
    # Goals by category
    category_stats = Counter(g["category"] for g in all_goals)
    category_completion = defaultdict(lambda: {"total": 0, "completed": 0})
    
    for goal in all_goals:
        cat = goal["category"]
        category_completion[cat]["total"] += 1
        if goal["status"] == "completed":
            category_completion[cat]["completed"] += 1
    
    # Calculate completion rate per category
    category_performance = [
        {
            "category": cat,
            "total": stats["total"],
            "completed": stats["completed"],
            "completion_rate": round((stats["completed"] / stats["total"] * 100) if stats["total"] else 0, 2)
        }
        for cat, stats in category_completion.items()
    ]
    category_performance.sort(key=lambda x: x["completion_rate"], reverse=True)
    
    # Clients with stalled goals
    clients_with_stalled = set()
    for goal in active_goals:
        progress_history = await mongo_db.goal_progress.find({
            "goal_id": str(goal["_id"])
        }).sort("created_at", -1).limit(1).to_list(length=1)
        
        days_stalled = 0
        if progress_history:
            days_stalled = (datetime.utcnow() - progress_history[0]["created_at"]).days
        else:
            days_stalled = (datetime.utcnow() - goal["created_at"]).days
        
        if days_stalled >= 14:
            clients_with_stalled.add(goal["user_id"])
    
    # Recent completions across all clients
    recent_completions = sorted(
        [g for g in completed_goals if g.get("completed_at")],
        key=lambda x: x["completed_at"],
        reverse=True
    )[:10]
    
    # Get client names for recent completions
    client_user_ids = list(set(g["user_id"] for g in recent_completions))
    result = await db.execute(
        select(User).where(User.id.in_(client_user_ids))
    )
    users = {u.id: u for u in result.scalars().all()}
    
    recent_completions_with_names = [
        {
            "goal_id": str(g["_id"]),
            "title": g["title"],
            "category": g["category"],
            "client_id": g["user_id"],
            "client_name": users[g["user_id"]].name if g["user_id"] in users else "Unknown",
            "completed_at": g["completed_at"].isoformat(),
            "days_to_complete": (g["completed_at"] - g["created_at"]).days
        }
        for g in recent_completions
    ]
    
    # Therapist-suggested goals statistics
    therapist_suggested = [g for g in all_goals if g.get("created_by", "").startswith(f"therapist:{current_user.id}")]
    suggested_completed = [g for g in therapist_suggested if g["status"] == "completed"]
    
    return {
        "total_clients": len(client_ids),
        "total_goals": total_goals,
        "overview": {
            "active": len(active_goals),
            "completed": len(completed_goals),
            "paused": len([g for g in all_goals if g["status"] == "paused"]),
            "abandoned": len([g for g in all_goals if g["status"] == "abandoned"]),
            "overall_completion_rate": round(overall_completion_rate, 2)
        },
        "category_performance": category_performance,
        "alerts": {
            "clients_with_stalled_goals": len(clients_with_stalled),
            "total_stalled_goals": len([g for g in active_goals if (datetime.utcnow() - g.get("updated_at", g["created_at"])).days >= 14])
        },
        "therapist_contributions": {
            "goals_suggested": len(therapist_suggested),
            "suggestions_completed": len(suggested_completed),
            "suggestion_completion_rate": round((len(suggested_completed) / len(therapist_suggested) * 100) if therapist_suggested else 0, 2)
        },
        "recent_completions": recent_completions_with_names
    }
