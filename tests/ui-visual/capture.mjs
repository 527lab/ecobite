// 續食雷達 EcoBite 視覺拍照（ecobite#27）：以 Mock 假資料渲染前端主要畫面，截圖並量測。
// 不連後端、測試站或正式站，也不需要任何帳密：用 VITE_USE_MOCK=1 build 前端（輸出到系統暫存資料夾，
// 不寫進 repo 的 dist），在本機靜態伺服（SPA 路由 fallback 到 index.html），所有非本機請求一律攔截。
//
//   node tests/ui-visual/capture.mjs <輸出資料夾>
//
// 這也是 .ui-review.json 的 `capture`（Track B 拍照指令，契約見 agent-skills process/WORKFLOW.md §1c）。
// 每個畫面（見 screens.json）各產出：
//   <name>_d.png / .json         桌機 1280×800 首屏＋ui-review measure.js 量測
//   <name>_m.png / .json         手機 390×844 首屏＋量測
//   <name>_d_full.png / _m_full.png   整頁截圖（給人看，不參與 Track B 的尺寸檢查）
// 畫面：map（/ 地圖探索，含「附近超商即期時段」）、map-popup（/ 打開連鎖超商門市彈窗）、login（/login）、dashboard（/dashboard）。
// 全部拍成功結束碼 0；任何一頁失敗則結束碼 1，原因寫在 stderr。輸出請放在 git 忽略的位置，不要 commit 截圖。
//
// Playwright 不是 repo 依賴：先找一般 resolve，再找 UI_REVIEW_PLAYWRIGHT_DIR（指到含 playwright 的 node_modules），
// 再找 `npm root -g`。measure.js 找 UI_REVIEW_DIR／WORKFLOW_UI_REVIEW_DIR／~/work/agent-skills/ui-review。
// 前端相依套件若尚未安裝（例如新的 git worktree），會先在 frontend/ 執行 `npm ci`。
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
const frontend = path.join(root, 'frontend');
const config = JSON.parse(fs.readFileSync(path.join(here, 'screens.json'), 'utf8'));

// 固定時間（Asia/Taipei 正午）：兩次拍照的「折扣中／未到時間」等時間相關畫面才一致
const FIXED_TIME = new Date('2026-12-16T12:00:00+08:00');
const VIEWPORTS = {
	d: { width: 1280, height: 800, mobile: false },
	m: { width: 390, height: 844, mobile: true },
};

const outArg = process.argv.slice(2).find((a) => !a.startsWith('--'));
if (!outArg) {
	console.error('用法：node tests/ui-visual/capture.mjs <輸出資料夾>');
	process.exit(2);
}
const outDir = path.resolve(outArg);
fs.mkdirSync(outDir, { recursive: true });

function loadPlaywright() {
	const tries = [
		() => createRequire(path.join(root, 'noop.js'))('playwright'),
		() => createRequire(path.resolve('noop.js'))('playwright'),
	];
	if (process.env.UI_REVIEW_PLAYWRIGHT_DIR) {
		const dir = path.resolve(process.env.UI_REVIEW_PLAYWRIGHT_DIR);
		tries.push(() => createRequire(path.join(dir, 'noop.js'))(path.join(dir, 'playwright')));
	}
	tries.push(() => {
		const g = execFileSync('npm', ['root', '-g'], { encoding: 'utf8', timeout: 20000, stdio: ['ignore', 'pipe', 'ignore'] }).trim();
		return createRequire(path.join(g, 'noop.js'))(path.join(g, 'playwright'));
	});
	for (const t of tries) {
		try {
			const pw = t();
			if (pw && pw.chromium) return pw;
		} catch { /* 試下一個 */ }
	}
	throw new Error('找不到 playwright：安裝後用 UI_REVIEW_PLAYWRIGHT_DIR 指到它的 node_modules 資料夾');
}

