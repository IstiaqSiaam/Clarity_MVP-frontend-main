# Therapist & Team Dashboard Features

## Overview

This document outlines the additional features for **Therapist**, **Coach**, and **Team** user types to provide role-specific dashboard functionality.

---

## 🎯 Feature Requirements by User Type

### 1. Therapist/Coach Dashboard

**Core Features:**
- 📋 **Client List**: View all clients who have granted access
- 📊 **Client Analytics**: View mood trends and themes for each client
- 📝 **Client Journals**: Read client journal entries (with permission)
- 🗒️ **Session Notes**: Add private notes about therapy/coaching sessions
- 🔔 **Alerts**: Get notified when client mood significantly declines
- 📈 **Progress Tracking**: Track client improvement over time

**Use Cases:**
- Therapist monitors client mental health between sessions
- Coach tracks client progress toward goals
- Professional reviews journal entries before appointment
- Identify patterns and triggers in client behavior

### 2. Team Dashboard

**Core Features:**
- 👥 **Team Members**: View all team members
- 📚 **Shared Journals**: Team-wide journal entries
- 📊 **Team Analytics**: Aggregated mood and theme data
- 💬 **Collaboration**: Comment on shared entries
- 🎯 **Team Goals**: Track team objectives and progress

**Use Cases:**
- Corporate wellness programs
- Support groups
- Research teams tracking collective mood
- Educational institutions monitoring student well-being

---

## 🗄️ Database Schema

### New Tables

#### 1. Client-Therapist Relationships

```sql
CREATE TABLE client_therapist_relationships (
    id SERIAL PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    therapist_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending, active, revoked
    permissions JSONB NOT NULL DEFAULT '{}',  -- {"read_journals": true, "view_analytics": true}
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(client_id, therapist_id)
);

CREATE INDEX idx_client_therapist_client ON client_therapist_relationships(client_id);
CREATE INDEX idx_client_therapist_therapist ON client_therapist_relationships(therapist_id);
CREATE INDEX idx_client_therapist_status ON client_therapist_relationships(status);
```

**Fields:**
- `client_id`: Individual user granting access
- `therapist_id`: Therapist/Coach receiving access
- `status`: 
  - `pending`: Invitation sent, not accepted
  - `active`: Client granted access
  - `revoked`: Client revoked access
- `permissions`: JSON object controlling what therapist can see
  - `read_journals`: Can read journal entries
  - `view_analytics`: Can see mood trends and themes
  - `add_notes`: Can add session notes

#### 2. Session Notes (MongoDB Collection)

```javascript
// MongoDB collection: session_notes
{
  "_id": ObjectId,
  "therapist_id": "7",
  "client_id": "15",
  "session_date": ISODate("2025-12-01T14:00:00Z"),
  "content": "Client showed significant improvement...",
  "mood_observation": "positive",  // positive, neutral, negative
  "tags": ["progress", "breakthrough"],
  "created_at": ISODate,
  "updated_at": ISODate
}
```

#### 3. Team Memberships

```sql
CREATE TABLE team_memberships (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    member_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL DEFAULT 'member',  -- owner, admin, member
    joined_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(team_id, member_id)
);

CREATE INDEX idx_team_memberships_team ON team_memberships(team_id);
CREATE INDEX idx_team_memberships_member ON team_memberships(member_id);
```

#### 4. Shared Journal Entries (MongoDB)

```javascript
// Add 'shared_with' field to existing journal_entries collection
{
  "_id": ObjectId,
  "user_id": "7",
  "text": "Journal entry...",
  "shared_with": ["team:5", "therapist:10"],  // Can be shared with teams or individuals
  "visibility": "private",  // private, team, therapist, public
  "created_at": ISODate,
  // ... existing fields
}
```

---

## 🔌 API Endpoints

### Therapist/Coach Endpoints

#### 1. Get Client List
```http
GET /therapist/clients
Authorization: Bearer {access_token}
```

**Response:**
```json
{
  "clients": [
    {
      "id": 15,
      "name": "John Doe",
      "email": "john@example.com",
      "status": "active",
      "since": "2025-11-01T10:00:00Z",
      "permissions": {
        "read_journals": true,
        "view_analytics": true,
        "add_notes": true
      },
      "last_journal_entry": "2025-12-01T09:30:00Z",
      "recent_mood": "neutral",
      "entry_count": 45
    }
  ],
  "total": 1,
  "pending_invitations": 2
}
```

#### 2. Get Client's Journal Entries
```http
GET /therapist/clients/{client_id}/journals?page=1&limit=20
Authorization: Bearer {access_token}
```

**Response:** Same as regular `/journal` endpoint but for client's entries

**Access Control:**
- Only if relationship status is `active`
- Only if `read_journals` permission is `true`
- Returns 403 if unauthorized

#### 3. Get Client's Analytics
```http
GET /therapist/clients/{client_id}/analytics/mood-trend?days=30
Authorization: Bearer {access_token}
```

**Response:** Same as regular analytics but for client

#### 4. Add Session Note
```http
POST /therapist/clients/{client_id}/notes
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "session_date": "2025-12-01T14:00:00Z",
  "content": "Client showed significant improvement in managing stress...",
  "mood_observation": "positive",
  "tags": ["progress", "stress-management"]
}
```

