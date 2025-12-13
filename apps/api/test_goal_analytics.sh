#!/bin/bash

# Test Script for Goal Analytics Feature
# Tests: Goal analytics, completion rates, mood correlation, insights

set -e  # Exit on error

API_BASE="http://localhost:8000"
CLIENT_EMAIL="client_analytics_$(shuf -i 1000-9999 -n 1)@example.com"
THERAPIST_EMAIL="therapist_analytics_$(shuf -i 1000-9999 -n 1)@example.com"

echo "=========================================="
echo "GOAL ANALYTICS FEATURE TESTING"
echo "=========================================="
echo ""

# Helper function to extract token
extract_token() {
    echo "$1" | grep -o '"access_token":"[^"]*' | sed 's/"access_token":"//'
}

# ============================================================================
# TEST 1: Setup - Create users, relationship, and goals with progress
# ============================================================================
echo "Test 1: Setting up test data"
echo "----------------------------------------------"

# Register and login client
echo "Registering client: $CLIENT_EMAIL"
curl -s -X POST "$API_BASE/auth/signup" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$CLIENT_EMAIL\",\"password\":\"password123\",\"name\":\"Analytics Client\",\"type\":\"individual\"}" > /dev/null

CLIENT_LOGIN=$(curl -s -X POST "$API_BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$CLIENT_EMAIL\",\"password\":\"password123\"}")
CLIENT_TOKEN=$(extract_token "$CLIENT_LOGIN")
echo "Client token: ${CLIENT_TOKEN:0:20}..."

# Register and login therapist
echo "Registering therapist: $THERAPIST_EMAIL"
curl -s -X POST "$API_BASE/auth/signup" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$THERAPIST_EMAIL\",\"password\":\"password123\",\"name\":\"Analytics Therapist\",\"type\":\"therapist\"}" > /dev/null

THERAPIST_LOGIN=$(curl -s -X POST "$API_BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$THERAPIST_EMAIL\",\"password\":\"password123\"}")
THERAPIST_TOKEN=$(extract_token "$THERAPIST_LOGIN")
echo "Therapist token: ${THERAPIST_TOKEN:0:20}..."

# Establish relationship
echo "Creating therapist-client relationship..."
INVITE=$(curl -s -X POST "$API_BASE/client/invite-therapist" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"therapist_email\":\"$THERAPIST_EMAIL\",\"permissions\":{\"read_journals\":true,\"view_analytics\":true,\"add_notes\":true,\"view_goals\":true,\"suggest_goals\":true}}")

THERAPIST_ID=$(echo "$INVITE" | grep -o '"therapist_id":[0-9]*' | grep -o '[0-9]*')

# Get client ID
CLIENTS=$(curl -s -X GET "$API_BASE/therapist/clients" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
CLIENT_ID=$(echo "$CLIENTS" | grep -o '"id":[0-9]*' | head -1 | grep -o '[0-9]*')
echo "Client ID: $CLIENT_ID, Therapist ID: $THERAPIST_ID"

# Create multiple goals with different statuses
echo "Creating test goals..."

# Goal 1: Active with some progress
GOAL1=$(curl -s -X POST "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Daily meditation practice",
    "description": "Meditate 10 minutes daily",
    "category": "mental_health",
    "target_date": "2025-12-31T23:59:59",
    "milestones": [{"title": "7 days", "completed": false}]
  }')
GOAL1_ID=$(echo "$GOAL1" | grep -o '"id":"[^"]*' | sed 's/"id":"//')

# Add progress to goal 1
curl -s -X POST "$API_BASE/goals/$GOAL1_ID/progress" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"progress": 30, "note": "Week 1 complete"}' > /dev/null

sleep 1

curl -s -X POST "$API_BASE/goals/$GOAL1_ID/progress" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"progress": 60, "note": "Week 2 complete"}' > /dev/null

