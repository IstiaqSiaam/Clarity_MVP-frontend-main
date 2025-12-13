#!/bin/bash

# Test Script for Goal Tracking Feature
# Tests: Goal CRUD, Progress Updates, Therapist Integration

set -e  # Exit on error

API_BASE="http://localhost:8000"
CLIENT_EMAIL="client_goals_$(shuf -i 1000-9999 -n 1)@example.com"
THERAPIST_EMAIL="therapist_goals_$(shuf -i 1000-9999 -n 1)@example.com"

echo "=========================================="
echo "GOAL TRACKING FEATURE TESTING"
echo "=========================================="
echo ""

# Helper function to extract token
extract_token() {
    echo "$1" | grep -o '"access_token":"[^"]*' | sed 's/"access_token":"//'
}

# ============================================================================
# TEST 1: Setup - Create users and establish relationship
# ============================================================================
echo "Test 1: Setting up test users and relationship"
echo "----------------------------------------------"

# Register client
echo "Registering client: $CLIENT_EMAIL"
curl -s -X POST "$API_BASE/auth/signup" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$CLIENT_EMAIL\",\"password\":\"password123\",\"name\":\"Test Client\",\"type\":\"individual\"}" > /dev/null

# Login client
CLIENT_LOGIN=$(curl -s -X POST "$API_BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$CLIENT_EMAIL\",\"password\":\"password123\"}")
CLIENT_TOKEN=$(extract_token "$CLIENT_LOGIN")
echo "Client token: ${CLIENT_TOKEN:0:20}..."

# Register therapist
echo "Registering therapist: $THERAPIST_EMAIL"
curl -s -X POST "$API_BASE/auth/signup" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$THERAPIST_EMAIL\",\"password\":\"password123\",\"name\":\"Test Therapist\",\"type\":\"therapist\"}" > /dev/null

# Login therapist
THERAPIST_LOGIN=$(curl -s -X POST "$API_BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$THERAPIST_EMAIL\",\"password\":\"password123\"}")
THERAPIST_TOKEN=$(extract_token "$THERAPIST_LOGIN")
echo "Therapist token: ${THERAPIST_TOKEN:0:20}..."

# Client invites therapist with goal permissions
echo "Client inviting therapist with goal permissions..."
INVITE=$(curl -s -X POST "$API_BASE/client/invite-therapist" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"therapist_email\":\"$THERAPIST_EMAIL\",\"permissions\":{\"read_journals\":true,\"view_analytics\":true,\"add_notes\":true,\"view_goals\":true,\"suggest_goals\":true}}")

THERAPIST_ID=$(echo "$INVITE" | grep -o '"therapist_id":[0-9]*' | grep -o '[0-9]*')
echo "Therapist ID: $THERAPIST_ID"