**Response:**
```json
{
  "id": "507f1f77bcf86cd799439011",
  "therapist_id": "7",
  "client_id": "15",
  "session_date": "2025-12-01T14:00:00Z",
  "content": "Client showed significant improvement...",
  "mood_observation": "positive",
  "tags": ["progress", "stress-management"],
  "created_at": "2025-12-01T14:30:00Z"
}
```

#### 5. Get Session Notes
```http
GET /therapist/clients/{client_id}/notes?page=1&limit=20
Authorization: Bearer {access_token}
```

**Response:**
```json
{
  "notes": [
    {
      "id": "507f1f77bcf86cd799439011",
      "session_date": "2025-12-01T14:00:00Z",
      "content": "Client showed improvement...",
      "mood_observation": "positive",
      "tags": ["progress"],
      "created_at": "2025-12-01T14:30:00Z"
    }
  ],
  "total": 15,
  "page": 1,
  "pages": 1
}
```

### Client Permission Endpoints

#### 6. Invite Therapist/Coach
```http
POST /client/invite-therapist
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "therapist_email": "therapist@example.com",
  "permissions": {
    "read_journals": true,
    "view_analytics": true,
    "add_notes": true
  }
}
```

#### 7. Manage Therapist Access
```http
GET /client/therapists
Authorization: Bearer {access_token}
```

**Response:**
```json
{
  "therapists": [
    {
      "id": 10,
      "name": "Dr. Smith",
      "email": "dr.smith@example.com",
      "status": "active",
      "since": "2025-11-01T10:00:00Z",
      "permissions": {
        "read_journals": true,
        "view_analytics": true,
        "add_notes": true
      }
    }
  ]
}
```

#### 8. Revoke Access
```http
DELETE /client/therapists/{therapist_id}
Authorization: Bearer {access_token}
```

### Team Endpoints

#### 9. Get Team Members
```http
GET /team/members
Authorization: Bearer {access_token}
```

#### 10. Get Team Journal Entries
```http
GET /team/journals?page=1&limit=20
Authorization: Bearer {access_token}
```

#### 11. Team Analytics
```http
GET /team/analytics/mood-trend?days=30
Authorization: Bearer {access_token}
```

---

## 🔐 Permission System

### Permission Matrix

| User Type  | Own Journals | Others' Journals | Session Notes | Team Journals |
|------------|--------------|------------------|---------------|---------------|
| Individual | ✅ Full      | ❌ None         | ❌ None       | ❌ None       |
| Therapist  | ✅ Full      | ✅ With permission | ✅ Own notes | ❌ None      |
| Coach      | ✅ Full      | ✅ With permission | ✅ Own notes | ❌ None      |
| Team       | ✅ Full      | ❌ None         | ❌ None       | ✅ Team only  |

### Access Control Rules

1. **Therapist Access:**
   - Must have `active` relationship with client
   - Respects permission flags (read_journals, view_analytics)
   - Can only see notes they created
   - Cannot modify client journals

2. **Client Control:**
   - Can invite therapists
   - Can revoke access anytime
   - Can view what therapist can see
   - Can see all session notes about them

3. **Team Access:**
   - Members can only see team-shared journals
   - Owners/admins can manage members
   - Analytics aggregate all member data

---

## 🚀 Implementation Phases

### Phase 1: Therapist-Client Relationships (Week 1)
- [x] Database schema for relationships
- [ ] Invite system (client invites therapist)
- [ ] Accept/decline invitations
- [ ] Permission management
- [ ] Basic access control

### Phase 2: Therapist Dashboard (Week 2)
- [ ] Client list endpoint
- [ ] Client journals access
- [ ] Client analytics access
- [ ] Filtering and search
- [ ] UI components

### Phase 3: Session Notes (Week 3)
- [ ] MongoDB collection setup
- [ ] Create/read/update/delete notes
- [ ] Tagging system
- [ ] Search notes
- [ ] UI for notes

### Phase 4: Alerts & Notifications (Week 4)
- [ ] Mood decline detection
- [ ] Alert therapist via email/notification
- [ ] Dashboard notifications
- [ ] Configurable thresholds

### Phase 5: Team Features (Week 5-6)
- [ ] Team memberships
- [ ] Shared journals
- [ ] Team analytics
- [ ] Collaboration features

---

## 📊 Dashboard Mockups

### Therapist Dashboard Layout