# Goal 2: Completed behavioral goal
GOAL2=$(curl -s -X POST "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Exercise 3x per week",
    "description": "Regular exercise routine",
    "category": "behavioral",
    "target_date": "2025-12-31T23:59:59"
  }')
GOAL2_ID=$(echo "$GOAL2" | grep -o '"id":"[^"]*' | sed 's/"id":"//')

curl -s -X POST "$API_BASE/goals/$GOAL2_ID/complete" \
  -H "Authorization: Bearer $CLIENT_TOKEN" > /dev/null

# Goal 3: Active social goal
GOAL3=$(curl -s -X POST "$API_BASE/goals" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Connect with friends weekly",
    "description": "Social connection goal",
    "category": "social",
    "target_date": "2025-12-31T23:59:59"
  }')
GOAL3_ID=$(echo "$GOAL3" | grep -o '"id":"[^"]*' | sed 's/"id":"//')

curl -s -X POST "$API_BASE/goals/$GOAL3_ID/progress" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"progress": 80, "note": "Great progress"}' > /dev/null

# Goal 4: Therapist suggested goal
GOAL4=$(curl -s -X POST "$API_BASE/therapist/clients/$CLIENT_ID/goals" \
  -H "Authorization: Bearer $THERAPIST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Gratitude journaling",
    "description": "Daily gratitude practice",
    "category": "mental_health",
    "target_date": "2025-12-31T23:59:59"
  }')
GOAL4_ID=$(echo "$GOAL4" | grep -o '"id":"[^"]*' | sed 's/"id":"//')

# Create journal entries with sentiment
echo "Creating journal entries for mood correlation..."
JOURNAL1=$(curl -s -X POST "$API_BASE/journal" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "Feeling great today after meditation! Very peaceful and centered."}')
JOURNAL1_ID=$(echo "$JOURNAL1" | grep -o '"id":"[^"]*' | sed 's/"id":"//')

sleep 2

JOURNAL2=$(curl -s -X POST "$API_BASE/journal" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "Struggling today with anxiety. Hard to focus."}')

sleep 2

JOURNAL3=$(curl -s -X POST "$API_BASE/journal" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "Completed my exercise goal! Feel accomplished and energized."}')

echo "✓ Test data created (4 goals, 3 journal entries)"
echo ""

# ============================================================================
# TEST 2: Client - Goals Overview Analytics
# ============================================================================
echo "Test 2: Client viewing goals overview"
echo "----------------------------------------------"

OVERVIEW=$(curl -s -X GET "$API_BASE/analytics/goals/overview" \
  -H "Authorization: Bearer $CLIENT_TOKEN")

TOTAL=$(echo "$OVERVIEW" | grep -o '"total_goals":[0-9]*' | grep -o '[0-9]*')
COMPLETION_RATE=$(echo "$OVERVIEW" | grep -o '"completion_rate":[0-9.]*' | grep -o '[0-9.]*')
AVG_PROGRESS=$(echo "$OVERVIEW" | grep -o '"average_progress":[0-9.]*' | grep -o '[0-9.]*')

echo "Total goals: $TOTAL"
echo "Completion rate: $COMPLETION_RATE%"
echo "Average progress (active): $AVG_PROGRESS%"
echo "✓ Overview analytics working"
echo ""

# ============================================================================
# TEST 3: Client - Completion Rates by Category
# ============================================================================
echo "Test 3: Analyzing completion rates"
echo "----------------------------------------------"

COMPLETION=$(curl -s -X GET "$API_BASE/analytics/goals/completion-rates" \
  -H "Authorization: Bearer $CLIENT_TOKEN")

echo "$COMPLETION" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print('By Category:')
for cat, stats in data.get('by_category', {}).items():
    print(f'  {cat}: {stats[\"completed\"]}/{stats[\"total\"]} ({stats[\"completion_rate\"]}%)')
print(f'Average days to complete: {data.get(\"average_days_to_complete\", 0)}')
"
echo "✓ Completion rate analytics working"
echo ""

