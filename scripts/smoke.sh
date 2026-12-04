#!/usr/bin/env bash
# Demo 主線冒煙測試：啟動後端（暫時 SQLite + seed）→ 用 curl 走
# 健康檢查 → 查詢 → 登入 → 預訂 → 核銷 → overview，任何一步非預期就以非零碼結束。
# 結束時（含失敗）一律清理背景行程與暫存資料庫。
#
# 用法：bash scripts/smoke.sh
# 環境變數：PYTHON（預設 python3，需已安裝 backend/requirements.txt）、SMOKE_PORT（預設 5057）
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
PORT="${SMOKE_PORT:-5057}"
BASE="http://127.0.0.1:${PORT}/api"
TMP="$(mktemp -d)"
SERVER_PID=""

cleanup() {
  local code=$?
  if [ -n "$SERVER_PID" ] && kill -0 "$SERVER_PID" 2>/dev/null; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  if [ "$code" -ne 0 ] && [ -f "$TMP/server.log" ]; then
    echo "--- 後端日誌（最後 30 行）---" >&2
    tail -n 30 "$TMP/server.log" >&2 || true
  fi
  rm -rf "$TMP"
  exit "$code"
}
trap cleanup EXIT

fail() {
  echo "✗ 冒煙測試失敗：$*" >&2
  exit 1
}
ok() { echo "✓ $*"; }

# 呼叫 API：把 body 寫到 $TMP/body.json，回傳 HTTP 狀態碼
# 用法：call METHOD PATH [JSON_BODY] [TOKEN]
call() {
  local method="$1" path="$2" data="${3:-}" token="${4:-}"
  local args=(-sS -o "$TMP/body.json" -w '%{http_code}' -X "$method" "$BASE$path")
  [ -n "$data" ] && args+=(-H 'Content-Type: application/json' -d "$data")
  [ -n "$token" ] && args+=(-H "Authorization: Bearer $token")
  curl "${args[@]}"
}

# 從 $TMP/body.json 取值：jget 'items.0.id'（用 python 解析，不依賴 jq）
jget() {
  "$PYTHON" -I - "$TMP/body.json" "$1" <<'PY'
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8"))
for part in sys.argv[2].split("."):
    value = value[int(part)] if isinstance(value, list) else value[part]
print(value)
PY
}

# 斷言 HTTP 狀態碼：expect 描述 實際 預期
expect_status() {
  [ "$2" = "$3" ] || fail "$1：預期 HTTP $3，實際 $2（$(cat "$TMP/body.json" 2>/dev/null)）"
}

# 找出 listings 查詢結果中指定標題的商品 id 與庫存
pick_listing() {
  "$PYTHON" -I - "$TMP/body.json" "$1" <<'PY'
import json, sys
items = json.load(open(sys.argv[1], encoding="utf-8"))["items"]
match = [i for i in items if i["title"] == sys.argv[2]]
if not match:
    sys.exit(1)
print(match[0]["id"], match[0]["quantity"])
PY
}

# 1. 啟動後端（暫時 SQLite；JWT 密鑰為每次隨機產生的拋棄式值）
export DATABASE_URL="sqlite:///$TMP/smoke.db"
export JWT_SECRET="smoke-$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')"
export APP_ENV=production
cd "$ROOT/backend"
"$PYTHON" -m flask --app wsgi seed --reset >"$TMP/seed.log" 2>&1 || {
  cat "$TMP/seed.log" >&2
  fail "seed 失敗"
}
ok "seed 完成"
"$PYTHON" -m flask --app wsgi run --host 127.0.0.1 --port "$PORT" >"$TMP/server.log" 2>&1 &
SERVER_PID=$!

for _ in $(seq 1 50); do
  if curl -sf "$BASE/health" -o /dev/null 2>&1; then break; fi
  kill -0 "$SERVER_PID" 2>/dev/null || fail "後端啟動後立刻結束"
  sleep 0.2
done

# 2. 健康檢查
status=$(call GET /health)
expect_status "健康檢查" "$status" 200
[ "$(jget status)" = "ok" ] || fail "健康檢查回應不是 ok"
ok "健康檢查"

# 3. 查詢商品（帶座標，應有多間店）
status=$(call GET "/listings?lat=24.226&lng=120.580")
expect_status "查詢商品" "$status" 200
read -r LISTING_ID STOCK_BEFORE < <(pick_listing "當日鮮奶吐司") || fail "查不到「當日鮮奶吐司」"
ok "查詢商品（商品 #$LISTING_ID，庫存 $STOCK_BEFORE）"

# 4. 儀表板「之前」
status=$(call GET /stats/overview)
expect_status "overview（之前）" "$status" 200
MEALS_BEFORE=$(jget meals)

# 5. 消費者登入並預訂 2 份
status=$(call POST /auth/login '{"email":"consumer1@example.com","password":"demo1234"}')
expect_status "消費者登入" "$status" 200
CONSUMER_TOKEN=$(jget token)
ok "消費者登入"

status=$(call POST /orders "{\"listing_id\":$LISTING_ID,\"quantity\":2}" "$CONSUMER_TOKEN")
expect_status "預訂" "$status" 201
CODE=$(jget verify_code)
[ "${#CODE}" -eq 8 ] || fail "核銷碼長度不是 8：$CODE"
status=$(call GET "/listings/$LISTING_ID")
expect_status "預訂後查商品" "$status" 200
[ "$(jget quantity)" -eq $((STOCK_BEFORE - 2)) ] || fail "預訂後庫存沒有減 2"
ok "預訂（庫存 $STOCK_BEFORE → $((STOCK_BEFORE - 2))）"

# 6. 商家登入、看到待取餐、核銷
status=$(call POST /auth/login '{"email":"merchant1@example.com","password":"demo1234"}')
expect_status "商家登入" "$status" 200
MERCHANT_TOKEN=$(jget token)
status=$(call GET /merchant/orders "" "$MERCHANT_TOKEN")
expect_status "待取餐清單" "$status" 200
grep -q "$CODE" "$TMP/body.json" || fail "待取餐清單沒有核銷碼 $CODE"
status=$(call POST /merchant/orders/verify "{\"verify_code\":\"$CODE\"}" "$MERCHANT_TOKEN")
expect_status "核銷" "$status" 200
[ "$(jget status)" = "completed" ] || fail "核銷後狀態不是 completed"
ok "商家核銷"

# 7. 同一核銷碼再核銷應為 409
status=$(call POST /merchant/orders/verify "{\"verify_code\":\"$CODE\"}" "$MERCHANT_TOKEN")
expect_status "重複核銷" "$status" 409
ok "重複核銷被拒（409）"

# 8. overview 份數 +2
status=$(call GET /stats/overview)
expect_status "overview（之後）" "$status" 200
MEALS_AFTER=$(jget meals)
[ "$MEALS_AFTER" -eq $((MEALS_BEFORE + 2)) ] || fail "overview 份數應增加 2（$MEALS_BEFORE → $MEALS_AFTER）"
ok "overview 份數 $MEALS_BEFORE → $MEALS_AFTER"

echo "冒煙測試全部通過 ✓"
