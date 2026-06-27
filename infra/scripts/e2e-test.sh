#!/usr/bin/env bash
set -euo pipefail

# E2E smoke test: starts postgres + redis + backend via docker compose,
# runs API tests, then tears everything down.
#
# Usage: ./infra/scripts/e2e-test.sh
# Run from repo root.

COMPOSE_FILE="infra/docker-compose.yml"
PROJECT="himaya-e2e"
BASE_URL="http://localhost:8000"
PASS=0
FAIL=0

cleanup() {
  echo "--- Tearing down ---"
  docker compose -f "$COMPOSE_FILE" -p "$PROJECT" down -v --remove-orphans 2>/dev/null || true
}
trap cleanup EXIT

assert_status() {
  local label="$1" expected="$2" actual="$3"
  if [ "$actual" -eq "$expected" ]; then
    echo "  ✓ $label (HTTP $actual)"
    PASS=$((PASS + 1))
  else
    echo "  ✗ $label — expected $expected, got $actual"
    FAIL=$((FAIL + 1))
  fi
}

assert_json() {
  local label="$1" field="$2" expected="$3" body="$4"
  local actual
  actual=$(echo "$body" | python3 -c "import sys,json; print(json.load(sys.stdin)$field)" 2>/dev/null || echo "__PARSE_ERROR__")
  if [ "$actual" = "$expected" ]; then
    echo "  ✓ $label ($field = $expected)"
    PASS=$((PASS + 1))
  else
    echo "  ✗ $label — $field expected '$expected', got '$actual'"
    FAIL=$((FAIL + 1))
  fi
}

echo "=== Himaya E2E Smoke Test ==="
echo "--- Starting services ---"
docker compose -f "$COMPOSE_FILE" -p "$PROJECT" up -d postgres redis backend

echo "--- Waiting for backend health (up to 90s) ---"
for i in $(seq 1 18); do
  if curl -sf "$BASE_URL/api/v1/health" > /dev/null 2>&1; then
    echo "  Backend ready after ~$((i * 5))s"
    break
  fi
  if [ "$i" -eq 18 ]; then
    echo "  ✗ Backend did not become healthy"
    docker compose -f "$COMPOSE_FILE" -p "$PROJECT" logs backend
    exit 1
  fi
  sleep 5
done

echo ""
echo "--- Test: Health endpoint ---"
status=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/v1/health")
assert_status "GET /api/v1/health" 200 "$status"

echo ""
echo "--- Test: Register user ---"
REGISTER_BODY=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email":"e2e@himaya.test","password":"E2eTestPass1234!","full_name":"E2E Tester","company_name":"E2E Corp"}')
REG_STATUS=$(echo "$REGISTER_BODY" | tail -1)
REG_JSON=$(echo "$REGISTER_BODY" | sed '$d')
assert_status "POST /auth/register" 200 "$REG_STATUS"
assert_json "register returns access_token" "['data']['token_type']" "bearer" "$REG_JSON"

ACCESS_TOKEN=$(echo "$REG_JSON" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])" 2>/dev/null || echo "")
AUTH="Authorization: Bearer $ACCESS_TOKEN"

echo ""
echo "--- Test: Get profile ---"
PROFILE_BODY=$(curl -s -w "\n%{http_code}" "$BASE_URL/api/v1/auth/profile" -H "$AUTH")
PROF_STATUS=$(echo "$PROFILE_BODY" | tail -1)
PROF_JSON=$(echo "$PROFILE_BODY" | sed '$d')
assert_status "GET /auth/profile" 200 "$PROF_STATUS"
assert_json "profile email" "['data']['email']" "e2e@himaya.test" "$PROF_JSON"