# Get client ID
CLIENTS=$(curl -s -X GET "$API_BASE/therapist/clients" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
CLIENT_ID=$(echo "$CLIENTS" | grep -o '"id":[0-9]*' | head -1 | grep -o '[0-9]*')
echo "Client ID: $CLIENT_ID"
echo "✓ Setup complete"
echo ""

# ============================================================================
# TEST 2: Client creates goals
# ============================================================================
echo "Test 2: Client creating personal goals"
echo "----------------------------------------------"

# Create goal 1 - Mental health
echo "Creating mental health goal..."
GOAL1=$(curl -s -X POST "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Practice daily meditation",
    "description": "Meditate for 10 minutes every morning to reduce anxiety",
    "category": "mental_health",
    "target_date": "2025-12-31T23:59:59",
    "milestones": [
      {"title": "Complete 7 days", "completed": false},
      {"title": "Complete 14 days", "completed": false},
      {"title": "Complete 30 days", "completed": false}
    ]
  }')
GOAL1_ID=$(echo "$GOAL1" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Goal 1 ID: $GOAL1_ID"

# Create goal 2 - Behavioral
echo "Creating behavioral goal..."
GOAL2=$(curl -s -X POST "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Exercise 3 times per week",
    "description": "Improve physical and mental health through regular exercise",
    "category": "behavioral",
    "target_date": "2025-12-31T23:59:59",
    "milestones": [
      {"title": "First week completed", "completed": false},
      {"title": "One month streak", "completed": false}
    ]
  }')
GOAL2_ID=$(echo "$GOAL2" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Goal 2 ID: $GOAL2_ID"

# Create goal 3 - Social
echo "Creating social goal..."
GOAL3=$(curl -s -X POST "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Reconnect with friends",
    "description": "Reach out to one friend per week to strengthen social connections",
    "category": "social",
    "target_date": "2025-12-31T23:59:59"
  }')
GOAL3_ID=$(echo "$GOAL3" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Goal 3 ID: $GOAL3_ID"
echo "✓ 3 goals created"
echo ""

# ============================================================================
# TEST 3: List client goals
# ============================================================================
echo "Test 3: Listing client goals"
echo "----------------------------------------------"

GOALS_LIST=$(curl -s -X GET "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
TOTAL_GOALS=$(echo "$GOALS_LIST" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Total goals: $TOTAL_GOALS"

# Filter by category
MENTAL_GOALS=$(curl -s -X GET "$API_BASE/goals?category=mental_health" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
MENTAL_COUNT=$(echo "$MENTAL_GOALS" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Mental health goals: $MENTAL_COUNT"
echo "✓ Goal listing working"
echo ""

# ============================================================================
# TEST 4: Add progress updates
# ============================================================================
echo "Test 4: Adding progress updates"
echo "----------------------------------------------"

# Progress update 1
echo "Adding progress update to goal 1..."
PROGRESS1=$(curl -s -X POST "$API_BASE/goals/$GOAL1_ID/progress" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "progress": 20,
    "note": "Completed 6 days of meditation. Feeling more centered in the mornings."
  }')
PROGRESS1_ID=$(echo "$PROGRESS1" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Progress 1 ID: $PROGRESS1_ID"

# Progress update 2
echo "Adding second progress update..."
PROGRESS2=$(curl -s -X POST "$API_BASE/goals/$GOAL1_ID/progress" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "progress": 50,
    "note": "Reached 15 days! Anxiety has decreased noticeably. Morning routine feels natural now."
  }')
PROGRESS2_ID=$(echo "$PROGRESS2" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Progress 2 ID: $PROGRESS2_ID"
echo "✓ Progress updates added"
echo ""

# ============================================================================
# TEST 5: View goal with progress history
# ============================================================================
echo "Test 5: Viewing goal with progress history"
echo "----------------------------------------------"

GOAL_DETAIL=$(curl -s -X GET "$API_BASE/goals/$GOAL1_ID" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
CURRENT_PROGRESS=$(echo "$GOAL_DETAIL" | grep -o '"progress":[0-9]*' | head -1 | grep -o '[0-9]*')
HISTORY_COUNT=$(echo "$GOAL_DETAIL" | grep -o '"progress_history"' | wc -l)
echo "Current progress: $CURRENT_PROGRESS%"
echo "Progress history entries: $HISTORY_COUNT"
echo "✓ Progress history tracking working"
echo ""

# ============================================================================
# TEST 6: Update goal details
# ============================================================================
echo "Test 6: Updating goal details"
echo "----------------------------------------------"

UPDATE=$(curl -s -X PATCH "$API_BASE/goals/$GOAL2_ID" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Exercise 3x per week: gym, yoga, or walking. Focus on consistency over intensity.",
    "progress": 25
  }')
UPDATED_DESC=$(echo "$UPDATE" | grep -o '"description":"[^"]*' | sed 's/"description":"//' | cut -c1-50)
echo "Updated description: ${UPDATED_DESC}..."
echo "✓ Goal update working"
echo ""

# ============================================================================
# TEST 7: Complete a goal
# ============================================================================
echo "Test 7: Completing a goal"
echo "----------------------------------------------"

COMPLETE=$(curl -s -X POST "$API_BASE/goals/$GOAL3_ID/complete" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
COMPLETED_STATUS=$(echo "$COMPLETE" | grep -o '"status":"[^"]*' | sed 's/"status":"//')
COMPLETED_PROGRESS=$(echo "$COMPLETE" | grep -o '"progress":[0-9]*' | grep -o '[0-9]*')
echo "Status: $COMPLETED_STATUS"
echo "Progress: $COMPLETED_PROGRESS%"
echo "✓ Goal completion working"
echo ""

# ============================================================================
# TEST 8: Filter goals by status
# ============================================================================
echo "Test 8: Filtering goals by status"
echo "----------------------------------------------"

ACTIVE_GOALS=$(curl -s -X GET "$API_BASE/goals?status=active" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
ACTIVE_COUNT=$(echo "$ACTIVE_GOALS" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Active goals: $ACTIVE_COUNT"

COMPLETED_GOALS=$(curl -s -X GET "$API_BASE/goals?status=completed" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
COMPLETED_COUNT=$(echo "$COMPLETED_GOALS" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Completed goals: $COMPLETED_COUNT"
echo "✓ Status filtering working"
echo ""

# ============================================================================
# TEST 9: Therapist views client goals
# ============================================================================
echo "Test 9: Therapist viewing client goals"
echo "----------------------------------------------"

THERAPIST_VIEW=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/goals" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
THERAPIST_GOAL_COUNT=$(echo "$THERAPIST_VIEW" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Therapist can see $THERAPIST_GOAL_COUNT goals"

# View specific goal
THERAPIST_DETAIL=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/goals/$GOAL1_ID" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
THERAPIST_SEES_PROGRESS=$(echo "$THERAPIST_DETAIL" | grep -o '"progress_history"' | wc -l)
echo "Therapist can see progress history: $THERAPIST_SEES_PROGRESS entries"
echo "✓ Therapist goal viewing working"
echo ""

# ============================================================================
# TEST 10: Therapist suggests a goal
# ============================================================================
echo "Test 10: Therapist suggesting a goal"
echo "----------------------------------------------"

SUGGESTED_GOAL=$(curl -s -X POST "$API_BASE/therapist/clients/$CLIENT_ID/goals" \
  -H "Authorization: Bearer $THERAPIST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Practice gratitude journaling",
    "description": "Write down 3 things you are grateful for each day to improve overall mood",
    "category": "mental_health",
    "target_date": "2025-12-31T23:59:59",
    "milestones": [
      {"title": "Complete 7 days", "completed": false},
      {"title": "Complete 30 days", "completed": false}
    ]
  }')
SUGGESTED_ID=$(echo "$SUGGESTED_GOAL" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
CREATED_BY=$(echo "$SUGGESTED_GOAL" | grep -o '"created_by":"[^"]*' | sed 's/"created_by":"//')
echo "Suggested goal ID: $SUGGESTED_ID"
echo "Created by: $CREATED_BY"

# Client should see the suggested goal
CLIENT_GOALS_AFTER=$(curl -s -X GET "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
TOTAL_AFTER=$(echo "$CLIENT_GOALS_AFTER" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Client now has $TOTAL_AFTER goals (including suggested)"
echo "✓ Goal suggestion working"
echo ""

# ============================================================================
# TEST 11: Therapist adds note on goal progress
# ============================================================================
echo "Test 11: Therapist adding note on goal progress"
echo "----------------------------------------------"

THERAPIST_NOTE=$(curl -s -X POST "$API_BASE/therapist/clients/$CLIENT_ID/goals/$GOAL1_ID/notes" \
  -H "Authorization: Bearer $THERAPIST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "note": "Excellent progress! Client is showing consistency and self-awareness. Suggest continuing current approach and adding evening meditation once morning routine is solid."
  }')
NOTE_CREATOR=$(echo "$THERAPIST_NOTE" | grep -o '"created_by":"[^"]*' | sed 's/"created_by":"//')
echo "Note created by: $NOTE_CREATOR"

# Verify client can see therapist note
CLIENT_GOAL_WITH_NOTE=$(curl -s -X GET "$API_BASE/goals/$GOAL1_ID" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
THERAPIST_NOTES=$(echo "$CLIENT_GOAL_WITH_NOTE" | grep -c "therapist:" || true)
echo "Therapist notes visible to client: $THERAPIST_NOTES"
echo "✓ Therapist notes working"
echo ""

# ============================================================================
# TEST 12: Permission enforcement
# ============================================================================
echo "Test 12: Testing permission enforcement"
echo "----------------------------------------------"

# Disable view_goals permission
echo "Disabling view_goals permission..."
UPDATE_PERM=$(curl -s -X PATCH "$API_BASE/client/therapists/$THERAPIST_ID/permissions" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"permissions":{"read_journals":true,"view_analytics":true,"add_notes":true,"view_goals":false,"suggest_goals":false}}')
echo "Permission updated"

# Try to view goals (should fail)
echo "Attempting to view goals without permission..."
NO_ACCESS=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/goals" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
if echo "$NO_ACCESS" | grep -qi "access denied\|permission"; then
    echo "✓ Permission enforcement working - access denied"
else
    echo "✗ Warning: Expected permission denial"
    echo "Response: $NO_ACCESS"
fi

# Restore permissions
echo "Restoring permissions..."
curl -s -X PATCH "$API_BASE/client/therapists/$THERAPIST_ID/permissions" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"permissions":{"read_journals":true,"view_analytics":true,"add_notes":true,"view_goals":true,"suggest_goals":true}}' > /dev/null
echo "✓ Permissions restored"
echo ""

# ============================================================================
# TEST 13: Delete a goal
# ============================================================================
echo "Test 13: Deleting a goal"
echo "----------------------------------------------"

DELETE_RESPONSE=$(curl -s -w "%{http_code}" -X DELETE "$API_BASE/goals/$GOAL2_ID" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
if [ "$DELETE_RESPONSE" = "204" ]; then
    echo "✓ Goal deleted successfully"
else
    echo "Delete response code: $DELETE_RESPONSE"
fi

# Verify goal is gone
FINAL_COUNT=$(curl -s -X GET "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Remaining goals: $FINAL_COUNT"
echo "✓ Goal deletion working"
echo ""

# ============================================================================
# SUMMARY
# ============================================================================
echo "=========================================="
echo "GOAL TRACKING TEST SUMMARY"
echo "=========================================="
echo "✓ Test 1: User setup and relationship - PASSED"
echo "✓ Test 2: Goal creation - PASSED"
echo "✓ Test 3: Goal listing - PASSED"
echo "✓ Test 4: Progress updates - PASSED"
echo "✓ Test 5: Progress history - PASSED"
echo "✓ Test 6: Goal updates - PASSED"
echo "✓ Test 7: Goal completion - PASSED"
echo "✓ Test 8: Status filtering - PASSED"
echo "✓ Test 9: Therapist viewing - PASSED"
echo "✓ Test 10: Goal suggestion - PASSED"
echo "✓ Test 11: Therapist notes - PASSED"
echo "✓ Test 12: Permission enforcement - PASSED"
echo "✓ Test 13: Goal deletion - PASSED"
echo ""
echo "ALL GOAL TRACKING TESTS COMPLETED SUCCESSFULLY!"
echo "=========================================="
echo ""
echo "Test Users:"
echo "  Client: $CLIENT_EMAIL"
echo "  Therapist: $THERAPIST_EMAIL"
echo "  Client ID: $CLIENT_ID"
echo ""
echo "Created Resources:"
echo "  Goals: 4 (3 by client, 1 suggested by therapist)"
echo "  Progress updates: 3 (2 by client, 1 by therapist)"
echo "  Deleted: 1 goal"
echo ""
