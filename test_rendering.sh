#!/bin/bash

# Test multi-format rendering
BASE_URL="http://localhost:8000"

# Register user
echo "=== Registering test user ==="
REGISTER=$(curl -s -X POST $BASE_URL/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "renderer_test@test.com", "password": "testpass123"}')
echo "$REGISTER"

# Login
echo -e "\n=== Logging in ==="
LOGIN=$(curl -s -X POST $BASE_URL/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "renderer_test@test.com", "password": "testpass123"}')
echo "$LOGIN"

# Extract token
TOKEN=$(echo "$LOGIN" | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])" 2>/dev/null)
echo "Token: $TOKEN"

# Test HTML rendering
echo -e "\n=== Testing HTML Rendering ==="
HTML_RESPONSE=$(curl -s -X POST $BASE_URL/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"template": "<p>Hello <strong>{{name}}</strong>!</p>", "data": {"name": "World"}, "format": "html"}')
echo "$HTML_RESPONSE"

# Test DOCX rendering
echo -e "\n=== Testing DOCX Rendering ==="
DOCX_RESPONSE=$(curl -s -X POST $BASE_URL/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"template": "# Heading\n{{content}}\n- Bullet 1\n- Bullet 2", "data": {"content": "This is DOCX content"}, "format": "docx"}')
echo "$DOCX_RESPONSE"

# Test PDF rendering
echo -e "\n=== Testing PDF Rendering ==="
PDF_RESPONSE=$(curl -s -X POST $BASE_URL/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"template": "<h1>PDF Report</h1><p>Generated on {{date}}</p>", "data": {"date": "2025-12-06"}, "format": "pdf"}')
echo "$PDF_RESPONSE"

# Test unsupported format
echo -e "\n=== Testing Unsupported Format ==="
UNSUPPORTED=$(curl -s -X POST $BASE_URL/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"template": "test", "data": {}, "format": "pptx"}')
echo "$UNSUPPORTED"
