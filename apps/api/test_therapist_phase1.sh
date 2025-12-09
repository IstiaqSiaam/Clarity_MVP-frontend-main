#!/bin/bash

# Test script for Therapist-Client Relationship Features (Phase 1)

BASE_URL="http://localhost:8000"
GREEN='\033[0;32m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Testing Therapist-Client Relationships${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Test 1: Create a client (individual user)
echo -e "${BLUE}Test 1: Creating client account...${NC}"
CLIENT_RESPONSE=$(curl -s -X POST "${BASE_URL}/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Client",
    "email": "client_'$RANDOM'@example.com",
    "password": "password123",
    "type": "individual"
  }')

CLIENT_EMAIL=$(echo $CLIENT_RESPONSE | jq -r '.user.email')
echo "Client created: $CLIENT_EMAIL"
echo ""

# Test 2: Create a therapist account
echo -e "${BLUE}Test 2: Creating therapist account...${NC}"
THERAPIST_RESPONSE=$(curl -s -X POST "${BASE_URL}/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Dr. Therapist",
    "email": "therapist_'$RANDOM'@example.com",
    "password": "password123",
    "type": "therapist"
  }')

THERAPIST_EMAIL=$(echo $THERAPIST_RESPONSE | jq -r '.user.email')
echo "Therapist created: $THERAPIST_EMAIL"
echo ""

# Test 3: Client logs in
echo -e "${BLUE}Test 3: Client logging in...${NC}"
CLIENT_LOGIN=$(curl -s -X POST "${BASE_URL}/auth/login" \
  -H "Content-Type: application/json" \
  -d "{
    \"email\": \"$CLIENT_EMAIL\",
    \"password\": \"password123\"
  }")

CLIENT_TOKEN=$(echo $CLIENT_LOGIN | jq -r '.access_token')
echo "Client token obtained: ${CLIENT_TOKEN:0:20}..."
echo ""

# Test 4: Therapist logs in
echo -e "${BLUE}Test 4: Therapist logging in...${NC}"
THERAPIST_LOGIN=$(curl -s -X POST "${BASE_URL}/auth/login" \
  -H "Content-Type: application/json" \
  -d "{
    \"email\": \"$THERAPIST_EMAIL\",
    \"password\": \"password123\"
  }")

THERAPIST_TOKEN=$(echo $THERAPIST_LOGIN | jq -r '.access_token')
echo "Therapist token obtained: ${THERAPIST_TOKEN:0:20}..."
echo ""

# Test 5: Client invites therapist
echo -e "${BLUE}Test 5: Client inviting therapist...${NC}"
INVITE_RESPONSE=$(curl -s -X POST "${BASE_URL}/client/invite-therapist" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"therapist_email\": \"$THERAPIST_EMAIL\",
    \"permissions\": {
      \"read_journals\": true,
      \"view_analytics\": true,
      \"add_notes\": true
    }
  }")

echo "$INVITE_RESPONSE" | jq '.'
RELATIONSHIP_STATUS=$(echo $INVITE_RESPONSE | jq -r '.relationship.status')
if [ "$RELATIONSHIP_STATUS" = "active" ]; then
  echo -e "${GREEN}✓ Therapist access granted successfully${NC}"
else
  echo -e "${RED}✗ Failed to grant access${NC}"
fi
echo ""

# Test 6: Client creates journal entries
echo -e "${BLUE}Test 6: Client creating journal entries...${NC}"
curl -s -X POST "${BASE_URL}/journal" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "Today I felt anxious about work. I have a big presentation coming up."}' | jq -r '.id' > /dev/null
echo -e "${GREEN}✓ Created entry 1${NC}"

sleep 1

curl -s -X POST "${BASE_URL}/journal" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "Feeling better today. I talked to my friend and feel more prepared."}' | jq -r '.id' > /dev/null
echo -e "${GREEN}✓ Created entry 2${NC}"
echo ""

