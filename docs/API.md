# API 合約

前後端共同遵守，是並行開發的依據。後端實作時嚴格照此；前端可先照此做 mock。要改合約就在同一個 PR 改本文件並在 PR 說明寫明。

## 通則

- Base URL：`/api`，JSON（`Content-Type: application/json`），時間用 ISO 8601（UTC，結尾 `Z`）。
- 認證：`Authorization: Bearer <JWT>`（HS256，效期 24 小時；密鑰來自環境變數 `JWT_SECRET`，開發預設值只在 dev 模式可用）。
- 錯誤格式（HTTP 狀態碼 + body）：`{"error": {"code": "<snake_case>", "message": "<繁體中文訊息>"}}`
  - 400 `validation_error`、401 `unauthorized`、403 `forbidden`、404 `not_found`、409 `conflict`／`sold_out`
- 金額為整數 NTD；重量為 kg（浮點，小數 2 位）；座標為 WGS84。
- CORS：開發時允許 Vite dev server（`http://localhost:5173`）。前端以 Vite proxy 把 `/api` 轉到 Flask（預設 `http://localhost:5000`）。

## 物件

```jsonc
// User
{"id": 1, "email": "a@b.c", "role": "consumer", "display_name": "小明", "total_co2_saved": 3.4}

// Store
{"id": 1, "name": "晨光麵包坊", "address": "台中市沙鹿區…", "lat": 24.2262, "lng": 120.5801, "phone": "04-0000-0000"}

// Listing（公開查詢用，含店家與距離）
{
  "id": 7, "title": "當日鮮奶吐司", "description": "…", "category": "bakery",
  "original_price": 80, "discount_price": 40, "quantity": 3, "weight_kg": 0.4,
  "pickup_start": "2026-12-04T10:30:00Z", "pickup_end": "2026-12-04T12:00:00Z",
  "is_active": true,
  "store": { /* Store */ },
  "distance_km": 0.42          // 只有查詢帶 lat/lng 時才有
}

// Order
{
  "id": 12, "status": "reserved", "quantity": 2, "verify_code": "K7M2QX9A",
  "created_at": "…", "completed_at": null,
  "unit_price": 40, "unit_original_price": 80, "unit_weight_kg": 0.4,
  "listing": { /* Listing 精簡：id,title,category,store */ },
  "user": { "id": 3, "display_name": "小明" }   // 只在商家端回傳
}
```

## 認證

| 方法 路徑 | 權限 | 請求 | 回應 |
|-----------|------|------|------|
| `POST /api/auth/register` | 公開 | `{email, password(>=8), role: "consumer"\|"merchant", display_name?, store?: {name, address, lat, lng, phone?}}`；role=merchant 時 `store` 必填，並同時建立店家 | 201 `{token, user}` |
| `POST /api/auth/login` | 公開 | `{email, password}` | 200 `{token, user}`；失敗 401 |
| `GET /api/auth/me` | 登入 | — | 200 `{user, store?}`（merchant 帶自己的 store） |

email 重複回 409 `conflict`。密碼以 werkzeug 雜湊，不得明文儲存或回傳。

## 公開查詢

| 方法 路徑 | 說明 |
|-----------|------|
| `GET /api/listings` | 查詢 query：`lat`, `lng`（有帶才算距離）、`category`（可重複或逗號分隔）、`min_price`, `max_price`（以 discount_price）、`only_available`（預設 `1`：只回 `is_active` 且 `quantity>0` 且 `pickup_end` 未過）、`radius_km`（選填）、`sort`（`distance` 預設，無座標時退回 `pickup_end` 升冪；或 `price`）、`limit`（預設 50，最大 100）。`lat`／`lng` 須同時提供；`category` 不在類別清單內、數值參數格式錯誤回 400 `validation_error`。公開查詢一律不含 `is_active=false` 的商品（`only_available=0` 仍會看到售完或已過取餐時段者）。回 `{"items": [Listing], "total": n}`（`total` 為套用篩選後、`limit` 之前的筆數） |
| `GET /api/listings/<id>` | 單筆（包含已售完/下架也能看，但 `is_active=false` 對非該店店主回 404）。回 Listing |
| `GET /api/stores` | 所有店家，每間附 `available_portions`（目前可預訂總份數）與 `listing_count`（目前可預訂的商品數；「可預訂」定義同 `only_available`）。回 `{"items": [Store+…]}` |
| `GET /api/categories` | 回 `{"items": [{"key":"bakery","label":"麵包烘焙"}, …]}` |
| `GET /api/chain-stores` | 附近 7-ELEVEN（i珍食）與全家（友善食光）門市及**目前**的即期折扣狀態（Asia/Taipei 時間計算）。query：`lat`, `lng`（須同時提供，有帶才算距離並依距離排序）、`radius_km`（選填，> 0）、`chain`（`seven`／`family`）、`limit`（選填）。每筆：`{"id","chain","chain_name","program","name","address","lat","lng","distance_km","deal":{"status":"active"\|"not_yet","label":"折扣中"\|"未到時間","discount":"65折","until":"17:00"\|null,"starts_at":"19:00"\|null},"app":{"name","hint","path","url"},"map_url"}`（`app`：官方 App 導流——即時品項與份數只在官方 App 內，兩家皆無公開 API；`map_url`：Google 地圖導航連結）；另回 `chains`（各品牌時段規則、來源與官方 App 導流 `app`，格式同上）、`now`（台北時間 HH:MM）、`attribution`、`note`。門市位置取自 OpenStreetMap（ODbL），存在 `backend/app/data/chain_stores.json`；這些門市**不可預訂、不計入永續統計**。參數錯誤回 400 `validation_error` |

