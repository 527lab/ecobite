# 續食雷達（EcoBite）

在地即期品與剩食媒合平台。動態網頁設計期末專題，團隊：惜食先鋒隊（靜宜大學）。

> 本 README 目前是草稿，完整版（安裝、啟動、測試、API 說明、部署、減碳係數來源）會在最後一張 issue 補齊。

## 專案簡介

- 消費者：地圖探索附近即期品與剩餘份數、預訂、取得核銷碼／QR Code、到店付款自取、個人永續成就。
- 商家：即期品上下架與庫存管理、輸入核銷碼完成取餐、待取餐清單。
- 公開永續儀表板：累計份數、公斤數、節省金額、減碳量（kg CO₂e）、近 7 日趨勢、店家排行。

## 技術

- 後端：Python Flask + SQLAlchemy + SQLite（可換 PostgreSQL），JWT + RBAC（consumer / merchant），pytest。
- 前端：Vue 3 + Vite + Tailwind CSS + Leaflet（OpenStreetMap）+ Chart.js。
- 結構：monorepo，`backend/` + `frontend/`，文件在 `docs/`。

## 文件

- [docs/SPEC.md](docs/SPEC.md)：需求摘要與資料表
- [docs/API.md](docs/API.md)：前後端共同遵守的 API 合約
- [AGENTS.md](AGENTS.md)：開發流程與規則

## 示範帳號

先建立示範資料（校園周邊的虛構店家、商品與近 10 日歷史訂單，全部為假資料）：

```bash
cd backend
flask --app wsgi seed           # 資料庫已有資料就略過
flask --app wsgi seed --reset   # 清空所有資料表後重建
```

所有示範帳號的密碼皆為 `demo1234`（僅供示範，請勿用於正式環境）。

| 角色 | Email | 對應店家 |
|------|-------|----------|
| 消費者 | `consumer1@example.com`、`consumer2@example.com`、`consumer3@example.com` | — |
| 商家 | `merchant1@example.com` | 晨光麵包坊 |
| 商家 | `merchant2@example.com` | 溫馨便當屋 |
| 商家 | `merchant3@example.com` | 青草茶飲站 |

其餘 5 間示範店家的商家帳號為隨機密碼（不可登入），僅用來擁有店家資料。

## 開發

需求：Python >= 3.11、Node >= 20。環境變數範例見 `.env.example`（複製為 `.env` 後調整，勿提交）。

### 後端（`backend/`）

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
flask --app wsgi run          # http://localhost:5000，健康檢查：GET /api/health
ruff check . && pytest        # 檢查與測試
```

### 前端（`frontend/`）

```bash
cd frontend
npm ci
npm run dev                   # http://localhost:5173，/api 會轉到 http://localhost:5000
npm run lint && npm run build # 檢查與建置
```
