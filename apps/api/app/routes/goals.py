"""
Goal tracking API endpoints for clients
"""
from datetime import datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from bson.errors import InvalidId

from app.core.database import get_database
from app.core.auth import RequiresAuth
from app.models.goals import (
    GoalCreate,
    GoalUpdate,
    GoalResponse,
    GoalList,
    GoalWithProgress,
    ProgressUpdate,
    ProgressResponse,
    GoalStatus,
    GoalCategory,
)

router = APIRouter(prefix="/goals", tags=["Goals"])


@router.post(
    "",
    response_model=GoalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new goal"
)
async def create_goal(
    goal_data: GoalCreate,
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> GoalResponse:
    """
    Create a new personal goal.
    
    Goals help track progress towards mental health, behavioral, social, or professional objectives.
    
    - **title**: Clear, concise goal title
    - **description**: Detailed description of what you want to achieve
    - **category**: Type of goal (mental_health, behavioral, social, professional, custom)
    - **target_date**: When you want to achieve this goal (optional)
    - **milestones**: Smaller steps towards the main goal (optional)
    
    Returns the created goal with a unique ID.
    """
    # Prepare goal document
    goal_doc = {
        "user_id": current_user.id,
        "title": goal_data.title,
        "description": goal_data.description,
        "category": goal_data.category.value,
        "target_date": goal_data.target_date,
        "status": GoalStatus.ACTIVE.value,
        "progress": 0,
        "milestones": [m.model_dump() for m in goal_data.milestones] if goal_data.milestones else [],
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "created_by": "self",
        "completed_at": None
    }
    
    # Insert into MongoDB
    result = await mongo_db.goals.insert_one(goal_doc)
    goal_doc["_id"] = result.inserted_id
    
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


@router.get(
    "",
    response_model=GoalList,
    summary="List all goals"
)
async def list_goals(
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth,
    status: Optional[GoalStatus] = Query(None, description="Filter by status"),
    category: Optional[GoalCategory] = Query(None, description="Filter by category"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page")
) -> GoalList:
    """
    List all goals for the authenticated user.
    
    Query Parameters:
    - **status**: Filter by status (active, completed, paused, abandoned)
    - **category**: Filter by category (mental_health, behavioral, social, professional, custom)
    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 20, max: 100)
    
    Returns paginated list of goals sorted by creation date (newest first).
    """
    # Build query
    query = {"user_id": current_user.id}
    if status:
        query["status"] = status.value
    if category:
        query["category"] = category.value
    
    # Get total count
    total = await mongo_db.goals.count_documents(query)
    
    # Calculate pagination
    skip = (page - 1) * limit
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    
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
    
    return GoalList(
        goals=goals,
        total=total,
        page=page,
        page_size=limit,
        total_pages=total_pages
    )


@router.get(
    "/{goal_id}",
    response_model=GoalWithProgress,
    summary="Get goal with progress history"
)
async def get_goal(
    goal_id: str,
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> GoalWithProgress:
    """
    Get a specific goal with its complete progress history.
    
    Returns:
    - Goal details
    - All progress updates in chronological order
    - Linked journal entries (if any)
    """
    # Validate ObjectId
    try:
        oid = ObjectId(goal_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid goal ID format"
        )
    
    # Get goal
    goal_doc = await mongo_db.goals.find_one({"_id": oid, "user_id": current_user.id})
    
    if not goal_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found"
        )
    
    # Get progress history
    progress_cursor = mongo_db.goal_progress.find(
        {"goal_id": str(oid)}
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


@router.patch(
    "/{goal_id}",
    response_model=GoalResponse,
    summary="Update goal"
)
async def update_goal(
    goal_id: str,
    updates: GoalUpdate,
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> GoalResponse:
    """
    Update goal details.
    
    You can update:
    - Title, description, category
    - Target date
    - Status (active, paused, abandoned)
    - Progress percentage
    - Milestones
    
    Note: Use the dedicated endpoints for progress updates and completion.
    """
    # Validate ObjectId
    try:
        oid = ObjectId(goal_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid goal ID format"
        )
    
    # Check goal exists
    goal_doc = await mongo_db.goals.find_one({"_id": oid, "user_id": current_user.id})
    
    if not goal_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found"
        )
    
    # Prepare update
    update_data = {"updated_at": datetime.utcnow()}
    
    if updates.title is not None:
        update_data["title"] = updates.title
    if updates.description is not None:
        update_data["description"] = updates.description
    if updates.category is not None:
        update_data["category"] = updates.category.value
    if updates.target_date is not None:
        update_data["target_date"] = updates.target_date
    if updates.status is not None:
        update_data["status"] = updates.status.value
        # If marking as completed, set completed_at
        if updates.status == GoalStatus.COMPLETED and not goal_doc.get("completed_at"):
            update_data["completed_at"] = datetime.utcnow()
            update_data["progress"] = 100
    if updates.progress is not None:
        update_data["progress"] = updates.progress
    if updates.milestones is not None:
        update_data["milestones"] = [m.model_dump() for m in updates.milestones]
    
    # Update goal
    await mongo_db.goals.update_one(
        {"_id": oid},
        {"$set": update_data}
    )
    
    # Get updated goal
    updated_goal = await mongo_db.goals.find_one({"_id": oid})
    
    return GoalResponse(
        id=str(updated_goal["_id"]),
        user_id=updated_goal["user_id"],
        title=updated_goal["title"],
        description=updated_goal["description"],
        category=updated_goal["category"],
        target_date=updated_goal.get("target_date"),
        status=updated_goal["status"],
        progress=updated_goal["progress"],
        milestones=updated_goal.get("milestones", []),
        created_at=updated_goal["created_at"],
        updated_at=updated_goal["updated_at"],
        created_by=updated_goal["created_by"],
        completed_at=updated_goal.get("completed_at")
    )


@router.post(
    "/{goal_id}/progress",
    response_model=ProgressResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add progress update"
)
async def add_progress_update(
    goal_id: str,
    progress_data: ProgressUpdate,
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> ProgressResponse:
    """
    Add a progress update/check-in for a goal.
    
    Progress updates help track your journey towards the goal.
    You can optionally link a journal entry to show how you're feeling about the progress.
    
    - **progress**: Current progress percentage (0-100)
    - **note**: Description of progress, challenges, insights
    - **journal_entry_id**: Optional link to related journal entry
    
    The goal's progress will be automatically updated to match this update.
    """
    # Validate goal ObjectId
    try:
        oid = ObjectId(goal_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid goal ID format"
        )
    
    # Check goal exists
    goal_doc = await mongo_db.goals.find_one({"_id": oid, "user_id": current_user.id})
    
    if not goal_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found"
        )
    
    # Validate journal entry if provided
    if progress_data.journal_entry_id:
        try:
            entry_oid = ObjectId(progress_data.journal_entry_id)
            entry = await mongo_db.journal_entries.find_one({
                "_id": entry_oid,
                "user_id": str(current_user.id)
            })
            if not entry:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Journal entry not found"
                )
        except InvalidId:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid journal entry ID format"
            )
    
    # Create progress update
    progress_doc = {
        "goal_id": goal_id,
        "user_id": current_user.id,
        "progress": progress_data.progress,
        "note": progress_data.note,
        "journal_entry_id": progress_data.journal_entry_id,
        "created_at": datetime.utcnow(),
        "created_by": "client"
    }
    
    result = await mongo_db.goal_progress.insert_one(progress_doc)
    
    # Update goal progress
    update_data = {
        "progress": progress_data.progress,
        "updated_at": datetime.utcnow()
    }
    
    # If progress is 100%, mark as completed
    if progress_data.progress == 100 and goal_doc["status"] != GoalStatus.COMPLETED.value:
        update_data["status"] = GoalStatus.COMPLETED.value
        update_data["completed_at"] = datetime.utcnow()
    
    await mongo_db.goals.update_one(
        {"_id": oid},
        {"$set": update_data}
    )
    
    # Return response
    return ProgressResponse(
        id=str(result.inserted_id),
        goal_id=goal_id,
        user_id=current_user.id,
        progress=progress_data.progress,
        note=progress_data.note,
        journal_entry_id=progress_data.journal_entry_id,
        created_at=progress_doc["created_at"],
        created_by=progress_doc["created_by"]
    )


@router.post(
    "/{goal_id}/complete",
    response_model=GoalResponse,
    summary="Mark goal as completed"
)
async def complete_goal(
    goal_id: str,
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> GoalResponse:
    """
    Mark a goal as completed.
    
    This is a convenience endpoint that:
    - Sets status to 'completed'
    - Sets progress to 100%
    - Records completion timestamp
    
    Completed goals remain visible in your goal history for reflection and motivation.
    """
    # Validate ObjectId
    try:
        oid = ObjectId(goal_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid goal ID format"
        )
    
    # Check goal exists
    goal_doc = await mongo_db.goals.find_one({"_id": oid, "user_id": current_user.id})
    
    if not goal_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found"
        )
    
    # Update goal
    await mongo_db.goals.update_one(
        {"_id": oid},
        {"$set": {
            "status": GoalStatus.COMPLETED.value,
            "progress": 100,
            "completed_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }}
    )
    
    # Get updated goal
    updated_goal = await mongo_db.goals.find_one({"_id": oid})
    
    return GoalResponse(
        id=str(updated_goal["_id"]),
        user_id=updated_goal["user_id"],
        title=updated_goal["title"],
        description=updated_goal["description"],
        category=updated_goal["category"],
        target_date=updated_goal.get("target_date"),
        status=updated_goal["status"],
        progress=updated_goal["progress"],
        milestones=updated_goal.get("milestones", []),
        created_at=updated_goal["created_at"],
        updated_at=updated_goal["updated_at"],
        created_by=updated_goal["created_by"],
        completed_at=updated_goal.get("completed_at")
    )


@router.delete(
    "/{goal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete goal"
)
async def delete_goal(
    goal_id: str,
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
):
    """
    Delete a goal.
    
    This permanently removes the goal and all its progress history.
    Consider using status='abandoned' instead if you want to keep the history.
    """
    # Validate ObjectId
    try:
        oid = ObjectId(goal_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid goal ID format"
        )
    
    # Check goal exists
    goal_doc = await mongo_db.goals.find_one({"_id": oid, "user_id": current_user.id})
    
    if not goal_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found"
        )
    
    # Delete goal and its progress history
    await mongo_db.goals.delete_one({"_id": oid})
    await mongo_db.goal_progress.delete_many({"goal_id": goal_id})
    
    return None
