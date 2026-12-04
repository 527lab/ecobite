# 需求摘要（SPEC）

來源：動態網頁設計期末專題書「續食雷達（EcoBite）」。Demo 日 2026-12-18，目標 12/13 程式完成。

## 角色

| 角色 | 說明 |
|------|------|
| `consumer` | 消費者：瀏覽地圖與商品、預訂、取消、看訂單與憑證、個人成就 |
| `merchant` | 商家：管理自己店的商品（新增／修改／上下架）、核銷、看待取餐 |
| 訪客 | 未登入：可看地圖、商品、公開儀表板 |

消費者與商家使用同一套登入機制；後端依角色限制 API（RBAC）。商家只能操作自己店的資料。

## 資料表（核心欄位來自專題書 3.3；`*` 為實作補充欄位）

| 表 | 欄位 |
|----|------|
| `users` | id, email (unique), password_hash, role (`consumer`/`merchant`), total_co2_saved (kg CO₂e, 預設 0), *display_name, *created_at |
| `stores` | id, owner_id → users.id, name, address, lat, lng, *phone, *created_at（一個商家一間店） |
| `listings` | id, store_id → stores.id, title, discount_price, quantity, weight_kg（每份預估重量）, *pickup_start, *pickup_end（專題書的 pickup_time 以起訖兩欄實作）, *original_price, *category, *description, *is_active, *created_at |
| `orders` | id, user_id → users.id, listing_id → listings.id, quantity, status (`reserved`/`completed`/`cancelled`), verify_code (unique), created_at, *completed_at, *unit_price, *unit_original_price, *unit_weight_kg（下單當下快照，之後商品改價不影響統計） |

`category`：`bakery` 麵包烘焙、`bento` 便當正餐、`drink` 飲品、`snack` 點心小食、`blindbox` 惜食盲盒。

## 防超賣（必做）

下單時扣庫存必須是**單一原子條件式更新**，例如：

```sql
UPDATE listings SET quantity = quantity - :n WHERE id = :id AND is_active = 1 AND quantity >= :n
```

`rowcount == 0` 即售完／不足，回 409，且不建立訂單。庫存扣除與建立訂單在同一交易內。取消訂單時以原子更新加回庫存（僅限 `reserved` 狀態，且只能加回一次）。必須有並行下單測試（多執行緒同時搶 N 份，成功總數 ≤ N、庫存不為負）。

## 核銷碼與 QR Code

每筆訂單產生唯一 `verify_code`（8 碼，大寫英數，去除易混淆字元 0/O/1/I）。採「到店付款自取」：商家輸入核銷碼或在待取餐清單按鈕確認，訂單轉 `completed`。QR Code 由前端以 `verify_code` 當內容產生。

## 永續量化（只計 `completed` 訂單）

- 份數 = Σ quantity
- 拯救食物重量 kg = Σ quantity × unit_weight_kg
- 節省金額 NTD = Σ quantity × (unit_original_price − unit_price)
- 減碳量 kg CO₂e = 拯救食物重量 kg × **2.7**

減碳係數來源與假設（需在 README 與儀表板頁面標註）：Too Good To Go 官方公布每拯救一餐約減少 2.7 kg CO₂e，1 餐約 1 kg 食物（國外 2024 年生命週期評估），https://www.toogoodtogo.com/en-us/about-us/our-impact-calculation 。本專案假設台灣情境與其相近，直接採用 2.7 kg CO₂e / kg 食物。係數放在後端單一常數（`CO2E_PER_KG = 2.7`），不要散落各處。

## 地圖

Leaflet + OpenStreetMap（免金鑰）。標記店家並顯示剩餘份數；可依品項類別、價格區間篩選；下方清單依距離排序（Haversine，使用者位置取自瀏覽器定位，被拒絕時預設靜宜大學）。

## Seed Data

假資料，圍繞靜宜大學（台中沙鹿，約 24.226, 120.580），半徑約 1.5 km 內；約 8 間店（麵包、便當、飲料、點心）、約 20 筆商品（含盲盒、含已售完、含已下架各至少一筆）、2~3 個商家帳號、3 個消費者帳號、若干歷史已完成訂單（分布在近 7~10 日，讓儀表板趨勢圖有資料）。密碼為示範用（例如 `demo1234`），寫在 README 的示範帳號段。

## 畫面（Figma 5 個主線畫面）

1. 消費者｜地圖探索（地圖＋篩選＋依距離清單）
2. 消費者｜商品詳情與預訂（原價/折扣價、取餐時段、預估重量、選數量、預訂；到店付款）
3. 消費者｜訂單與取餐憑證（核銷碼＋QR、待取餐狀態、個人累計）
4. 商家｜即期品管理與核銷（上下架、庫存編輯、輸入核銷碼、待取餐清單）
5. 全站｜永續儀表板（累計份數/公斤/節省金額/減碳量、近 7 日趨勢、店家排行；Chart.js）

所有介面文字為繁體中文。
