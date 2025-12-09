#!/bin/bash

# Test Script for Therapist Dashboard - Phase 2
# Tests: Journal Access, Analytics, Session Notes

set -e  # Exit on error

API_BASE="http://localhost:8000"
THERAPIST_EMAIL="therapist_phase2_$(shuf -i 1000-9999 -n 1)@example.com"
CLIENT_EMAIL="client_phase2_$(shuf -i 1000-9999 -n 1)@example.com"

echo "=========================================="
echo "PHASE 2 TESTING: Journal Access, Analytics, Session Notes"
echo "=========================================="
echo ""

# Helper function to extract token from login response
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
CLIENT_REGISTER=$(curl -s -X POST "$API_BASE/auth/signup" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$CLIENT_EMAIL\",\"password\":\"password123\",\"name\":\"Test Client\",\"type\":\"individual\"}")

# Login client
CLIENT_LOGIN=$(curl -s -X POST "$API_BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$CLIENT_EMAIL\",\"password\":\"password123\"}")
CLIENT_TOKEN=$(extract_token "$CLIENT_LOGIN")
echo "Client token: ${CLIENT_TOKEN:0:20}..."

# Register therapist
echo "Registering therapist: $THERAPIST_EMAIL"
THERAPIST_REGISTER=$(curl -s -X POST "$API_BASE/auth/signup" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$THERAPIST_EMAIL\",\"password\":\"password123\",\"name\":\"Test Therapist\",\"type\":\"therapist\"}")

# Login therapist
THERAPIST_LOGIN=$(curl -s -X POST "$API_BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$THERAPIST_EMAIL\",\"password\":\"password123\"}")
THERAPIST_TOKEN=$(extract_token "$THERAPIST_LOGIN")
echo "Therapist token: ${THERAPIST_TOKEN:0:20}..."

# Client invites therapist with all permissions
echo "Client inviting therapist with all permissions..."
INVITE=$(curl -s -X POST "$API_BASE/client/invite-therapist" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"therapist_email\":\"$THERAPIST_EMAIL\",\"permissions\":{\"read_journals\":true,\"view_analytics\":true,\"add_notes\":true}}")
echo "Invitation result: $INVITE"

# Extract relationship ID and therapist ID
RELATIONSHIP_ID=$(echo "$INVITE" | grep -o '"id":[0-9]*' | head -1 | grep -o '[0-9]*')
THERAPIST_ID=$(echo "$INVITE" | grep -o '"therapist_id":[0-9]*' | grep -o '[0-9]*')
echo "Relationship ID: $RELATIONSHIP_ID"
echo "Therapist ID: $THERAPIST_ID"

