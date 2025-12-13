"""
Goal tracking models and schemas
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


class GoalCategory(str, Enum):
    """Goal category types"""
    MENTAL_HEALTH = "mental_health"
    BEHAVIORAL = "behavioral"
    SOCIAL = "social"
    PROFESSIONAL = "professional"
    CUSTOM = "custom"


class GoalStatus(str, Enum):
    """Goal status types"""
    ACTIVE = "active"
    COMPLETED = "completed"
    PAUSED = "paused"
    ABANDONED = "abandoned"


class MilestoneSchema(BaseModel):
    """Schema for goal milestone"""
    title: str = Field(..., min_length=1, max_length=200, description="Milestone title")
    completed: bool = Field(default=False, description="Whether milestone is completed")
    completed_at: Optional[datetime] = Field(None, description="When milestone was completed")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "title": "Practice breathing exercises 3 times",
            "completed": True,
            "completed_at": "2025-12-04T10:30:00"
        }
    })


class GoalCreate(BaseModel):
    """Request schema for creating a goal"""
    title: str = Field(..., min_length=1, max_length=200, description="Goal title")
    description: str = Field(..., min_length=1, max_length=2000, description="Goal description")
    category: GoalCategory = Field(..., description="Goal category")
    target_date: Optional[datetime] = Field(None, description="Target completion date")
    milestones: Optional[List[MilestoneSchema]] = Field(default=[], description="Goal milestones")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "title": "Reduce anxiety through daily meditation",
            "description": "Practice 10 minutes of meditation daily for 30 days to manage work-related anxiety",
            "category": "mental_health",
            "target_date": "2025-12-31T23:59:59",
            "milestones": [
                {"title": "Complete 7 days consecutively", "completed": False},
                {"title": "Complete 14 days consecutively", "completed": False},
                {"title": "Complete 30 days consecutively", "completed": False}
            ]
        }
    })


class GoalUpdate(BaseModel):
    """Request schema for updating a goal"""
    title: Optional[str] = Field(None, min_length=1, max_length=200, description="Goal title")
    description: Optional[str] = Field(None, min_length=1, max_length=2000, description="Goal description")
    category: Optional[GoalCategory] = Field(None, description="Goal category")
    target_date: Optional[datetime] = Field(None, description="Target completion date")
    status: Optional[GoalStatus] = Field(None, description="Goal status")
    progress: Optional[int] = Field(None, ge=0, le=100, description="Progress percentage (0-100)")
    milestones: Optional[List[MilestoneSchema]] = Field(None, description="Updated milestones")


class ProgressUpdate(BaseModel):
    """Request schema for goal progress update"""
    progress: int = Field(..., ge=0, le=100, description="Progress percentage (0-100)")
    note: str = Field(..., min_length=1, max_length=1000, description="Progress note")
    journal_entry_id: Optional[str] = Field(None, description="Related journal entry ID")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "progress": 35,
            "note": "Completed meditation for 10 days straight. Feeling more centered and less anxious at work.",
            "journal_entry_id": "693136b4b3204b7226fea7b5"
        }
    })


class ProgressResponse(BaseModel):
    """Response schema for progress update"""
    id: str = Field(..., description="Progress update ID")
    goal_id: str = Field(..., description="Goal ID")
    user_id: int = Field(..., description="User ID")
    progress: int = Field(..., description="Progress percentage")
    note: str = Field(..., description="Progress note")
    journal_entry_id: Optional[str] = Field(None, description="Related journal entry ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    created_by: str = Field(..., description="Who created this update (client or therapist:id)")

    model_config = ConfigDict(from_attributes=True)


class GoalResponse(BaseModel):
    """Response schema for goal"""
    id: str = Field(..., description="Goal ID (MongoDB ObjectId)")
    user_id: int = Field(..., description="User ID who owns this goal")
    title: str = Field(..., description="Goal title")
    description: str = Field(..., description="Goal description")
    category: str = Field(..., description="Goal category")
    target_date: Optional[datetime] = Field(None, description="Target completion date")
    status: str = Field(..., description="Goal status")
    progress: int = Field(..., description="Progress percentage (0-100)")
    milestones: List[MilestoneSchema] = Field(default=[], description="Goal milestones")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    created_by: str = Field(..., description="Who created this goal (self or therapist:id)")
    completed_at: Optional[datetime] = Field(None, description="Completion timestamp")

    model_config = ConfigDict(from_attributes=True, json_schema_extra={
        "example": {
            "id": "693136b4b3204b7226fea7b5",
            "user_id": 42,
            "title": "Reduce anxiety through daily meditation",
            "description": "Practice 10 minutes of meditation daily",
            "category": "mental_health",
            "target_date": "2025-12-31T23:59:59",
            "status": "active",
            "progress": 35,
            "milestones": [
                {"title": "Complete 7 days", "completed": True, "completed_at": "2025-12-10T10:00:00"},
                {"title": "Complete 14 days", "completed": False, "completed_at": None}
            ],
            "created_at": "2025-12-01T10:00:00",
            "updated_at": "2025-12-10T15:30:00",
            "created_by": "self",
            "completed_at": None
        }
    })


class GoalList(BaseModel):
    """Response schema for paginated goals list"""
    goals: List[GoalResponse] = Field(..., description="List of goals")
    total: int = Field(..., description="Total number of goals")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "goals": [],
            "total": 5,
            "page": 1,
            "page_size": 20,
            "total_pages": 1
        }
    })


class GoalWithProgress(BaseModel):
    """Response schema for goal with progress history"""
    goal: GoalResponse = Field(..., description="Goal details")
    progress_history: List[ProgressResponse] = Field(..., description="Progress update history")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "goal": {},
            "progress_history": []
        }
    })


class TherapistGoalNote(BaseModel):
    """Request schema for therapist note on goal"""
    note: str = Field(..., min_length=1, max_length=1000, description="Therapist's note on goal progress")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "note": "Client is making excellent progress. Suggest continuing daily practice and adding evening session."
        }
    })