function loadMeasureSource() {
	const dirs = [
		process.env.UI_REVIEW_DIR,
		process.env.WORKFLOW_UI_REVIEW_DIR,
		path.join(os.homedir(), 'work/agent-skills/ui-review'),
		path.join(root, 'ui-review'),
	].filter(Boolean);
	for (const d of dirs) {
		const f = path.join(path.resolve(d), 'tools', 'measure.js');
		if (fs.existsSync(f)) return fs.readFileSync(f, 'utf8');
	}
	throw new Error('找不到 ui-review/tools/measure.js（設 UI_REVIEW_DIR 指到 ui-review 資料夾）');
}

// 以 Mock 模式 build 前端到暫存資料夾（不碰 repo 的 dist）
function buildFrontend(distDir) {
	const viteJs = path.join(frontend, 'node_modules', 'vite', 'bin', 'vite.js');
	if (!fs.existsSync(viteJs)) {
		console.log('frontend/node_modules 不存在，執行 npm ci …');
		execFileSync('npm', ['ci', '--no-audit', '--no-fund'], { cwd: frontend, stdio: ['ignore', 2, 2], timeout: 600000 });
	}
	const env = { ...process.env, VITE_USE_MOCK: '1' };
	delete env.VITE_API_BASE; // Mock 模式不連任何後端
	execFileSync(process.execPath, [viteJs, 'build', '--outDir', distDir, '--emptyOutDir', '--logLevel', 'warn'], {
		cwd: frontend,
		env,
		stdio: ['ignore', 2, 2],
		timeout: 600000,
	});
}

const MIME = {
	'.html': 'text/html; charset=utf-8',
	'.js': 'text/javascript; charset=utf-8',
	'.css': 'text/css; charset=utf-8',
	'.svg': 'image/svg+xml',
	'.png': 'image/png',
	'.ico': 'image/x-icon',
	'.json': 'application/json; charset=utf-8',
	'.woff2': 'font/woff2',
};

