# DESIGN.md — 續食雷達 EcoBite 設計約定

本文描述**目前前端的實際樣子**（`frontend/`，Vue 3＋Tailwind CSS v4），供人與審查者（含前端 PR 的 Track B 美學審查）對照。
它記錄現況、不是新設計；要改畫面請另開 issue，改完同一個 PR 內一併更新本檔。所有介面文字為繁體中文。

## Track B 審查設定（給機器的部分在 `.ui-review.json`）

| 項目 | 內容 |
|------|------|
| 前端檔案（`frontendGlobs`） | `frontend/src/**`、`frontend/index.html`、`tests/ui-visual/**`（其餘 `.md`、`backend/`、`tests/` 等照預設不算前端） |
| 拍照指令（`capture`） | `node tests/ui-visual/capture.mjs {out}`，在 repo 根目錄執行，`{out}` 為輸出資料夾 |
| 資料來源 | `VITE_USE_MOCK=1` build（`frontend/src/api/mock.js` 的假資料），不連後端、測試站或正式站，不需要帳密 |
| 畫面 | `map`（`/` 地圖探索＋「附近超商即期時段」）、`map-popup`（`/` 開啟連鎖超商門市彈窗）、`login`（`/login`）、`dashboard`（`/dashboard`） |
| 尺寸 | 桌機 `d` 1280×800、手機 `m` 390×844，淺色主題、`zh-TW`、`Asia/Taipei`、動效減少（`reducedMotion`） |
| 輸出 | `<畫面>_d.png/.json`、`<畫面>_m.png/.json`（首屏＋`measure.js` 量測）、`<畫面>_d_full.png`、`<畫面>_m_full.png`（整頁，給人看） |

拍照時的環境約定：時間固定為 2026-12-16 12:00（台北），讓「折扣中／未到時間」等隨時間變動的畫面前後一致；
所有非本機請求（OpenStreetMap 圖磚、CDN 等）一律攔截，地圖圖磚為固定的空白圖磚；定位被拒絕，地圖以預設位置（靜宜大學）為中心。
截圖與輸出不 commit（`tests/ui-visual/out/` 與 `*.png` 已被 `.gitignore` 排除）。
本機沒有安裝中文／emoji 字型時，截圖裡的 emoji（🌿、📍 等）會顯示成方框，這是拍照環境的限制，不是畫面問題。

需要本機重拍時：

```sh
UI_REVIEW_PLAYWRIGHT_DIR=$HOME/.local/share/ui-review-playwright/node_modules \
  node tests/ui-visual/capture.mjs tests/ui-visual/out
```

Playwright 不是 repo 依賴：依序找一般 resolve、`UI_REVIEW_PLAYWRIGHT_DIR`、`npm root -g`；
`measure.js` 依序找 `UI_REVIEW_DIR`、`WORKFLOW_UI_REVIEW_DIR`、`~/work/agent-skills/ui-review`。

## 設計基調

- 主題是「惜食、永續」：以**綠色**為主色，暖灰（stone）當中性色，琥珀色當輔助強調。整體淺色、留白充足、卡片式排版。
- 只有淺色主題，沒有深色主題。
- 無自製元件庫之外的樣式系統：樣式全部用 Tailwind utility class，token 定義在 `frontend/src/style.css` 的 `@theme`。

## 色彩

### 品牌色與 token（`style.css` 的 `@theme`）

| Token | 值 | 用途 |
|-------|----|------|
| `brand-50` … `brand-900` | `#f0fdf4` → `#14532d`（Tailwind green 系，`600`＝`#16a34a`） | 主色。`600` 主要按鈕、選中狀態、標記；`700` 連結、價格、hover；`800` 頁面與區塊標題；`50`／`100` 淺底（標籤、示範帳號區塊、選單作用中項目） |
| `accent-500` | `#f59e0b` | 輔助強調（琥珀）；趨勢圖的折線色 |
| `radius-card` | `0.875rem` | 卡片圓角（`rounded-card`） |
| `font-sans` | `"Noto Sans TC", "PingFang TC", "Microsoft JhengHei", system-ui, sans-serif` | 全站字體，不載入網路字型 |

### 中性色與狀態色（Tailwind 內建色盤）

