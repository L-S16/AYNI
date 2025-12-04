#!/bin/bash

# Test script for diagnosing demo-status endpoint authentication issue
# Story 3.2 - Manual Testing Support

echo "====================================="
echo "Demo Status Endpoint Diagnostic Test"
echo "====================================="
echo ""

# Step 1: Login to get a valid token
echo "Step 1: Logging in to get valid JWT token..."
LOGIN_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/login/access-token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=test@example.com&password=testpassword123")

echo "Login response: $LOGIN_RESPONSE"
echo ""

# Extract access token
ACCESS_TOKEN=$(echo $LOGIN_RESPONSE | grep -o '"access_token":"[^"]*"' | cut -d'"' -f4)

if [ -z "$ACCESS_TOKEN" ]; then
  echo "❌ ERROR: Failed to get access token from login."
  echo "Please make sure:"
  echo "  1. Backend is running (http://localhost:8000)"
  echo "  2. Test user exists with email: test@example.com, password: testpassword123"
  echo ""
  echo "To create a test user, run:"
  echo "  cd backend && uv run python -m app.scripts.create_test_user"
  exit 1
fi

echo "✅ Successfully obtained access token: ${ACCESS_TOKEN:0:20}..."
echo ""

# Step 2: Test demo-status endpoint with valid token
echo "Step 2: Testing /demo/demo-status endpoint with JWT token..."
DEMO_STATUS_RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" \
  -X GET "http://localhost:8000/api/v1/demo/demo-status" \
  -H "Authorization: Bearer $ACCESS_TOKEN")

HTTP_STATUS=$(echo "$DEMO_STATUS_RESPONSE" | grep "HTTP_STATUS" | cut -d':' -f2)
RESPONSE_BODY=$(echo "$DEMO_STATUS_RESPONSE" | grep -v "HTTP_STATUS")

echo "HTTP Status: $HTTP_STATUS"
echo "Response: $RESPONSE_BODY"
echo ""

# Step 3: Analyze results
if [ "$HTTP_STATUS" = "200" ]; then
  echo "✅ SUCCESS: Demo status endpoint is working correctly!"
  echo ""
  echo "Frontend should work if:"
  echo "  1. Access token is stored in localStorage after login"
  echo "  2. Axios client is attaching 'Authorization: Bearer <token>' header"
  echo ""
  echo "To debug frontend:"
  echo "  1. Open browser DevTools → Application → Local Storage"
  echo "  2. Check if 'access_token' key exists with a value"
  echo "  3. Open Network tab and check if Authorization header is sent"
elif [ "$HTTP_STATUS" = "403" ]; then
  echo "❌ ERROR: 403 Forbidden - Token validation failed"
  echo ""
  echo "This could mean:"
  echo "  1. JWT_SECRET mismatch between token creation and validation"
  echo "  2. Token is expired"
  echo "  3. Token signature is invalid"
elif [ "$HTTP_STATUS" = "500" ]; then
  echo "❌ ERROR: 500 Internal Server Error"
  echo ""
  echo "Backend is crashing. Check logs for details."
else
  echo "❌ ERROR: Unexpected HTTP status: $HTTP_STATUS"
fi

echo ""
echo "====================================="
