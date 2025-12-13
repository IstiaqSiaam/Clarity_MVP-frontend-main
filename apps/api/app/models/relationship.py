"""
Client-Therapist relationship models and schemas
"""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import String, DateTime, Integer, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from pydantic import BaseModel, Field, ConfigDict, field_validator
import enum

from app.models.user import Base


# Enums
class RelationshipStatus(str, enum.Enum):
    """Status of client-therapist relationship"""
    PENDING = "pending"      # Invitation sent, not yet accepted
    ACTIVE = "active"        # Client granted access
    REVOKED = "revoked"      # Client revoked access


# SQLAlchemy ORM Model
class ClientTherapistRelationship(Base):
    """
    Represents a relationship between a client (individual) and therapist/coach.
    Controls what data the therapist can access.
    """
    __tablename__ = "client_therapist_relationships"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    therapist_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=RelationshipStatus.PENDING.value,
        index=True
    )
    permissions: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=lambda: {
            "read_journals": True,
            "view_analytics": True,
            "add_notes": True
        }
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    def __repr__(self):
        return f"<ClientTherapistRelationship(client_id={self.client_id}, therapist_id={self.therapist_id}, status={self.status})>"


# Pydantic Schemas

class PermissionsSchema(BaseModel):
    """Permissions for therapist access to client data"""
    read_journals: bool = Field(default=True, description="Can read journal entries")
    view_analytics: bool = Field(default=True, description="Can view mood trends and analytics")
    add_notes: bool = Field(default=True, description="Can add session notes")
    view_goals: bool = Field(default=True, description="Can view client goals")
    suggest_goals: bool = Field(default=True, description="Can suggest goals to client")



class InviteTherapistRequest(BaseModel):
    """Request schema for inviting a therapist"""
    therapist_email: str = Field(..., description="Email of therapist to invite")
    permissions: Optional[PermissionsSchema] = Field(
        default_factory=lambda: PermissionsSchema(),
        description="Permissions to grant"
    )
    
    @field_validator('therapist_email')
    @classmethod
    def validate_email(cls, v: str) -> str:
        """Validate email format"""
        if '@' not in v or '.' not in v:
            raise ValueError('Invalid email format')
        return v.lower().strip()


class AcceptInvitationRequest(BaseModel):
    """Request schema for therapist accepting invitation"""
    relationship_id: int = Field(..., description="ID of the relationship invitation")


class UpdatePermissionsRequest(BaseModel):
    """Request schema for updating therapist permissions"""
    permissions: PermissionsSchema = Field(..., description="New permissions")


class RelationshipResponse(BaseModel):
    """Response schema for relationship data"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(..., description="Relationship ID")
    client_id: int = Field(..., description="Client user ID")
    therapist_id: int = Field(..., description="Therapist user ID")
    status: str = Field(..., description="Relationship status")
    permissions: Dict[str, bool] = Field(..., description="Access permissions")
    created_at: datetime = Field(..., description="Relationship created timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


class ClientInfo(BaseModel):
    """Client information for therapist dashboard"""
    id: int = Field(..., description="Client user ID")
    name: str = Field(..., description="Client name")
    email: str = Field(..., description="Client email")
    status: str = Field(..., description="Relationship status")
    since: datetime = Field(..., description="Relationship created date")
    permissions: Dict[str, bool] = Field(..., description="Access permissions")
    last_journal_entry: Optional[datetime] = Field(None, description="Date of last journal entry")
    recent_mood: Optional[str] = Field(None, description="Most recent mood (positive/neutral/negative)")
    entry_count: int = Field(default=0, description="Total number of journal entries")


class TherapistInfo(BaseModel):
    """Therapist information for client dashboard"""
    id: int = Field(..., description="Therapist user ID")
    name: str = Field(..., description="Therapist name")
    email: str = Field(..., description="Therapist email")
    user_type: str = Field(..., description="User type (therapist/coach)")
    status: str = Field(..., description="Relationship status")
    since: datetime = Field(..., description="Relationship created date")
    permissions: Dict[str, bool] = Field(..., description="Granted permissions")


class ClientListResponse(BaseModel):
    """Response schema for therapist's client list"""
    clients: list[ClientInfo] = Field(..., description="List of clients")
    total: int = Field(..., description="Total number of clients")
    active: int = Field(..., description="Number of active relationships")
    pending: int = Field(..., description="Number of pending invitations")


class TherapistListResponse(BaseModel):
    """Response schema for client's therapist list"""
    therapists: list[TherapistInfo] = Field(..., description="List of therapists")
    total: int = Field(..., description="Total number of therapists")
    active: int = Field(..., description="Number of active relationships")
    pending: int = Field(..., description="Number of pending invitations")


class InvitationResponse(BaseModel):
    """Response schema for sending invitation"""
    message: str = Field(..., description="Success message")
    relationship: RelationshipResponse = Field(..., description="Created relationship")


# ============================================================================
# SESSION NOTES SCHEMAS (Phase 2)
# ============================================================================

class SessionNoteCreate(BaseModel):
    """Request schema for creating session note"""
    session_date: datetime = Field(..., description="Date of the session")
    content: str = Field(..., min_length=1, max_length=5000, description="Session note content")
    mood_observation: Optional[str] = Field(None, max_length=500, description="Therapist's mood observation")
    tags: Optional[list[str]] = Field(default=[], description="Tags for categorizing the note")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "session_date": "2024-01-15T14:30:00",
            "content": "Client discussed recent challenges at work. Made progress on coping strategies.",
            "mood_observation": "Client appeared more optimistic than last session",
            "tags": ["work-stress", "coping-strategies", "progress"]
        }
    })


class SessionNoteResponse(BaseModel):
    """Response schema for session note"""
    id: str = Field(..., description="Note ID (MongoDB ObjectId)")
    therapist_id: int = Field(..., description="Therapist's user ID")
    client_id: int = Field(..., description="Client's user ID")
    session_date: datetime = Field(..., description="Date of the session")
    content: str = Field(..., description="Session note content")
    mood_observation: Optional[str] = Field(None, description="Therapist's mood observation")
    tags: list[str] = Field(default=[], description="Tags")
    created_at: datetime = Field(..., description="Note creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "therapist_id": 1,
                "client_id": 2,
                "session_date": "2024-01-15T14:30:00",
                "content": "Client discussed recent challenges at work.",
                "mood_observation": "Client appeared more optimistic",
                "tags": ["work-stress", "progress"],
                "created_at": "2024-01-15T15:00:00",
                "updated_at": None
            }
        }
    )


class SessionNoteList(BaseModel):
    """Response schema for paginated session notes list"""
    notes: list[SessionNoteResponse] = Field(..., description="List of session notes")
    total: int = Field(..., description="Total number of notes")
    page: int = Field(..., description="Current page number")
    pages: int = Field(..., description="Total number of pages")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "notes": [],
            "total": 15,
            "page": 1,
            "pages": 2
        }
    })