| 角色 | 用色 |
|------|------|
| 頁面底色／文字 | `body`：`bg-stone-50`、`text-stone-800`；卡片與導覽列 `bg-white` |
| 次要文字 | `stone-700`（標籤、表單）、`stone-600`、`stone-500`（說明、距離）、`stone-400`（原價刪除線、註腳） |
| 邊框／分隔 | 卡片與區塊 `border-stone-200`；表單、次要按鈕 `border-stone-300`；清單分隔 `divide-stone-100` |
| 錯誤／危險 | `red-600`（文字、危險按鈕）、`red-50` 底＋`red-200` 邊（錯誤區塊） |
| 提示 | `amber-50` 底＋`amber-800` 字（定位提示、剩餘折數標籤）；`ring-amber-300` 標記選取高亮 |
| 使用者位置 | `blue-600`（地圖上的「我的位置」圓點） |
| 連鎖超商 | 7-ELEVEN：`orange-500`（標記）、`orange-700`；全家：`sky-600`、`sky-700`（見 `utils/chainDeals.js` 的 `CHAIN_STYLE`）；未到折扣時間時標記 `opacity-60 grayscale` |
| 商品類別標籤 | 麵包烘焙 `amber`、便當正餐 `orange`、飲品 `sky`、點心小食 `pink`、惜食盲盒 `violet`（`bg-*-100 text-*-800`，見 `utils/categories.js`） |
| Toast | 成功 `brand-700`、錯誤 `red-600`、資訊 `stone-800`，皆白字 |
| 圖表 | 長條 `#86efac`（brand-300）、折線 `#f59e0b`（accent） |

焦點外框全站統一：`:focus-visible` 為 2px、offset 2px 的 `brand-600` outline。

## 字級與字重

Tailwind 預設字級；以 `text-sm`（14px）為內文基準。

| 用途 | class |
|------|-------|
| 頁面標題 `h1` | `text-xl`（地圖探索）／`text-2xl`（登入、儀表板）＋`font-bold text-brand-800` |
| 區塊標題 `h2` | `text-lg font-bold text-brand-800`（儀表板）；`font-bold text-stone-800`（地圖頁超商區塊） |
| 內文、表單、按鈕 | `text-sm`（按鈕 `lg` 尺寸為 `text-base`） |
| 說明、距離、標籤、註腳 | `text-xs` |
| 價格 | 卡片 `text-lg font-bold text-brand-700`；原價 `text-sm text-stone-400 line-through` |
| 儀表板數字 | `text-2xl font-bold`，`sm` 以上 `text-3xl` |
| 字重 | 一般 `font-normal`；強調與按鈕 `font-medium`；標題與價格 `font-bold`；少量 `font-semibold`（標籤、折扣時段） |

## 間距與版面

- 頁面容器：`mx-auto max-w-5xl px-4`（導覽列、頁尾、儀表板、商品詳情等）；地圖探索頁較寬，`max-w-6xl px-4 py-5`；登入／註冊 `max-w-md px-4 py-8`。
- 左右內距手機與桌機皆 `px-4`（16px）。
- 區塊垂直間距 `mt-3`／`mt-4`／`mt-6`；清單 `space-y-3`；元素間距 `gap-2`（8px）、`gap-3`（12px）為主，`gap-4`、`gap-6` 用於大區塊。
- 卡片內距 `p-4`，`sm` 以上 `p-5`（`AppCard`）。
- 按鈕內距：`sm` `px-3 py-1.5`、`md` `px-4 py-2.5`、`lg` `px-5 py-3`。
- 長文字防破版：flex 子項用 `min-w-0` ＋ `truncate`。

### 圓角與陰影

| 元素 | 圓角 | 陰影 |
|------|------|------|
| 卡片、地圖容器、示範帳號區塊 | `rounded-card`（14px） | `shadow-sm`（卡片 hover 時 `shadow-md`） |
| 按鈕、輸入框、導覽項目 | `rounded-lg` | 無 |
| 標籤、篩選膠囊、徽章 | `rounded-full` | 無 |
| 超商圖示 | `rounded-md` | 標記上 `shadow` |
| 彈出選單 | `rounded-lg` | `shadow-lg` |
| Toast | `rounded-xl` | `shadow-lg` |
| 地圖商店標記 | `rounded-full`，白色 2px 邊 | `shadow-lg` |

## 元件

共用元件在 `frontend/src/components/`：

| 元件 | 規格 |
|------|------|
| `AppButton` | `variant`：`primary`（綠底白字）、`secondary`（白底、綠框綠字）、`danger`（紅底白字）、`ghost`（灰字、hover 淺灰底）；`size`：`sm`／`md`／`lg`；`loading` 時顯示旋轉圖示並 `aria-busy`；`disabled` 為 `opacity-60`；可 `block` 滿版。圓角 `rounded-lg`、`font-medium` |
| `AppCard` | 白底、`border-stone-200`、`rounded-card`、`shadow-sm`；內距 `p-4 sm:p-5` |
| `CategoryBadge` | `rounded-full px-2.5 py-0.5 text-xs font-medium`，顏色依類別 |
| `EmptyState` | 置中，大 emoji（`text-4xl`）＋標題（`font-medium text-stone-700`）＋說明（`text-sm text-stone-500`）＋可選動作按鈕，上下 `py-12` |
| `LoadingSpinner` | 綠色旋轉圈（`border-brand-600`）＋灰字說明，`role="status"` |
| `ToastHost` | 固定在畫面下方置中，`max-w-sm`，三種狀態色，附關閉鈕 |

頁面層級的樣式約定：

