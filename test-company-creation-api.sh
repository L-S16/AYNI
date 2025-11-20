#!/bin/bash
# Script to test company creation API and token response

set -e

API_URL="${API_URL:-http://localhost:8000/api/v1}"
EMAIL="khujta@gmail.com"
PASSWORD="password.123"

echo "=== Testing Company Creation API ==="
echo ""

# Step 1: Login to get access token
echo "Step 1: Logging in..."
LOGIN_RESPONSE=$(curl -s -X POST "$API_URL/login/access-token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=$EMAIL&password=$PASSWORD")

ACCESS_TOKEN=$(echo "$LOGIN_RESPONSE" | jq -r '.access_token')

if [ "$ACCESS_TOKEN" == "null" ] || [ -z "$ACCESS_TOKEN" ]; then
  echo "❌ Login failed!"
  echo "Response: $LOGIN_RESPONSE"
  exit 1
fi

echo "✅ Login successful (token length: ${#ACCESS_TOKEN})"
echo ""

# Step 2: Create company
echo "Step 2: Creating company..."
COMPANY_DATA='{
  "name": "API Test Company",
  "country": "CL",
  "identifier": "12.345.678-5",
  "industry": "Restaurant",
  "timezone": "America/Santiago"
}'

COMPANY_RESPONSE=$(curl -s -X POST "$API_URL/companies" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -d "$COMPANY_DATA")

echo "Company Creation Response:"
echo "$COMPANY_RESPONSE" | jq '.'
echo ""

# Check if tokens are in response
HAS_ACCESS_TOKEN=$(echo "$COMPANY_RESPONSE" | jq -r 'has("access_token")')
HAS_REFRESH_TOKEN=$(echo "$COMPANY_RESPONSE" | jq -r 'has("refresh_token")')

echo "=== Token Check ==="
echo "Has access_token: $HAS_ACCESS_TOKEN"
echo "Has refresh_token: $HAS_REFRESH_TOKEN"

if [ "$HAS_ACCESS_TOKEN" == "true" ] && [ "$HAS_REFRESH_TOKEN" == "true" ]; then
  NEW_ACCESS_TOKEN=$(echo "$COMPANY_RESPONSE" | jq -r '.access_token')
  NEW_REFRESH_TOKEN=$(echo "$COMPANY_RESPONSE" | jq -r '.refresh_token')

  echo "✅ Tokens are present in response!"
  echo "  - Access token length: ${#NEW_ACCESS_TOKEN}"
  echo "  - Refresh token length: ${#NEW_REFRESH_TOKEN}"
  echo "  - Access token sample: ${NEW_ACCESS_TOKEN:0:50}..."
else
  echo "❌ Tokens are MISSING from response!"
  exit 1
fi
