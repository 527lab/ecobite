# 續食雷達（EcoBite）

在地即期品與剩食媒合平台——讓店家把當天賣不完的好食物，以折扣價提供給附近的人，到店付款自取。
動態網頁設計期末專題，團隊：**惜食先鋒隊**（靜宜大學）。Demo 日：2026-12-18。

**線上 Demo**：<https://ecobite-web-3a43.onrender.com>（後端為 Render 免費方案，閒置約 15 分鐘後休眠，第一次開啟需 30–60 秒喚醒；示範帳號見[下方](#示範帳號)）

## 目錄

1. [專案簡介與功能](#專案簡介與功能)
2. [系統架構](#系統架構)
3. [技術選型](#技術選型)
4. [環境需求與安裝啟動](#環境需求與安裝啟動)
5. [示範帳號](#示範帳號)
6. [測試與 CI](#測試與-ci)
7. [專案結構](#專案結構)
8. [API 說明](#api-說明)
9. [防超賣設計](#防超賣設計)
10. [永續換算與減碳係數](#永續換算與減碳係數)
11. [部署](#部署)
12. [交件打包（SourceCode.zip）](#交件打包sourcecodezip)
13. [團隊與分工](#團隊與分工)
14. [SDGs 對應](#sdgs-對應)
15. [已知限制與未來展望](#已知限制與未來展望)

## 專案簡介與功能

- **消費者**：在地圖上探索附近的即期品與剩餘份數（可依類別、價格篩選，清單依距離排序）、預訂、取消、取得核銷碼與 QR Code、**到店付款自取**、查看個人永續成就。
- **商家**：新增／修改／上下架即期品、管理庫存、輸入核銷碼（或在待取餐清單按鈕）完成取餐、查看待取餐清單、編輯店家資料。
- **附近超商即期時段**：地圖與清單顯示靜宜大學周邊約 3 公里的真實 7-ELEVEN、全家門市（位置取自 OpenStreetMap），並依台北時間標示「折扣中（幾折、到幾點）」或「未到時間（幾點開始）」。時段採媒體整理的常見時段（7-ELEVEN i珍食 10:00–17:00、20:00–03:00 65 折，19:00–20:00 8 折；全家友善食光 10:00–24:00 7 折），實際品項與折扣以門市為準，不可於本平台預訂。兩家超商皆未公開庫存 API，因此每間門市提供「前往官方 App（全家 App 地圖趣／OPEN POINT i珍食）查看即時品項與份數」與 Google 地圖導航連結。
- **訪客**：不登入即可看地圖、商品與公開的**永續儀表板**（累計份數、公斤數、節省金額、減碳量 kg CO₂e、近 7 日趨勢、店家排行）。
- 角色與權限（RBAC）：`consumer`、`merchant`，商家只能操作自己店的資料。
- 所有介面文字為繁體中文；本專案**不做線上付款**。

## 系統架構

```mermaid
flowchart LR
    U[使用者瀏覽器<br/>Vue 3 SPA] -- "HTTPS /api (JSON + JWT)" --> B[Flask API<br/>gunicorn wsgi:app]
    U -. "OpenStreetMap 圖磚" .-> OSM[(OpenStreetMap)]
    B -- SQLAlchemy --> D[(SQLite 本機<br/>PostgreSQL 正式)]
```

```text
frontend (Vue 3 + Vite)           backend (Flask)
 views ─ stores ─ api/client.js ──► routes ─► services ─► models ─► DB
                  │                  │ auth/RBAC   │ 原子扣庫存      users / stores /
                  └ VITE_USE_MOCK=1  └ 統一錯誤格式 └ 永續統計        listings / orders
                    改走記憶體假後端
```

- 前後端以 [docs/API.md](docs/API.md) 為合約，彼此獨立開發；前端有 **Mock 模式**，沒有後端也能展示完整流程。
- 本機開發：Vite dev server（5173）把 `/api` 代理到 Flask（5000）。
- 正式環境：前端靜態檔放 Vercel（或 Docker 內的 nginx），以 `VITE_API_BASE` 指向後端網址；後端放 Render（或 Docker），資料庫用 PostgreSQL。

## 技術選型

| 層 | 選擇 | 理由 |
|----|------|------|
| 後端 | Python 3.11+ Flask、Flask-SQLAlchemy、PyJWT、Flask-CORS、gunicorn | 輕量、與專題書一致；gunicorn 為正式環境 WSGI 伺服器 |
| 資料庫 | 本機 SQLite；正式 PostgreSQL（`psycopg2-binary`） | SQLite 零設定，評審 clone 後即可跑；專題書規劃 Supabase PostgreSQL。`psycopg2-binary` 附預編譯 wheel，容器內不必安裝 libpq 開發套件 |
| 認證 | JWT（HS256，24 小時）＋ werkzeug 密碼雜湊 | 前後端分離，無狀態 |
| 前端 | Vue 3 + Vite + Pinia + Vue Router + Tailwind CSS 4 | 單頁應用、開發體驗快 |
| 地圖／圖表／QR | Leaflet（OpenStreetMap，免金鑰）、Chart.js、qrcode | 免申請 API 金鑰 |
| 測試 | 後端 pytest（含並行搶購測試）、前端 Vitest；ruff／ESLint 檢查 | |
| 部署 | Docker、docker-compose、Render（後端）、Vercel（前端） | 見[部署](#部署) |

## 環境需求與安裝啟動

需求：**Python >= 3.11**、**Node >= 20**（npm）。Docker 為選用。
環境變數範例見 [`.env.example`](.env.example)（本機開發全部留預設即可，不需建立 `.env`；正式環境才需要設定，**勿提交 `.env`**）。

### 1. 後端（`backend/`）

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
flask --app wsgi seed          # 建立資料表並寫入示範資料（見下方「Seed」）
flask --app wsgi run           # http://localhost:5000，健康檢查：GET /api/health
```

資料庫預設為 `backend/instance/ecobite.db`（SQLite，已被 `.gitignore` 排除）。

**Seed**：校園（靜宜大學）周邊的**虛構**店家與商品——8 間店、20 筆商品（含盲盒、售完、下架各至少一筆）、3 位商家帳號、3 位消費者帳號、近 10 日的歷史已完成訂單（讓儀表板趨勢圖有資料）。

```bash
flask --app wsgi seed            # 資料庫已有資料就略過，可重複執行
flask --app wsgi seed --reset    # 清空所有資料表後重建
```

### 2. 前端（`frontend/`）

```bash
cd frontend
npm ci
npm run dev                    # http://localhost:5173，/api 會代理到 http://localhost:5000
```

開啟 <http://localhost:5173>，用[示範帳號](#示範帳號)登入。

### 3. Mock 模式（不需要後端）

前端內建記憶體內的假後端，行為對齊 `docs/API.md`，適合只想看畫面、或後端尚未啟動時使用：

```bash
cd frontend
VITE_USE_MOCK=1 npm run dev    # Windows PowerShell：$env:VITE_USE_MOCK=1; npm run dev
```

Mock 資料存在記憶體，重新整理頁面即重置；Mock 的示範帳號與真後端略有不同，見下表。

### 4. 一行 Docker 展示

```bash
docker compose up --build      # 前端 http://localhost:8080（nginx 會把 /api 轉給 backend）
```

容器啟動時會自動建立資料表，並（`AUTO_SEED=1`，compose 預設開啟）寫入示範資料。compose 預設以 `APP_ENV=development` 跑、埠只綁 `127.0.0.1`，**僅供本機展示**，repo 內沒有任何可用的正式密鑰。要以正式模式執行請自行提供密鑰（缺少時會啟動失敗）：`APP_ENV=production JWT_SECRET=$(openssl rand -hex 32) docker compose up --build`。

### 環境變數

| 變數 | 用在 | 說明 |
|------|------|------|
| `APP_ENV` | 後端 | `development`（預設）／`production`／`testing`；未知值會直接報錯 |
| `JWT_SECRET` | 後端 | `production` 時**必填**，缺少或為佔位值（如 `change-me`）則**啟動失敗**；`development` 才有預設值 |
| `DATABASE_URL` | 後端 | 留空＝SQLite。PostgreSQL 例：`postgresql://user:password@host:5432/dbname`；`postgres://` 開頭會自動轉成 `postgresql://`，並明確使用 `psycopg2` 驅動 |
| `CORS_ORIGINS` | 後端 | 允許的前端來源，逗號分隔（結尾斜線會自動去掉）；留空＝`http://localhost:5173` |
| `AUTO_SEED` | 容器 | `1`＝啟動時在空資料庫寫入虛構示範資料（含公開密碼的示範帳號）；預設不開，compose 與 `render.yaml` 展示用設為 `1`，正式營運請關閉 |
| `PORT`、`WEB_CONCURRENCY` | 容器 | 容器內 gunicorn 的埠（預設 5000）與 worker 數（預設 2） |
| `VITE_USE_MOCK` | 前端 | `1`＝使用記憶體假後端 |
| `VITE_API_BASE` | 前端（建置時） | 後端網址，不含 `/api`，例如 `https://ecobite-backend.onrender.com`；留空＝同源 `/api` |

## 示範帳號

所有示範帳號的密碼皆為 `demo1234`（僅供示範，請勿用於正式環境）。

| 角色 | 真後端（`flask seed`／Docker） | Mock 模式 |
|------|------------------------------|-----------|
| 消費者 | `consumer1@example.com`、`consumer2@example.com`、`consumer3@example.com` | `consumer@example.com`、`consumer2@example.com`、`consumer3@example.com` |
| 商家 | `merchant1@example.com`（晨光麵包坊）、`merchant2@example.com`（溫馨便當屋）、`merchant3@example.com`（青草茶飲站） | `merchant@example.com`（晨光麵包坊）、`merchant2@example.com`…`merchant6@example.com` |

真後端其餘 5 間示範店家的擁有者帳號為隨機密碼（不可登入），僅用來擁有店家資料。

**建議的 Demo 主線**：消費者登入 → 地圖探索 → 選商品預訂 → 「我的訂單」取得核銷碼與 QR → 商家登入 → 輸入核銷碼完成取餐 → 開啟儀表板看數字與趨勢變化。

## 測試與 CI

```bash
# 後端（在 backend/，已啟用 venv）
ruff check .
pytest

# 前端（在 frontend/）
npm run lint
npm run build
npm test
```

- 後端測試涵蓋認證與 RBAC、商品與訂單 API、永續統計、Seed、設定檢查，以及**並行下單／取消／核銷**測試（見[防超賣設計](#防超賣設計)）。
- CI（[`.github/workflows/ci.yml`](.github/workflows/ci.yml)）在 pull request 與 push 到 `main` 時執行：後端 `ruff check` + `pytest`；前端 `npm run lint` + `npm run build` + `npm test`。**本機請先全綠再推送。**

## 專案結構

```text
.
├── backend/                  Flask 後端
│   ├── app/
│   │   ├── __init__.py       應用程式工廠 create_app()
│   │   ├── config.py         Dev／Test／Prod 設定、環境變數處理、JWT_SECRET 檢查
│   │   ├── constants.py      角色、狀態、類別、CO2E_PER_KG 等共用常數
│   │   ├── models.py         users／stores／listings／orders
│   │   ├── routes/           auth、listings、orders、merchant、stats
│   │   ├── services/         訂單（原子扣庫存）、商品查詢、統計
│   │   └── seed.py           示範資料（flask seed）
│   ├── tests/                pytest
│   ├── Dockerfile、docker-entrypoint.sh、.dockerignore
│   ├── requirements.txt、requirements-dev.txt
│   └── wsgi.py               gunicorn 進入點（wsgi:app）
├── frontend/                 Vue 3 + Vite 前端
│   ├── src/
│   │   ├── api/              client.js（fetch 封裝）、各資源 API、mock.js（假後端）
│   │   ├── views/            地圖探索、商品詳情、訂單、成就、商家後台、儀表板、登入註冊
│   │   ├── components/、stores/、router/、composables/、utils/
│   ├── vercel.json           Vercel：SPA rewrites
│   ├── Dockerfile、nginx.conf、.dockerignore
├── docs/                     SPEC.md（需求）、API.md（API 合約）
├── scripts/package.sh        產生 SourceCode.zip
├── docker-compose.yml        一行啟動展示
├── render.yaml               Render Blueprint（後端）
├── .env.example              環境變數範例（只有佔位值）
├── .github/workflows/ci.yml  CI
└── AGENTS.md                 開發流程與規則
```

## API 說明

完整合約（請求／回應格式、錯誤碼、驗證規則）見 **[docs/API.md](docs/API.md)**，那是前後端的唯一依據。Base URL 為 `/api`，JSON、`Authorization: Bearer <JWT>`；錯誤格式 `{"error": {"code", "message"}}`（`message` 為繁體中文）。

| 分類 | 端點 | 權限 |
|------|------|------|
| 認證 | `POST /api/auth/register`、`POST /api/auth/login`、`GET /api/auth/me` | 公開／登入 |
| 公開查詢 | `GET /api/listings`（距離、類別、價格篩選與排序）、`GET /api/listings/<id>`、`GET /api/stores`、`GET /api/categories` | 公開 |
| 消費者 | `POST /api/orders`、`GET /api/orders/mine`、`POST /api/orders/<id>/cancel`、`GET /api/stats/me` | consumer |
| 商家 | `GET／PUT /api/merchant/store`、`GET／POST /api/merchant/listings`、`PATCH／DELETE /api/merchant/listings/<id>`、`GET /api/merchant/orders`、`POST /api/merchant/orders/verify`、`POST /api/merchant/orders/<id>/complete` | merchant（僅自己的店） |
| 公開統計 | `GET /api/stats/overview`、`GET /api/stats/trend?days=7`、`GET /api/stats/stores-ranking` | 公開 |
| 健康檢查 | `GET /api/health` | 公開 |

快速試用（需先 `flask --app wsgi seed` 並啟動後端）：

```bash
curl http://localhost:5000/api/health
curl "http://localhost:5000/api/listings?lat=24.226&lng=120.580&sort=distance"
curl http://localhost:5000/api/stats/overview
```

## 防超賣設計

多人同時搶最後幾份時**不能超賣**。下單時扣庫存是**單一原子條件式 UPDATE**，而不是「先讀庫存、再判斷、再寫入」：

```sql
UPDATE listings SET quantity = quantity - :n
WHERE id = :id AND is_active = 1 AND quantity >= :n AND pickup_end > :now
```

- `rowcount == 0` 即售完／不足／已下架／已過取餐時段，回 409 `sold_out`，且**不建立訂單**；庫存扣除與建立訂單在同一交易內。
- 取消訂單時同樣以原子更新加回庫存，且僅限 `reserved` 狀態、只會加回一次；核銷時累加消費者減碳量也只會發生一次（以狀態條件更新的 `rowcount` 判斷）。
- 並行測試（`backend/tests/test_concurrency.py`）：多執行緒同時搶 N 份，成功總數 ≤ N、庫存不為負；並行取消只加回一次、並行核銷只累加一次。實作在 `backend/app/services/orders.py`。

## 永續換算與減碳係數

只計**已完成（`completed`）**的訂單，並使用下單當下的價格／重量快照（之後商品改價不影響統計）：

| 指標 | 公式 |
|------|------|
| 份數 | Σ quantity |
| 拯救食物重量（kg） | Σ quantity × 每份預估重量 |
| 節省金額（NTD） | Σ quantity × (原價 − 折扣價) |
| 減碳量（kg CO₂e） | 拯救食物重量 kg × **2.7** |

**係數來源與假設**：Too Good To Go 官方公布，每拯救一餐約減少 **2.7 kg CO₂e**，且 1 餐約等於 1 kg 食物（國外 **2024 年**生命週期評估）。來源：[Too Good To Go – Our impact calculation](https://www.toogoodtogo.com/en-us/about-us/our-impact-calculation)。本專案**假設台灣情境與其相近**，直接採用 2.7 kg CO₂e／kg 食物；這是估算而非實測，各店實際差異未納入。係數集中於後端單一常數 `CO2E_PER_KG`（`backend/app/constants.py`），儀表板頁面與 `GET /api/stats/overview` 也會附上來源說明。

## 部署

部署目標不綁死。專題書規劃為 **Vercel（前端）＋ Render（後端）＋ Supabase PostgreSQL**，另備 Docker。無論哪種方式：

- 後端正式環境（`APP_ENV=production`）**必須**由環境變數提供 `JWT_SECRET`（產生：`openssl rand -hex 32`），否則啟動失敗。**不要把真密鑰寫進程式碼或提交到 repo。**
- 資料表在容器／Render 啟動時以 `db.create_all()` 建立（專案未使用 migration）；`AUTO_SEED=1` 才會寫入示範資料（資料庫已有資料時略過）。示範資料為虛構資料且帳號密碼公開，**正式營運請不要設 `AUTO_SEED`**。

### Docker（後端映像／展示）

```bash
# 只建後端映像（python slim、gunicorn wsgi:app、非 root；映像預設 APP_ENV=production）
docker build -t ecobite-backend backend
docker run --rm -p 5000:5000 -e JWT_SECRET="$(openssl rand -hex 32)" -e AUTO_SEED=1 ecobite-backend

# 後端＋前端一起（展示用，http://localhost:8080）
docker compose up --build
```

要連 PostgreSQL，加上 `-e DATABASE_URL=postgresql://...`（compose 可用環境變數 `DATABASE_URL=... docker compose up`）。未設定時使用容器內 SQLite（compose 以 volume 保存）。

### Render 一鍵 Demo（目前線上版使用的方式）

[`render.yaml`](render.yaml) 是 Render Blueprint，一次建立三個資源：

- `ecobite-db`：Render PostgreSQL（免費方案）
- `ecobite-backend`：Flask 後端（`DATABASE_URL` 由 Blueprint 自動帶入資料庫連線字串，`JWT_SECRET` 自動產生）
- `ecobite-web`：Vue 前端靜態站；`/api/*` 由 Render 轉發到後端（同源，不需設定 CORS 與 `VITE_API_BASE`），其他路徑回 `index.html`

在 Render 後台 *New → Blueprint* 選此 repo 即可。若後端服務網址不同，請修改 `render.yaml` 中靜態站 `/api/*` 的轉發目的地。

### Render（後端）＋ Supabase（資料庫）

1. Supabase 建立專案，從 *Project Settings → Database* 取得連線字串（`postgresql://…`；`postgres://` 亦可）。
2. Render：*New → Blueprint* 選此 repo，會讀取 [`render.yaml`](render.yaml)（`rootDir: backend`，啟動指令 `sh docker-entrypoint.sh`＝建表後啟動 gunicorn，健康檢查 `/api/health`；檔內 `AUTO_SEED=1` 為展示用，正式營運請刪除）。
3. 在 Render 後台設定 `DATABASE_URL`（Supabase 連線字串）與 `CORS_ORIGINS`（前端網址，如 `https://your-app.vercel.app`）；`JWT_SECRET` 由 Render 自動產生，檔內沒有任何真密鑰。
4. 部署完成後，`https://<服務>.onrender.com/api/health` 應回 `{"status":"ok"}`。

### Vercel（前端）

1. Vercel *Add New Project* 匯入此 repo，**Root Directory 選 `frontend`**（框架 Vite；[`frontend/vercel.json`](frontend/vercel.json) 已設定 SPA rewrites，重新整理子路徑不會 404）。
2. 在專案環境變數設定 `VITE_API_BASE=https://<後端>.onrender.com`（不含 `/api`；建置時寫入，改值後需重新部署）。
3. 回頭把 Vercel 網址填進 Render 的 `CORS_ORIGINS`。

## 交件打包（SourceCode.zip）

```bash
bash scripts/package.sh
```

產生 `dist/惜食先鋒隊＿續食雷達EcoBite＿SourceCode.zip`（`dist/` 已被 `.gitignore` 排除，**不要提交 zip**）。腳本以 `git archive` 只打包**已提交**的原始碼與文件（README、docs、backend、frontend、Docker 與 CI 設定、`.env.example`），不含 `node_modules`、`.venv`、`dist`、`.git`、`instance`、`*.db`、`.env*`；結束時列出 zip 內容，並檢查沒有金鑰類檔案、大小合理。解壓後依本 README 的[安裝啟動](#環境需求與安裝啟動)即可執行。

## 團隊與分工

團隊：**惜食先鋒隊**（靜宜大學）。

| 成員 | 職稱 | 學校及系所 | 負責範圍 | 工作內容 |
|------|------|-----------|----------|----------|
| 吳岱威 | 隊長 | 靜宜資管三A | UI 設計與文件 | Figma 介面、draw.io 架構圖、Word 報告、PPT 簡報 |
| 施聿觀 | 組員 | 靜宜資管三A | 前端（消費者端） | 地圖探索頁、預訂流程、訂單與取餐憑證、個人成就、測試 |
| 許富凱 | 組員 | 靜宜資工三B | 前端（商家端／儀表板）、部署 | 商家後台 CRUD 與核銷、Chart.js 永續儀表板、雲端部署 |
| 張博喻 | 組員 | 靜宜資工三B | 後端與資料庫 | Flask API、RBAC、庫存扣減與核銷、Schema 與 Seed Data、README |

開發流程為 issue 驅動：每張 issue 一個分支與 pull request，經審查與 CI 通過才合併，規則見 [AGENTS.md](AGENTS.md)。

## SDGs 對應

| SDG | 對應 |
|-----|------|
| **SDG 12 負責任的消費與生產**（具體目標 12.3：減少食物浪費） | 即期品與剩食媒合，讓可食用的食物被吃掉而非丟棄；儀表板量化拯救份數與重量 |
| **SDG 2 消除飢餓** | 以折扣價格提供平價餐食，減輕學生與在地居民的飲食負擔；儀表板量化消費者累計節省金額（NTD） |
| **SDG 13 氣候行動** | 以減碳係數換算每份被拯救食物避免的溫室氣體，讓個人與全站的貢獻看得見 |

## 已知限制與未來展望

**已知限制**

- 超商門市為 2026-12-16 自 OpenStreetMap 擷取的靜態資料，可能有新開或歇業門市未反映；折扣時段為常見時段，非各商品實際到期時間。
- 減碳係數取自國外研究並假設台灣情境相近，屬估算；未區分食物種類與店家。
- 到店付款，不做線上付款、金流與退款；沒有推播或 Email 通知。
- 資料表以 `db.create_all()`（seed 指令）建立，**沒有 migration**；既有資料庫改結構需手動處理。
- 店家由商家自行註冊，沒有後台審核與檢舉機制；示範資料為虛構。
- 以瀏覽器定位取得位置，被拒絕時預設為靜宜大學；地圖圖磚使用公共 OpenStreetMap 服務，不適合大流量。
- Render 免費方案閒置後冷啟動較慢；Mock 模式的資料在重新整理後即重置。

**未來展望**

- 加入 Alembic migration、後台管理與店家審核。
- 推播／Email 提醒取餐時段、商家上新通知。
- 依食物類別與在地研究調整減碳係數，並提供個人與店家的永續報告。
- 線上付款、評價與回購機制，擴大到更多校園與社區。
- 與連鎖通路（7-ELEVEN、全家等）洽談資料合作，取得授權的即期品品項與份數 API，在地圖上直接顯示各門市剩餘數量。

## 授權

見 [LICENSE](LICENSE)。