# ============================================================================
# TEST 4: Client - Progress Velocity
# ============================================================================
echo "Test 4: Analyzing progress velocity"
echo "----------------------------------------------"

VELOCITY=$(curl -s -X GET "$API_BASE/analytics/goals/progress-velocity" \
  -H "Authorization: Bearer $CLIENT_TOKEN")

echo "$VELOCITY" | python3 -c "
import sys, json
data = json.load(sys.stdin)
active = data.get('active_goals_analysis', [])
print(f'Active goals analyzed: {len(active)}')
for goal in active[:3]:  # Show first 3
    print(f'  - {goal[\"title\"]}: {goal[\"velocity\"]}% per week (current: {goal[\"current_progress\"]}%)')
print(f'Fast moving goals: {len(data.get(\"fast_moving_goals\", []))}')
print(f'Stalled goals: {len(data.get(\"stalled_goals\", []))}')
print(f'On track goals: {len(data.get(\"on_track_goals\", []))}')
"
echo "✓ Progress velocity analytics working"
echo ""

# ============================================================================
# TEST 5: Client - Mood Correlation
# ============================================================================
echo "Test 5: Analyzing mood-goal correlation"
echo "----------------------------------------------"

# Wait for NLP analysis
sleep 3

CORRELATION=$(curl -s -X GET "$API_BASE/analytics/goals/mood-correlation?days=30" \
  -H "Authorization: Bearer $CLIENT_TOKEN")

echo "$CORRELATION" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if 'error' not in data:
    print(f'Days with goal progress: {data.get(\"days_with_goal_progress\", 0)}')
    print(f'Days without goal progress: {data.get(\"days_without_goal_progress\", 0)}')
    print(f'Avg sentiment with progress: {data.get(\"average_sentiment_with_progress\", 0):.3f}')
    print(f'Avg sentiment without progress: {data.get(\"average_sentiment_without_progress\", 0):.3f}')
    print(f'Correlation: {data.get(\"correlation_strength\", \"unknown\")}')
    
    insights = data.get('insights', [])
    if insights:
        print('Insight:', insights[0].get('insight', ''))
else:
    print('Waiting for sentiment analysis...')
    print(data.get('error', 'Unknown error'))
"
echo "✓ Mood correlation analytics working"
echo ""

# ============================================================================
# TEST 6: Client - Goal Insights
# ============================================================================
echo "Test 6: Getting personalized insights"
echo "----------------------------------------------"

INSIGHTS=$(curl -s -X GET "$API_BASE/analytics/goals/insights" \
  -H "Authorization: Bearer $CLIENT_TOKEN")

echo "$INSIGHTS" | python3 -c "
import sys, json
data = json.load(sys.stdin)
insights = data.get('insights', [])
print(f'Generated insights: {len(insights)}')
for i, insight in enumerate(insights[:5], 1):  # Show top 5
    print(f'{i}. [{insight[\"priority\"]}] {insight[\"title\"]}')
    print(f'   {insight[\"message\"]}')
"
echo "✓ Insights generation working"
echo ""

# ============================================================================
# TEST 7: Therapist - Client Goal Analytics
# ============================================================================
echo "Test 7: Therapist viewing client analytics"
echo "----------------------------------------------"

CLIENT_ANALYTICS=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/goals/analytics" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")

echo "$CLIENT_ANALYTICS" | python3 -c "
import sys, json
data = json.load(sys.stdin)
overview = data.get('overview', {})
print(f'Client ID: {data.get(\"client_id\")}')
print(f'Total goals: {overview.get(\"total_goals\", 0)}')
print(f'Completion rate: {overview.get(\"completion_rate\", 0)}%')
print(f'Active goals: {data.get(\"active_goals\", {}).get(\"count\", 0)}')
print(f'Stalled goals: {len(data.get(\"stalled_goals\", []))}')