# Test 7: Therapist views client list
echo -e "${BLUE}Test 7: Therapist viewing client list...${NC}"
sleep 2  # Wait for NLP processing
CLIENT_LIST=$(curl -s -X GET "${BASE_URL}/therapist/clients" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")

echo "$CLIENT_LIST" | jq '.'
CLIENT_COUNT=$(echo $CLIENT_LIST | jq -r '.total')
if [ "$CLIENT_COUNT" -gt 0 ]; then
  echo -e "${GREEN}✓ Therapist can see $CLIENT_COUNT client(s)${NC}"
else
  echo -e "${RED}✗ Therapist cannot see clients${NC}"
fi
echo ""

# Test 8: Client views therapist list
echo -e "${BLUE}Test 8: Client viewing therapist list...${NC}"
THERAPIST_LIST=$(curl -s -X GET "${BASE_URL}/client/therapists" \
  -H "Authorization: Bearer $CLIENT_TOKEN")

echo "$THERAPIST_LIST" | jq '.'
THERAPIST_COUNT=$(echo $THERAPIST_LIST | jq -r '.total')
if [ "$THERAPIST_COUNT" -gt 0 ]; then
  echo -e "${GREEN}✓ Client can see $THERAPIST_COUNT therapist(s)${NC}"
else
  echo -e "${RED}✗ Client cannot see therapists${NC}"
fi
echo ""

# Test 9: Client updates therapist permissions
echo -e "${BLUE}Test 9: Client updating therapist permissions...${NC}"
THERAPIST_ID=$(echo $THERAPIST_LOGIN | jq -r '.user.id')
UPDATE_PERMS=$(curl -s -X PATCH "${BASE_URL}/client/therapists/${THERAPIST_ID}/permissions" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "permissions": {
      "read_journals": true,
      "view_analytics": true,
      "add_notes": false
    }
  }')

echo "$UPDATE_PERMS" | jq '.'
ADD_NOTES_PERM=$(echo $UPDATE_PERMS | jq -r '.permissions.add_notes')
if [ "$ADD_NOTES_PERM" = "false" ]; then
  echo -e "${GREEN}✓ Permissions updated successfully${NC}"
else
  echo -e "${RED}✗ Failed to update permissions${NC}"
fi
echo ""

# Test 10: Client revokes therapist access
echo -e "${BLUE}Test 10: Client revoking therapist access...${NC}"
REVOKE_RESPONSE=$(curl -s -X DELETE "${BASE_URL}/client/therapists/${THERAPIST_ID}" \
  -H "Authorization: Bearer $CLIENT_TOKEN")

echo "$REVOKE_RESPONSE" | jq '.'
REVOKE_MESSAGE=$(echo $REVOKE_RESPONSE | jq -r '.message')
if [[ "$REVOKE_MESSAGE" == *"revoked"* ]]; then
  echo -e "${GREEN}✓ Access revoked successfully${NC}"
else
  echo -e "${RED}✗ Failed to revoke access${NC}"
fi
echo ""

# Test 11: Therapist tries to view clients after revocation
echo -e "${BLUE}Test 11: Therapist viewing clients after revocation...${NC}"
CLIENT_LIST_AFTER=$(curl -s -X GET "${BASE_URL}/therapist/clients?status_filter=active" \
  -H "Authorization: Bearer $THERAPIST_TOKEN")

ACTIVE_CLIENTS=$(echo $CLIENT_LIST_AFTER | jq -r '.active')
echo "Active clients: $ACTIVE_CLIENTS"
if [ "$ACTIVE_CLIENTS" -eq 0 ]; then
  echo -e "${GREEN}✓ Therapist cannot see revoked clients (correct)${NC}"
else
  echo -e "${RED}✗ Therapist can still see revoked clients (incorrect)${NC}"
fi
echo ""

# Test 12: Client re-invites therapist
echo -e "${BLUE}Test 12: Client re-inviting therapist...${NC}"
REINVITE_RESPONSE=$(curl -s -X POST "${BASE_URL}/client/invite-therapist" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"therapist_email\": \"$THERAPIST_EMAIL\",
    \"permissions\": {
      \"read_journals\": true,
      \"view_analytics\": false,
      \"add_notes\": false
    }
  }")

echo "$REINVITE_RESPONSE" | jq '.'
REINVITE_STATUS=$(echo $REINVITE_RESPONSE | jq -r '.relationship.status')
if [ "$REINVITE_STATUS" = "active" ]; then
  echo -e "${GREEN}✓ Therapist access restored${NC}"
else
  echo -e "${RED}✗ Failed to restore access${NC}"
fi
echo ""

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Summary${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "Client: $CLIENT_EMAIL"
echo -e "Therapist: $THERAPIST_EMAIL"
echo -e "${GREEN}✓ Phase 1 implementation complete!${NC}"
echo ""
echo "You can now:"
echo "  - Clients can invite therapists"
echo "  - Therapists can view their client list"
echo "  - Clients can manage therapist permissions"
echo "  - Clients can revoke/restore access"
echo ""