## 消費者（role=consumer）

| 方法 路徑 | 說明 |
|-----------|------|
| `POST /api/orders` | `{listing_id, quantity}`（1 <= quantity <= 5）。原子扣庫存並建立 `reserved` 訂單、產生 `verify_code`。成功 201 回 Order；庫存不足／下架／已過取餐時段 409 `sold_out`；`listing_id`／`quantity` 格式或範圍錯誤 400 `validation_error`；不存在 404 |
| `GET /api/orders/mine` | 自己的訂單（新到舊），query `status` 可篩。回 `{"items": [Order]}` |
| `POST /api/orders/<id>/cancel` | 只能取消自己的 `reserved` 訂單；原子加回庫存。回 Order（status=cancelled）；非 reserved 409 `conflict`；別人的訂單 404 |
| `GET /api/stats/me` | 個人成就：`{"meals": n, "weight_kg": x, "saved_ntd": n, "co2e_kg": x, "orders_completed": n, "orders_reserved": n}`（只算 completed） |

## 商家（role=merchant，只能操作自己店）

| 方法 路徑 | 說明 |
|-----------|------|
| `GET /api/merchant/store` / `PUT /api/merchant/store` | 讀／改自己的店（name, address, lat, lng, phone） |
| `GET /api/merchant/listings` | 自己店全部商品（含下架、售完），回 `{"items":[Listing]}` |
| `POST /api/merchant/listings` | `{title, description?, category, original_price, discount_price, quantity, weight_kg, pickup_start, pickup_end}`；驗證：`0 < discount_price < original_price`、`quantity >= 0`、`weight_kg > 0`、`pickup_end > pickup_start`。回 201 Listing |
| `PATCH /api/merchant/listings/<id>` | 部分更新同上欄位，另可改 `is_active`（上下架）。回 Listing；別人的商品 404 |
| `DELETE /api/merchant/listings/<id>` | 軟刪除（`is_active=false`）；已有訂單的商品不實際刪除。回 204 |
| `GET /api/merchant/orders` | 自己店的訂單，query `status`（預設 `reserved` 即待取餐）。回 `{"items":[Order 含 user]}`，依 created_at 升冪 |
| `POST /api/merchant/orders/verify` | `{verify_code}`（不分大小寫、去空白）。找到自己店的 `reserved` 訂單 → 轉 `completed`、寫 `completed_at`、累加該消費者 `total_co2_saved`。回 Order；碼不存在或不是自己店 404；已完成/已取消 409 `conflict`；`verify_code` 缺漏或非字串 400 `validation_error`。回傳的 Order 含 `user` |
| `POST /api/merchant/orders/<id>/complete` | 以按鈕完成取餐，行為同上 |

## 公開統計（儀表板）

| 方法 路徑 | 回應 |
|-----------|------|
| `GET /api/stats/overview` | `{"meals": n, "weight_kg": x, "saved_ntd": n, "co2e_kg": x, "stores": n, "factor": {"co2e_per_kg": 2.7, "source": "Too Good To Go …", "source_url": "https://www.toogoodtogo.com/en-us/about-us/our-impact-calculation", "assumption": "1 餐約 1 kg 食物；採國外 2024 年生命週期評估，假設台灣情境相近"}}` |
| `GET /api/stats/trend?days=7` | 近 N 日（含今天，預設 7，沒資料的日子補 0，日期以 Asia/Taipei 為界）：`{"items":[{"date":"2026-12-04","meals":n,"weight_kg":x,"co2e_kg":x}]}` |
| `GET /api/stats/stores-ranking?limit=10` | 店家惜食排行（依 completed 份數降冪）：`{"items":[{"store":{id,name},"meals":n,"weight_kg":x,"co2e_kg":x}]}` |

統計一律只計 `completed` 訂單，使用訂單上的快照欄位（unit_*）。減碳係數為後端常數 `CO2E_PER_KG = 2.7`。

## 健康檢查

`GET /api/health` → `{"status": "ok"}`