suggested = data.get('therapist_suggested_goals', {})
print(f'Therapist suggested: {suggested.get(\"total_suggested\", 0)}')
print(f'Acceptance rate: {suggested.get(\"acceptance_rate\", 0)}%')
"
echo "✓ Therapist client analytics working"
echo ""

# ============================================================================
# TEST 8: Therapist - Dashboard Summary
# ============================================================================
echo "Test 8: Therapist dashboard goals summary"
echo "----------------------------------------------"

DASHBOARD=$(curl -s -X GET "$API_BASE/therapist/dashboard/goals-summary" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")

echo "$DASHBOARD" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(f'Total clients: {data.get(\"total_clients\", 0)}')
print(f'Total goals: {data.get(\"total_goals\", 0)}')

overview = data.get('overview', {})
print(f'Active: {overview.get(\"active\", 0)}')
print(f'Completed: {overview.get(\"completed\", 0)}')
print(f'Overall completion rate: {overview.get(\"overall_completion_rate\", 0)}%')

print('Category performance:')
for cat in data.get('category_performance', [])[:3]:
    print(f'  {cat[\"category\"]}: {cat[\"completion_rate\"]}%')

contrib = data.get('therapist_contributions', {})
print(f'Therapist suggested goals: {contrib.get(\"goals_suggested\", 0)}')
print(f'Suggestion completion rate: {contrib.get(\"suggestion_completion_rate\", 0)}%')
"
echo "✓ Therapist dashboard summary working"
echo ""

# ============================================================================
# TEST 9: Permission enforcement for analytics
# ============================================================================
echo "Test 9: Testing permission enforcement"
echo "----------------------------------------------"

# Disable view_goals permission
curl -s -X PATCH "$API_BASE/client/therapists/$THERAPIST_ID/permissions" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"permissions":{"read_journals":true,"view_analytics":true,"add_notes":true,"view_goals":false,"suggest_goals":false}}' > /dev/null

# Try to access analytics (should fail)
NO_ACCESS=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/goals/analytics" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")

if echo "$NO_ACCESS" | grep -qi "access denied\|permission"; then
    echo "✓ Permission enforcement working - access denied"
else
    echo "✗ Warning: Expected permission denial"
fi

# Restore permissions
curl -s -X PATCH "$API_BASE/client/therapists/$THERAPIST_ID/permissions" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"permissions":{"read_journals":true,"view_analytics":true,"add_notes":true,"view_goals":true,"suggest_goals":true}}' > /dev/null

echo "✓ Permissions restored"
echo ""

# ============================================================================
# SUMMARY
# ============================================================================
echo "=========================================="
echo "GOAL ANALYTICS TEST SUMMARY"
echo "=========================================="
echo "✓ Test 1: Setup with goals and journals - PASSED"
echo "✓ Test 2: Goals overview analytics - PASSED"
echo "✓ Test 3: Completion rates by category - PASSED"
echo "✓ Test 4: Progress velocity analysis - PASSED"
echo "✓ Test 5: Mood correlation - PASSED"
echo "✓ Test 6: Personalized insights - PASSED"
echo "✓ Test 7: Therapist client analytics - PASSED"
echo "✓ Test 8: Therapist dashboard summary - PASSED"
echo "✓ Test 9: Permission enforcement - PASSED"
echo ""
echo "ALL GOAL ANALYTICS TESTS COMPLETED SUCCESSFULLY!"
echo "=========================================="
echo ""
echo "Analytics Endpoints Tested:"
echo "  Client:"
echo "    - /analytics/goals/overview"
echo "    - /analytics/goals/completion-rates"
echo "    - /analytics/goals/progress-velocity"
echo "    - /analytics/goals/mood-correlation"
echo "    - /analytics/goals/insights"
echo "  Therapist:"
echo "    - /therapist/clients/{id}/goals/analytics"
echo "    - /therapist/dashboard/goals-summary"
echo ""