echo ""
echo "--- Test: Generate policy ---"
POLICY_BODY=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL/api/v1/policy/generate" \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"policy_type":"privacy","company_name":"E2E Corp","sector":"tech","data_categories":["email"]}')
POL_STATUS=$(echo "$POLICY_BODY" | tail -1)
POL_JSON=$(echo "$POLICY_BODY" | sed '$d')
assert_status "POST /policy/generate" 200 "$POL_STATUS"

echo ""
echo "--- Test: Dashboard stats ---"
DASH_BODY=$(curl -s -w "\n%{http_code}" "$BASE_URL/api/v1/dashboard/stats" -H "$AUTH")
DASH_STATUS=$(echo "$DASH_BODY" | tail -1)
assert_status "GET /dashboard/stats" 200 "$DASH_STATUS"

echo ""
echo "--- Test: ROPA create activity ---"
ROPA_BODY=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL/api/v1/ropa/activities" \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"name":"E2E Activity","purpose":"Testing","legal_basis":"Consent","retention_period":"1 year","data_categories":["email"],"recipients":[]}')
ROPA_STATUS=$(echo "$ROPA_BODY" | tail -1)
assert_status "POST /ropa/activities" 200 "$ROPA_STATUS"

echo ""
echo "--- Test: ROPA list activities ---"
LIST_BODY=$(curl -s -w "\n%{http_code}" "$BASE_URL/api/v1/ropa/activities" -H "$AUTH")
LIST_STATUS=$(echo "$LIST_BODY" | tail -1)
assert_status "GET /ropa/activities" 200 "$LIST_STATUS"

echo ""
echo "--- Test: Agent management - create ---"
AGENT_BODY=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL/api/v1/agents" \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"name":"e2e-test-agent"}')
AGENT_STATUS=$(echo "$AGENT_BODY" | tail -1)
assert_status "POST /agents (create)" 200 "$AGENT_STATUS"

echo ""
echo "--- Test: Agent management - list ---"
AGENTS_BODY=$(curl -s -w "\n%{http_code}" "$BASE_URL/api/v1/agents" -H "$AUTH")
AGENTS_STATUS=$(echo "$AGENTS_BODY" | tail -1)
assert_status "GET /agents (list)" 200 "$AGENTS_STATUS"

echo ""
echo "--- Test: Change password ---"
PWCH_BODY=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL/api/v1/auth/change-password" \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"current_password":"E2eTestPass1234!","new_password":"NewE2ePass5678!"}')
PWCH_STATUS=$(echo "$PWCH_BODY" | tail -1)
assert_status "POST /auth/change-password" 200 "$PWCH_STATUS"

echo ""
echo "--- Test: Security headers ---"
HEADERS=$(curl -sI "$BASE_URL/api/v1/health")
if echo "$HEADERS" | grep -qi "strict-transport-security"; then
  echo "  ✓ HSTS header present"
  PASS=$((PASS + 1))
else
  echo "  ✗ HSTS header missing"
  FAIL=$((FAIL + 1))
fi
if echo "$HEADERS" | grep -qi "x-content-type-options: nosniff"; then
  echo "  ✓ X-Content-Type-Options header present"
  PASS=$((PASS + 1))
else
  echo "  ✗ X-Content-Type-Options header missing"
  FAIL=$((FAIL + 1))
fi

echo ""
echo "--- Test: Unauthenticated access blocked ---"
UNAUTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/v1/auth/profile")
assert_status "GET /auth/profile without token → 401" 401 "$UNAUTH_STATUS"

echo ""
echo "--- Test: Rate limit on login ---"
for i in $(seq 1 5); do
  curl -s -o /dev/null -X POST "$BASE_URL/api/v1/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"email":"rate@limit.test","password":"doesnotmatter1"}'
done
RL_STATUS=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"rate@limit.test","password":"doesnotmatter1"}')
assert_status "Login rate limit (6th request) → 429" 429 "$RL_STATUS"

echo ""
echo "================================"
echo "Results: $PASS passed, $FAIL failed"
echo "================================"

[ "$FAIL" -eq 0 ]
