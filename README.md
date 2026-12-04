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