```
┌─────────────────────────────────────────────────────────┐
│  Clarity - Therapist Dashboard                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  📊 Overview                                             │
│  ┌──────────────┬──────────────┬──────────────┐        │
│  │ Total Clients│ Active Today │ Alerts       │        │
│  │      15      │      8       │      2       │        │
│  └──────────────┴──────────────┴──────────────┘        │
│                                                          │
│  🔔 Alerts                                               │
│  ⚠️ John Doe - Mood declining (last 3 entries)          │
│  ⚠️ Jane Smith - No entries in 7 days                   │
│                                                          │
│  👥 Clients                                              │
│  ┌────────────────────────────────────────────┐        │
│  │ 😊 John Doe          Last: 2h ago  [View]  │        │
│  │ 😐 Jane Smith        Last: 1d ago  [View]  │        │
│  │ 😔 Mike Johnson      Last: 3h ago  [View]  │        │
│  └────────────────────────────────────────────┘        │
│                                                          │
│  📝 Recent Session Notes                                │
│  • John Doe - Dec 1: Significant progress...            │
│  • Jane Smith - Nov 30: Discussed stress...             │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### Client Detail View (Therapist)

```
┌─────────────────────────────────────────────────────────┐
│  ← Back to Clients                                       │
├─────────────────────────────────────────────────────────┤
│  John Doe                                                │
│  john@example.com · Client since Nov 2025               │
│                                                          │
│  📊 Mood Trend (30 days)                                │
│  [Mood graph visualization]                              │
│                                                          │
│  🏷️ Common Themes                                        │
│  • Work (45%) • Anxiety (30%) • Relationships (15%)     │
│                                                          │
│  📝 Recent Journal Entries                               │
│  ┌────────────────────────────────────────────┐        │
│  │ Dec 1, 2025 - 😊 Positive                  │        │
│  │ Today was great! I finally...              │        │
│  │ [Read More]                                 │        │
│  ├────────────────────────────────────────────┤        │
│  │ Nov 30, 2025 - 😐 Neutral                  │        │
│  │ Feeling okay today, but...                 │        │
│  │ [Read More]                                 │        │
│  └────────────────────────────────────────────┘        │
│                                                          │
│  🗒️ Session Notes                                       │
│  [+ Add Session Note]                                   │
│  • Dec 1: Significant progress in managing stress       │
│  • Nov 28: Discussed coping strategies                  │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 🧪 Testing Scenarios

### Therapist Features
1. ✅ Therapist can view client list
2. ✅ Therapist can access client journals (with permission)
3. ✅ Therapist cannot access journals without permission
4. ✅ Therapist can add session notes
5. ✅ Therapist can view client analytics
6. ✅ Therapist cannot modify client journals
7. ✅ Therapist receives alerts for mood decline

### Client Permissions
1. ✅ Client can invite therapist
2. ✅ Client can revoke therapist access
3. ✅ Client can view their therapists
4. ✅ Client can modify permissions
5. ✅ Client can see session notes about them

### Team Features
1. ✅ Team members can view shared journals
2. ✅ Team members can post to team journal
3. ✅ Team analytics aggregate member data
4. ✅ Team owners can manage members

---

## 🔒 Security Considerations

1. **Access Control:**
   - Always verify relationship status before granting access
   - Check permission flags for every request
   - Therapists can only see active clients

2. **Data Privacy:**
   - Session notes are private (only therapist can see)
   - Clients can revoke access anytime
   - Audit log for access (who viewed what, when)

3. **HIPAA Compliance (Future):**
   - End-to-end encryption for sensitive data
   - Audit trails
   - Data retention policies
   - Secure communication channels

---

## 📈 Analytics for Therapists

### Client Progress Tracking

```http
GET /therapist/clients/{client_id}/progress?start_date=2025-11-01&end_date=2025-12-01
```

**Response:**
```json
{
  "client_id": 15,
  "period": {
    "start": "2025-11-01",
    "end": "2025-12-01"
  },
  "metrics": {
    "avg_sentiment": {
      "week1": -0.3,
      "week2": -0.1,
      "week3": 0.2,
      "week4": 0.5,
      "trend": "improving"
    },
    "entry_frequency": {
      "week1": 3,
      "week2": 5,
      "week3": 6,
      "week4": 7,
      "trend": "increasing"
    },
    "dominant_themes": ["work", "stress", "achievement"],
    "improvement_areas": ["stress-management", "work-life-balance"],
    "concerns": []
  }
}
```

---

## 🎯 Success Metrics

### For Therapists:
- Average number of clients per therapist
- Client engagement rate (entries per week)
- Client mood improvement over time
- Session notes completion rate

### For Clients:
- Percentage with therapist access granted
- Average permissions granted
- Satisfaction with therapist features

### For Platform:
- Active therapist-client relationships
- Feature adoption rate
- User retention improvement

---

## 🚀 Future Enhancements

1. **AI-Powered Insights:**
   - Automatic mood decline detection
   - Pattern recognition in journals
   - Suggested interventions

2. **Communication:**
   - In-app messaging between therapist and client
   - Appointment scheduling
   - Video session integration

3. **Advanced Analytics:**
   - Comparative analysis across clients
   - Predictive mood forecasting
   - Intervention effectiveness tracking

4. **Collaboration:**
   - Multi-therapist case management
   - Referral system
   - Peer consultation features

---

## 📋 Next Steps

1. **Review & Approve:** Confirm requirements
2. **Database Migration:** Create new tables
3. **API Implementation:** Build endpoints
4. **Testing:** Comprehensive test coverage
5. **Frontend:** UI components for dashboards
6. **Documentation:** API docs and user guides
7. **Deployment:** Staged rollout

---

**Ready to proceed with implementation?** Let me know which phase to start with!
