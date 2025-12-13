# Goal Analytics - Quick Reference

## Overview

Goal analytics provides comprehensive insights into goal-setting patterns, completion rates, progress velocity, and correlation with mood/sentiment from journal entries.

**Status**: ✅ Fully Implemented (9/9 tests passing)  
**Test Script**: `./apps/api/test_goal_analytics.sh`

## Client Analytics Endpoints

### 1. Goals Overview
**Endpoint**: `GET /analytics/goals/overview`  
**Purpose**: High-level summary of all goals  
**Returns**:
- Total goals count
- Breakdown by status (active/completed/paused/abandoned)
- Breakdown by category
- Overall completion rate
- Average progress for active goals
- 5 most recently completed goals

**Use case**: Dashboard overview widget

---

### 2. Completion Rates
**Endpoint**: `GET /analytics/goals/completion-rates`  
**Purpose**: Deep-dive into completion patterns  
**Returns**:
- Completion rate by category
- Monthly completion trend (last 6 months)
- Average days to complete goals
- 3 fastest completions
- 3 slowest completions

**Use case**: Identify which goal types work best for user

---

### 3. Progress Velocity
**Endpoint**: `GET /analytics/goals/progress-velocity`  
**Purpose**: Analyze momentum and identify stalled goals  
**Returns**:
- Velocity (% per week) for each active goal
- Projected completion dates
- Stalled goals (no update in 14+ days)
- Fast-moving goals (≥10% per week)
- On-track goals (steady progress)

**Use case**: Early warning system for goals needing attention

---

### 4. Mood Correlation
**Endpoint**: `GET /analytics/goals/mood-correlation?days=30`  
**Purpose**: Link goal progress to emotional well-being  
**Parameters**:
- `days`: Number of days to analyze (7-365, default: 30)

**Returns**:
- Average sentiment on days with goal progress
- Average sentiment on days without goal progress
- Sentiment difference and correlation strength
- Personalized insights about the relationship
- Count of progress updates linked to journal entries

**Use case**: Show client how goals impact mood positively

---

### 5. Personalized Insights
**Endpoint**: `GET /analytics/goals/insights`  
**Purpose**: AI-generated actionable recommendations  
**Returns**:
- List of insights sorted by priority (high/medium/low)
- Each insight includes: type, title, message, priority

**Insight Types**:
- Getting started (no goals yet)
- Category strength (best performing area)
- Stalled goals alert
- Goal overload (too many active goals)
- Ready for more (no active goals)
- High achiever (≥60% completion)
- Completion challenge (<30% completion)
- Use milestones recommendation
- Consistent tracker praise

**Use case**: Weekly digest or in-app notifications

---

## Therapist Analytics Endpoints

### 1. Client Goal Analytics
**Endpoint**: `GET /therapist/clients/{client_id}/goals/analytics`  
**Permission**: Requires `view_goals`  
**Purpose**: Comprehensive analytics for a specific client  
**Returns**:
- Goal overview (total, by status, by category)
- Active goals summary with average progress
- Stalled goals list with details
- Therapist-suggested goals statistics
- Recent completions

**Use case**: Prepare for therapy sessions, identify intervention needs

---

### 2. Dashboard Goals Summary
**Endpoint**: `GET /therapist/dashboard/goals-summary`  
**Purpose**: Aggregate statistics across all clients  
**Returns**:
- Total clients and total goals
- Overview by status with overall completion rate
- Category performance ranking
- Alerts: clients with stalled goals
- Therapist contribution metrics (suggestions, completion rates)
- Recent completions across all clients with names

**Use case**: Practice-wide dashboard, identify trends

---

## Quick Examples

### Client: Check if goals improve mood
```bash
curl -X GET "http://localhost:8000/analytics/goals/mood-correlation?days=30" \
  -H "Authorization: Bearer $CLIENT_TOKEN"
```

### Client: Get weekly insights
```bash
curl -X GET "http://localhost:8000/analytics/goals/insights" \
  -H "Authorization: Bearer $CLIENT_TOKEN"
```

### Therapist: Check which clients need support
```bash
curl -X GET "http://localhost:8000/therapist/dashboard/goals-summary" \
  -H "Authorization: Bearer $THERAPIST_TOKEN"
```

### Therapist: Deep-dive on specific client
```bash
curl -X GET "http://localhost:8000/therapist/clients/41/goals/analytics" \
  -H "Authorization: Bearer $THERAPIST_TOKEN"
```

---

## Key Metrics

### Velocity Calculation
```
velocity = (progress_change / days_between_updates) * 7
```
- Expressed as percentage points per week
- Example: 30% progress in 2 days = 105% per week velocity

### Correlation Strength
- **Strong**: |sentiment_difference| > 0.3
- **Moderate**: |sentiment_difference| > 0.15  
- **Weak**: |sentiment_difference| ≤ 0.15

### Stalled Goal Definition
- No progress update in ≥14 days
- Or created >14 days ago with no updates

---

## Integration with Existing Features

### Phase 1: Relationships
- Analytics respect permission system
- Therapists need `view_goals` permission

### Phase 2: Journal & Analytics
- Mood correlation uses sentiment from journal entries
- Progress updates can link to specific journal entries
- Integrates with existing `/analytics` endpoints

### Phase 3: Alerts (Upcoming)
- Stalled goal detection → reminder notifications
- Completion events → celebration messages
- Velocity drops → encouragement alerts
- Milestone achievements → progress notifications

---

## Performance Notes

- All analytics queries are filtered by `user_id` for security
- Progress history only loaded when needed
- Pagination applied where appropriate
- MongoDB aggregation used for efficiency
- Recommended indexes:
  ```javascript
  db.goals.createIndex({ user_id: 1, status: 1 })
  db.goals.createIndex({ user_id: 1, category: 1 })
  db.goal_progress.createIndex({ goal_id: 1, created_at: -1 })
  db.journal_entries.createIndex({ user_id: 1, created_at: -1 })
  ```

---

## Testing

Run comprehensive analytics tests:
```bash
cd apps/api
./test_goal_analytics.sh
```

**Coverage**: 9 test scenarios
1. Setup (goals + journals)
2. Overview analytics
3. Completion rates
4. Progress velocity
5. Mood correlation
6. Personalized insights
7. Therapist client analytics
8. Therapist dashboard
9. Permission enforcement

All tests passing ✅

---

## Error Handling

### Common Responses

**Insufficient data for mood correlation**:
```json
{
    "error": "Not enough journal entries with sentiment analysis",
    "days_analyzed": 30,
    "journal_entries_found": 0
}
```

**No goals set**:
```json
{
    "total_goals": 0,
    "by_status": {},
    "by_category": {},
    "completion_rate": 0.0,
    "average_progress": 0.0,
    "recently_completed": []
}
```

**Permission denied**:
```json
{
    "detail": "Access denied: view_goals permission required"
}
```

---

## Future Enhancements

1. **Predictive Analytics**:
   - ML model to predict goal completion likelihood
   - Recommend optimal milestone count
   - Suggest best time of day for updates

2. **Comparative Analytics**:
   - Anonymous benchmarking against similar users
   - Goal difficulty scoring
   - Success rate by goal complexity

3. **Advanced Correlations**:
   - Link to sleep/exercise data
   - Seasonal patterns
   - Day-of-week analysis

4. **Export & Reports**:
   - PDF progress reports
   - CSV data export
   - Shareable achievement summaries

---

**Documentation**: See `GOAL_TRACKING_SUMMARY.md` for complete feature documentation