// 靜態伺服；找不到的路徑（SPA 路由）fallback 到 index.html
function startServer(distDir) {
	const server = http.createServer((req, res) => {
		let rel = '/';
		try { rel = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch { /* 用 / */ }
		let file = path.join(distDir, rel);
		const inside = file === distDir || file.startsWith(distDir + path.sep);
		if (!inside || !fs.existsSync(file) || fs.statSync(file).isDirectory()) {
			file = path.join(distDir, 'index.html');
		}
		res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
		fs.createReadStream(file).pipe(res);
	});
	return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

// 固定的空白地圖圖磚（256×256 純色 PNG；不用任何相依套件）
function blankTilePng() {
	const crcTable = Array.from({ length: 256 }, (_, n) => {
		let c = n;
		for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
		return c >>> 0;
	});
	const crc32 = (buf) => {
		let c = 0xffffffff;
		for (const b of buf) c = crcTable[(c ^ b) & 0xff] ^ (c >>> 8);
		return (c ^ 0xffffffff) >>> 0;
	};
	const chunk = (type, data) => {
		const body = Buffer.concat([Buffer.from(type, 'ascii'), data]);
		const len = Buffer.alloc(4);
		len.writeUInt32BE(data.length);
		const crc = Buffer.alloc(4);
		crc.writeUInt32BE(crc32(body));
		return Buffer.concat([len, body, crc]);
	};
	const size = 256;
	const ihdr = Buffer.alloc(13);
	ihdr.writeUInt32BE(size, 0);
	ihdr.writeUInt32BE(size, 4);
	ihdr[8] = 8; // bit depth
	ihdr[9] = 2; // RGB
	const row = Buffer.concat([Buffer.from([0]), Buffer.from(Array.from({ length: size }, () => [233, 238, 228]).flat())]);
	const raw = Buffer.concat(Array.from({ length: size }, () => row));
	return Buffer.concat([
		Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
		chunk('IHDR', ihdr),
		chunk('IDAT', zlib.deflateSync(raw, { level: 9 })),
		chunk('IEND', Buffer.alloc(0)),
	]);
}
const TILE = blankTilePng();

// ---- 各畫面：path＋等到內容穩定＋（選用）額外操作 ----------------------------------------
async function waitMapReady(page) {
	await page.waitForSelector('[id^="listing-card-"]'); // 商品卡片
	await page.waitForSelector('.leaflet-marker-icon'); // 地圖標記
	await page.waitForSelector('img.leaflet-tile-loaded'); // 空白圖磚已載入
	await page.getByRole('heading', { name: /附近超商即期時段/ }).waitFor(); // 連鎖超商區塊
	// 無定位權限時 app 會退回預設位置並 recenter（地圖飛行動畫）：等提示出現，再等標記位置穩定
	await page.getByText('已改用靜宜大學作為中心位置').waitFor({ timeout: 5000 }).catch(() => {});
	await page.waitForLoadState('networkidle');
	await waitStable(page, '.leaflet-marker-pane > *');
	// 商品與超商標記由兩組非同步請求各自重繪，標記在 DOM 裡的先後順序會隨回應快慢變動（畫面相同，但量測清單排序不同，
	// 前後兩次拍照就比不起來）。把「在地圖顯示」關掉再打開，讓超商標記固定最後重繪。
	const toggle = page.getByLabel('在地圖顯示');
	await toggle.uncheck();
	await toggle.check();
	await waitStable(page, '.leaflet-marker-pane > *');
	await waitTilesSettled(page);
}

// 等某個元素的位置連續兩次取樣都沒變（地圖飛行動畫、平滑捲動結束）
async function waitStable(page, selector) {
	let prev = null;
	for (let i = 0; i < 40; i++) {
		const box = await page.locator(selector).first().boundingBox();
		const same = prev && box && ['x', 'y', 'width', 'height'].every((k) => Math.abs(prev[k] - box[k]) < 0.5);
		if (same) return;
		prev = box;
		await page.waitForTimeout(200);
	}
	throw new Error(`${selector} 的位置一直沒有穩定`);
}

// 地圖縮放後舊圖磚會延後清掉、新圖磚淡入：等圖磚數量連續幾次取樣都不變，而且全部載入完成
async function waitTilesSettled(page) {
	let prev = -1;
	let same = 0;
	for (let i = 0; i < 40; i++) {
		const { total, loaded } = await page.evaluate(() => ({
			total: document.querySelectorAll('img.leaflet-tile').length,
			loaded: document.querySelectorAll('img.leaflet-tile-loaded').length,
		}));
		same = total === prev && total === loaded ? same + 1 : 0;
		if (same >= 3) return;
		prev = total;
		await page.waitForTimeout(200);
	}
	throw new Error('地圖圖磚一直沒有穩定');
}

// Chart.js 進場動畫不看 reduced-motion：等畫布內容連續幾次取樣都相同
async function waitCanvasStable(page) {
	let prev = null;
	let same = 0;
	for (let i = 0; i < 40; i++) {
		const data = await page.evaluate(() => [...document.querySelectorAll('canvas')].map((c) => c.toDataURL()).join('|'));
		same = data === prev ? same + 1 : 0;
		if (same >= 3) return;
		prev = data;
		await page.waitForTimeout(250);
	}
	throw new Error('圖表一直沒有穩定');
}

// 拍照前的通用穩定檢查：沒有進行中的按鈕（aria-busy，例如定位中的 spinner），且元素數量與頁面高度連續約 1.2 秒都不變
async function waitSettled(page) {
	await page.waitForFunction(() => !document.querySelector('[aria-busy="true"]'));
	let prev = null;
	let same = 0;
	for (let i = 0; i < 40; i++) {
		const sig = await page.evaluate(() => `${document.querySelectorAll('*').length}|${document.documentElement.scrollHeight}`);
		same = sig === prev ? same + 1 : 0;
		if (same >= 6) return;
		prev = sig;
		await page.waitForTimeout(200);
	}
	throw new Error('頁面一直沒有穩定');
}

// 連拍到連續兩張完全相同才存檔（圖表、地圖在重新排版後可能還有一兩個畫面的重繪）
async function stableScreenshot(page, file, options) {
	let prev = await page.screenshot(options);
	for (let i = 0; i < 8; i++) {
		await page.waitForTimeout(150);
		const cur = await page.screenshot(options);
		if (cur.equals(prev)) {
			fs.writeFileSync(file, cur);
			return;
		}
		prev = cur;
	}
	throw new Error(`${path.basename(file)} 連拍 9 次畫面仍在變動`);
}

// 整頁截圖。不用 Playwright 的 fullPage:true：Chromium 手機模擬下它會在截圖期間偶爾把 viewport 暫時縮成 4×4 再還原，
// window resize 讓 Chart.js（responsive）把畫布縮成 0 寬再還原，並重播約 1 秒的進場動畫（Chart.js 不看 reduced-motion）；
// 每次縮放就重新開始，所以連拍 9 次仍在變動（ecobite#29）。改成把 viewport 高度撐到頁面高度（寬度不變，容器大小不變，
// 不會觸發 ResizeObserver），等畫面穩定後用一般截圖，最後還原 viewport。穩定判定仍是 stableScreenshot 的「連續兩張完全相同」。
// 只有含 Chart.js 圖表的畫面（screens 的 growViewport）這樣拍：地圖頁用 100vh 排版，撐高 viewport 會讓地圖與整頁跟著變高，
// 其他畫面沒有圖表會被 resize 影響，維持 fullPage:true，輸出不變。
async function fullPageScreenshot(page, vp, file) {
	let height = vp.height;
	for (let i = 0; i < 5; i++) {
		const need = await page.evaluate(() => Math.ceil(document.documentElement.scrollHeight));
		if (need === height) break;
		height = need;
		await page.setViewportSize({ width: vp.width, height });
		await waitSettled(page); // 高度改變後，依 vh 排版的區塊可能跟著變
	}
	try {
		await waitCanvasStable(page);
		await stableScreenshot(page, file, {});
	} finally {
		await page.setViewportSize({ width: vp.width, height: vp.height });
	}
}

const SCREENS = {
	map: {
		path: '/',
		ready: waitMapReady,
	},
	'map-popup': {
		path: '/',
		ready: waitMapReady,
		// 點「附近超商即期時段」清單的第一間門市：與點地圖上的標記一樣會開啟該門市的彈窗
		async act(page) {
			const item = page.locator('ul.divide-y button').first();
			const label = (await item.innerText()).replace(/\s+/g, ' ').trim();
			await item.click();
			await page.waitForSelector('.leaflet-popup-content');
			await waitStable(page, '.leaflet-popup');
			const popup = await page.locator('.leaflet-popup-content').innerText();
			if (!/7-ELEVEN|全家/.test(popup) || !popup.includes('不可於本平台預訂')) {
				throw new Error(`彈窗內容不是連鎖超商門市：${popup.slice(0, 60)}（點的項目：${label.slice(0, 40)}）`);
			}
			// 手機上平滑捲動會讓彈窗上緣被 sticky 導覽列蓋住：往回捲到整個彈窗都在導覽列下方，截圖才看得到完整內容
			const hidden = await page.evaluate(() => {
				const header = document.querySelector('header');
				const top = document.querySelector('.leaflet-popup').getBoundingClientRect().top;
				return top - (header ? header.getBoundingClientRect().bottom : 0) - 8;
			});
			if (hidden < 0) {
				await page.evaluate((dy) => window.scrollBy(0, dy), hidden);
				await waitStable(page, '.leaflet-popup');
			}
			await waitTilesSettled(page);
		},
	},
	login: {
		path: '/login',
		async ready(page) {
			await page.waitForSelector('form input#email');
			await page.getByText('示範帳號').waitFor();
		},
	},
	dashboard: {
		path: '/dashboard',
		growViewport: true, // 有 Chart.js 圖表：整頁截圖不用 fullPage:true（見 fullPageScreenshot）
		async ready(page) {
			await page.waitForSelector('canvas'); // 趨勢圖
			await page.getByText('店家惜食排行').waitFor();
			await waitCanvasStable(page);
		},
	},
};

const missing = config.screens.filter((n) => !SCREENS[n]);
if (missing.length) {
	console.error(`screens.json 列了沒有實作的畫面：${missing.join(', ')}`);
	process.exit(2);
}

async function shoot(browser, base, measureSrc, name, size, warnings) {
	const spec = SCREENS[name];
	const vp = VIEWPORTS[size];
	const ctx = await browser.newContext({
		viewport: { width: vp.width, height: vp.height },
		deviceScaleFactor: 1,
		isMobile: vp.mobile,
		hasTouch: vp.mobile,
		locale: 'zh-TW',
		timezoneId: 'Asia/Taipei',
		colorScheme: 'light',
		reducedMotion: 'reduce',
		serviceWorkers: 'block',
	});
	try {
		ctx.setDefaultTimeout(20000);
		// 非本機請求（地圖圖磚、CDN、字型…）一律攔截：圖片回固定空白圖磚，其餘回空內容
		await ctx.route('**/*', (route) => {
			const url = new URL(route.request().url());
			if (url.origin === base) return route.continue();
			warnings.blocked += 1;
			if (route.request().resourceType() === 'image' || /\.(png|jpe?g|gif|webp)$/i.test(url.pathname)) {
				return route.fulfill({ status: 200, contentType: 'image/png', body: TILE });
			}
			return route.fulfill({ status: 204, body: '' });
		});
		await ctx.clock.install({ time: FIXED_TIME }); // 時間從固定時刻起算
		const page = await ctx.newPage();
		page.on('pageerror', (e) => warnings.list.push(`[${name}_${size}] 頁面錯誤：${e.message}`));
		await page.goto(base + spec.path, { waitUntil: 'load' });
		await spec.ready(page);
		await page.waitForLoadState('networkidle');
		if (spec.act) await spec.act(page);
		await page.evaluate(() => document.fonts.ready);
		await waitSettled(page);

		const prefix = path.join(outDir, `${name}_${size}`);
		await stableScreenshot(page, `${prefix}.png`, {}); // 首屏
		const report = await page.evaluate(`${measureSrc}\n;uiReviewMeasure.run()`);
		fs.writeFileSync(`${prefix}.json`, JSON.stringify(report, null, 2) + '\n');
		const got = report && report.meta && report.meta.viewport;
		if (!got || got.width !== vp.width || got.height !== vp.height) {
			throw new Error(`量測的 viewport 是 ${JSON.stringify(got)}，應為 ${vp.width}×${vp.height}`);
		}
		// 整頁
		if (spec.growViewport) await fullPageScreenshot(page, vp, `${prefix}_full.png`);
		else await stableScreenshot(page, `${prefix}_full.png`, { fullPage: true });
	} finally {
		await ctx.close();
	}
}

const failures = [];
const warnings = { blocked: 0, list: [] };
let tmp = null;
let server = null;
let browser = null;
try {
	const { chromium } = loadPlaywright();
	const measureSrc = loadMeasureSource();
	tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ecobite-ui-visual-'));
	const distDir = path.join(tmp, 'dist');
	buildFrontend(distDir);
	server = await startServer(distDir);
	const base = `http://127.0.0.1:${server.address().port}`;
	browser = await chromium.launch();
	for (const name of config.screens) {
		for (const size of config.sizes) {
			try {
				await shoot(browser, base, measureSrc, name, size, warnings);
				console.log(`ok   ${name}_${size}`);
			} catch (e) {
				failures.push(`${name}_${size}：${e && e.message ? e.message : e}`);
				console.error(`FAIL ${name}_${size}：${e && e.message ? e.message : e}`);
			}
		}
	}
} catch (e) {
	failures.push(`前置失敗：${e && e.message ? e.message : e}`);
} finally {
	if (browser) await browser.close().catch(() => {});
	if (server) server.close();
	if (tmp) fs.rmSync(tmp, { recursive: true, force: true });
}

for (const w of warnings.list) console.error(`warn ${w}`);
console.log(`攔截的非本機請求：${warnings.blocked} 個；輸出：${outDir}`);
if (failures.length) {
	console.error(`拍照失敗（${failures.length}）：\n- ${failures.join('\n- ')}`);
	process.exit(1);
}
process.exit(0);
