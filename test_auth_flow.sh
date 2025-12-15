#!/bin/bash

# Test authentication and render flow

echo "=== Step 1: Register user ==="
EMAIL="user_$(date +%s)@test.com"
REGISTER_RESP=$(curl -s -X POST http://localhost:8000/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"testpass123\",\"full_name\":\"Test User\"}")
echo "$REGISTER_RESP" | python3 -m json.tool
echo ""

echo "=== Step 2: Login to get token ==="
LOGIN_RESP=$(curl -s -X POST http://localhost:8000/v1/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"testpass123\"}")
echo "$LOGIN_RESP" | python3 -m json.tool

# Extract token
TOKEN=$(echo "$LOGIN_RESP" | python3 -c "import sys, json; print(json.load(sys.stdin).get('access_token', ''))" 2>/dev/null)
if [ -z "$TOKEN" ]; then
  echo "ERROR: Failed to extract token from login response"
  exit 1
fi
echo "Token extracted: ${TOKEN:0:20}..."
echo ""

echo "=== Step 3: Call /v1/auth/me with token ==="
ME_RESP=$(curl -s -X GET http://localhost:8000/v1/auth/me \
  -H "Authorization: Bearer $TOKEN")
echo "$ME_RESP" | python3 -m json.tool
echo ""

echo "=== Step 4: Call /v1/render with token ==="
RENDER_RESP=$(curl -s -X POST http://localhost:8000/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"template\":\"Hello {{name}}\",\"data\":{\"name\":\"World\"}}")
echo "$RENDER_RESP" | python3 -m json.tool
echo ""

echo "=== Step 5: Verify response ==="
if echo "$RENDER_RESP" | grep -q "document_id"; then
  echo "✅ SUCCESS: Render endpoint returned document_id"
else
  echo "❌ FAILED: No document_id in response"
  echo "Full response: $RENDER_RESP"
fi