- **導覽列**：`sticky top-0 z-40`、白底 95% 透明＋`backdrop-blur`、下方 `border-stone-200`；Logo 為 `text-lg font-bold text-brand-700`；作用中連結 `bg-brand-100 text-brand-800`。`md` 以上顯示橫向連結與登入／註冊，以下收進「☰」選單。
- **篩選列**（`FilterBar`）：類別為 `rounded-full` 膠囊按鈕，選中 `bg-brand-600 text-white`，未選 `bg-white border-stone-300`；價格為雙滑桿（`accent-brand-600`）；「僅顯示可預訂」勾選框。
- **商品卡**（`ListingCard`）：白卡＋類別標籤、品名 `font-bold`、折扣價綠色粗體＋原價刪除線＋折數琥珀標籤、剩餘份數與距離、取餐時段、底部 `secondary` 全寬按鈕；選取時 `border-brand-500 ring-2 ring-brand-200`。
- **地圖**（`ListingMap`，Leaflet）：商店標記為 36px 綠色圓（有餘量）或灰色圓（售完），內為剩餘份數；超商標記為 28px 圓角方塊（7／全）；彈窗為白底小卡（`maxWidth` 260px），店名 `font-bold`，超商彈窗另含地址、折扣時段（折扣中為綠色粗體）、「不可於本平台預訂」說明、官方 App 操作提示，以及「前往 ○○ App ↗」「Google 地圖導航 ↗」兩條外連（`inline-flex min-h-8`，顏色由 `style.css` 覆寫 Leaflet 預設藍為 `brand-700`）。點清單門市時先 `flyTo`，飛行結束才開彈窗，並以 `autoPanPadding` 避開縮放鈕。手機地圖高 `h-80`。
- **附近超商即期時段**（地圖頁右欄頂部的白卡）：標題＋「在地圖顯示」勾選；每列為品牌色方塊圖示、店名（`truncate`）、計畫與距離、右側狀態膠囊（折扣中為 `bg-brand-50 text-brand-700`，未到時間為 `bg-stone-100 text-stone-500`）。清單下方為預設收合的 `<details>`（`bg-stone-50 px-4 py-2`）：「想知道還剩哪些品項、幾份？到官方 App 查詢」，展開後每列為 `brand-700` 底線連結（`inline-block py-1`）＋操作路徑，列距 `space-y-2`。
- **表單**：標籤 `text-sm font-medium` 置於輸入框上方；輸入框 `w-full rounded-lg border border-stone-300 px-3 py-2`；驗證錯誤為輸入框下方 `text-xs text-red-600`，送出錯誤為 `bg-red-50 text-red-700` 的區塊。
- **儀表板**：頂部 4 張指標卡（圖示、SDG 徽章、標籤、數字）→ 每日趨勢（Chart.js 長條＋折線，近 7／14／30 日切換膠囊）→ 店家排行與減碳係數說明各佔半欄。

## RWD 斷點

使用 Tailwind 預設斷點，手機優先（預設樣式即手機版）：

| 斷點 | 最小寬度 | 目前的用途 |
|------|----------|------------|
| 預設 | 0 | 單欄；地圖固定高度 `h-72`（288px）排在清單上方；導覽收進「☰」選單；儀表板指標卡 2 欄 |
| `sm` | 640px | 地圖高度 `h-96`；卡片內距加大；儀表板數字放大；部分標題放大 |
| `md` | 768px | 導覽列顯示橫向連結與登入／註冊（隱藏「☰」）；儀表板下半部（排行＋係數說明）與訂單清單改為雙欄；商品詳情改為 3＋2 欄（右欄預訂卡 `sticky`）；成就頁指標 4 欄 |
| `lg` | 1024px | 地圖探索改為左右兩欄（`lg:grid-cols-2`），地圖變 `sticky`、高度 `calc(100vh - 7rem)`；儀表板指標卡 4 欄 |

程式裡以 `matchMedia('(min-width: 1024px)')` 判斷是否為雙欄版面（手機上點卡片會先捲回地圖）。

拍照的兩個尺寸對應：桌機 1280×800 落在 `lg` 以上；手機 390×844 為預設（單欄）版面。

## 互動與動效

- 過渡：按鈕、膠囊、導覽項目使用 `transition-colors`；toast 進出 0.2 秒淡入並位移 8px。
- 載入中：旋轉圖示（`animate-spin`），列表載入新資料時以 `opacity-60` 表示。
- 數字計數動畫與 `prefers-reduced-motion`：儀表板數字在偏好減少動態時直接顯示結果；Chart.js 與 Leaflet 的進場、飛行動畫目前不跟隨此設定（拍照腳本會等它們結束後才截圖）。
- 觸控與無障礙：圖示按鈕有 `aria-label`；篩選膠囊用 `aria-pressed`；錯誤訊息用 `role="alert"`，狀態提示用 `role="status"`；地圖容器有 `aria-label="附近店家地圖"`。