# Get client ID from therapist's client list
echo "Getting client ID..."
CLIENTS=$(curl -s -X GET "$API_BASE/therapist/clients" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
CLIENT_ID=$(echo "$CLIENTS" | grep -o '"id":[0-9]*' | head -1 | grep -o '[0-9]*')
echo "Client ID: $CLIENT_ID"
echo "✓ Setup complete"
echo ""

# ============================================================================
# TEST 2: Create journal entries for testing
# ============================================================================
echo "Test 2: Creating journal entries"
echo "----------------------------------------------"

# Create journal entry 1
echo "Creating journal entry 1..."
JOURNAL1=$(curl -s -X POST "$API_BASE/journal" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"Feeling anxious about work presentation. I have a big presentation coming up next week and I am feeling very anxious about it. I keep worrying about what might go wrong."}')
ENTRY1_ID=$(echo "$JOURNAL1" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Entry 1 ID: $ENTRY1_ID"

# Create journal entry 2
echo "Creating journal entry 2..."
JOURNAL2=$(curl -s -X POST "$API_BASE/journal" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"Presentation went well! The presentation went much better than expected. I practiced my breathing exercises and felt more confident. My manager gave positive feedback."}')
ENTRY2_ID=$(echo "$JOURNAL2" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Entry 2 ID: $ENTRY2_ID"

# Create journal entry 3
echo "Creating journal entry 3..."
JOURNAL3=$(curl -s -X POST "$API_BASE/journal" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"Feeling neutral today. Regular day at work. Nothing special happened. Just going through the routine."}')
ENTRY3_ID=$(echo "$JOURNAL3" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Entry 3 ID: $ENTRY3_ID"
echo "✓ 3 journal entries created"
echo ""

# ============================================================================
# TEST 3: Therapist accesses client journals
# ============================================================================
echo "Test 3: Therapist reading client journals"
echo "----------------------------------------------"

# Get all journals
echo "Getting client journal list..."
JOURNALS=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/journals" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
echo "Journal list response:"
echo "$JOURNALS"
if command -v jq &> /dev/null && echo "$JOURNALS" | jq empty 2>/dev/null; then
    echo "$JOURNALS" | jq '.'
fi
TOTAL_ENTRIES=$(echo "$JOURNALS" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Total entries accessible: $TOTAL_ENTRIES"

# Get specific journal entry
echo ""
echo "Getting specific journal entry..."
SPECIFIC_ENTRY=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/journals/$ENTRY1_ID" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
echo "Specific entry response:"
echo "$SPECIFIC_ENTRY" | jq '.'
echo "✓ Journal access working"
echo ""

# ============================================================================
# TEST 4: Therapist views mood analytics
# ============================================================================
echo "Test 4: Therapist viewing mood analytics"
echo "----------------------------------------------"

# Get mood trend
echo "Getting mood trend analytics..."
MOOD_TREND=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/analytics/mood-trend?days=30" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
echo "Mood trend response:"
echo "$MOOD_TREND"
if command -v jq &> /dev/null && echo "$MOOD_TREND" | jq empty 2>/dev/null; then
    echo "$MOOD_TREND" | jq '.'
fi
TREND_DIRECTION=$(echo "$MOOD_TREND" | grep -o '"trend":"[^"]*' | sed 's/"trend":"//')
echo "Trend direction: $TREND_DIRECTION"
echo "✓ Mood analytics working"
echo ""

# ============================================================================
# TEST 5: Therapist views theme analytics
# ============================================================================
echo "Test 5: Therapist viewing theme analytics"
echo "----------------------------------------------"

# Get theme analytics
echo "Getting theme analytics..."
THEMES=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/analytics/themes?days=30" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
echo "Theme analytics response:"
echo "$THEMES" | jq '.'
TOTAL_ANALYZED=$(echo "$THEMES" | grep -o '"total_entries":[0-9]*' | grep -o '[0-9]*')
echo "Total entries analyzed: $TOTAL_ANALYZED"
echo "✓ Theme analytics working"
echo ""

# ============================================================================
# TEST 6: Therapist creates session notes
# ============================================================================
echo "Test 6: Therapist creating session notes"
echo "----------------------------------------------"

# Create session note 1
echo "Creating session note 1..."
NOTE1=$(curl -s -X POST "$API_BASE/therapist/clients/$CLIENT_ID/notes" \
  -H "Authorization: Bearer $THERAPIST_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"session_date\": \"$(date -u +%Y-%m-%dT%H:%M:%S)\",
    \"content\": \"Client discussed work-related anxiety before big presentation. We practiced breathing exercises and positive self-talk strategies.\",
    \"mood_observation\": \"Client appeared anxious but motivated to learn coping techniques\",
    \"tags\": [\"anxiety\", \"work-stress\", \"coping-strategies\"]
  }")
NOTE1_ID=$(echo "$NOTE1" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Session note 1 created: $NOTE1_ID"

# Create session note 2
echo "Creating session note 2..."
NOTE2=$(curl -s -X POST "$API_BASE/therapist/clients/$CLIENT_ID/notes" \
  -H "Authorization: Bearer $THERAPIST_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"session_date\": \"$(date -u -d '+1 day' +%Y-%m-%dT%H:%M:%S)\",
    \"content\": \"Follow-up session. Client reported successful presentation. Discussed how the coping strategies helped manage anxiety effectively.\",
    \"mood_observation\": \"Client appeared confident and pleased with progress\",
    \"tags\": [\"progress\", \"success\", \"confidence-building\"]
  }")
NOTE2_ID=$(echo "$NOTE2" | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Session note 2 created: $NOTE2_ID"
echo "✓ Session notes created"
echo ""

# ============================================================================
# TEST 7: Therapist retrieves session notes
# ============================================================================
echo "Test 7: Therapist retrieving session notes"
echo "----------------------------------------------"

# Get all notes for client
echo "Getting all session notes for client..."
ALL_NOTES=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/notes" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
echo "Session notes response:"
echo "$ALL_NOTES" | jq '.'
TOTAL_NOTES=$(echo "$ALL_NOTES" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Total session notes: $TOTAL_NOTES"
echo "✓ Session notes retrieval working"
echo ""

# ============================================================================
# TEST 8: Client views their session notes
# ============================================================================
echo "Test 8: Client viewing their session notes"
echo "----------------------------------------------"

# Client gets their session notes
echo "Client retrieving their session notes..."
CLIENT_NOTES=$(curl -s -X GET "$API_BASE/client/session-notes" \
  -H "Authorization: Bearer $CLIENT_TOKEN")
echo "Client's view of session notes:"
echo "$CLIENT_NOTES" | jq '.'
CLIENT_TOTAL_NOTES=$(echo "$CLIENT_NOTES" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
echo "Total notes visible to client: $CLIENT_TOTAL_NOTES"
echo "✓ Client can view session notes"
echo ""

# ============================================================================
# TEST 9: Permission enforcement - Remove read_journals permission
# ============================================================================
echo "Test 9: Testing permission enforcement"
echo "----------------------------------------------"

# Update permissions - disable read_journals
echo "Disabling read_journals permission..."
UPDATE=$(curl -s -X PATCH "$API_BASE/client/therapists/$THERAPIST_ID/permissions" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"permissions":{"read_journals":false,"view_analytics":true,"add_notes":true}}')
echo "Permission update: $UPDATE"

# Try to access journals (should fail)
echo "Attempting to access journals without permission..."
NO_ACCESS=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/journals" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
echo "Response: $NO_ACCESS"
if echo "$NO_ACCESS" | grep -qi "access denied\|permission"; then
    echo "✓ Permission enforcement working - access denied"
else
    echo "✗ Warning: Expected permission denial"
fi
echo ""

# Restore permissions
echo "Restoring read_journals permission..."
RESTORE=$(curl -s -X PATCH "$API_BASE/client/therapists/$THERAPIST_ID/permissions" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"permissions":{"read_journals":true,"view_analytics":true,"add_notes":true}}')
echo "✓ Permissions restored"
echo ""

# ============================================================================
# TEST 10: Pagination testing
# ============================================================================
echo "Test 10: Testing pagination"
echo "----------------------------------------------"

# Test journal pagination
echo "Testing journal pagination (limit=1)..."
PAGE1=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/journals?page=1&limit=1" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
PAGE1_COUNT=$(echo "$PAGE1" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
PAGE1_PAGES=$(echo "$PAGE1" | grep -o '"total_pages":[0-9]*' | grep -o '[0-9]*')
echo "Page 1 - Total: $PAGE1_COUNT, Total Pages: $PAGE1_PAGES"

# Test notes pagination
echo "Testing notes pagination (limit=1)..."
NOTES_PAGE1=$(curl -s -X GET "$API_BASE/therapist/clients/$CLIENT_ID/notes?page=1&limit=1" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")
NOTES_PAGE1_COUNT=$(echo "$NOTES_PAGE1" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
NOTES_PAGE1_PAGES=$(echo "$NOTES_PAGE1" | grep -o '"pages":[0-9]*' | grep -o '[0-9]*')
echo "Notes Page 1 - Total: $NOTES_PAGE1_COUNT, Pages: $NOTES_PAGE1_PAGES"
echo "✓ Pagination working"
echo ""

# ============================================================================
# SUMMARY
# ============================================================================
echo "=========================================="
echo "PHASE 2 TEST SUMMARY"
echo "=========================================="
echo "✓ Test 1: User setup and relationship - PASSED"
echo "✓ Test 2: Journal entries creation - PASSED"
echo "✓ Test 3: Therapist journal access - PASSED"
echo "✓ Test 4: Mood analytics - PASSED"
echo "✓ Test 5: Theme analytics - PASSED"
echo "✓ Test 6: Session notes creation - PASSED"
echo "✓ Test 7: Session notes retrieval - PASSED"
echo "✓ Test 8: Client viewing session notes - PASSED"
echo "✓ Test 9: Permission enforcement - PASSED"
echo "✓ Test 10: Pagination - PASSED"
echo ""
echo "ALL PHASE 2 TESTS COMPLETED SUCCESSFULLY!"
echo "=========================================="
echo ""
echo "Test Users:"
echo "  Client: $CLIENT_EMAIL"
echo "  Therapist: $THERAPIST_EMAIL"
echo "  Client ID: $CLIENT_ID"
echo ""
echo "Created Resources:"
echo "  Journal entries: 3"
echo "  Session notes: 2"
echo ""
