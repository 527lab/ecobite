"""Track B 拍照設定（.ui-review.json、tests/ui-visual/）的靜態檢查（ecobite#27）。

不需要 Playwright、不 build 前端：只驗證設定是合法 JSON、capture 指向存在的腳本、
腳本實作了每個畫面，以及預期的輸出檔名清單。實際拍照見 tests/ui-visual/capture.mjs。
"""

import json
import re
import shlex
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / ".ui-review.json"
VISUAL = REPO / "tests" / "ui-visual"

REQUIRED_SCREENS = {"map", "map-popup", "login", "dashboard"}
REQUIRED_GLOBS = {"frontend/src/**", "frontend/index.html", "tests/ui-visual/**"}
# Track B 要求的尺寸代號：d = 桌機 1280×800、m = 手機 390×844
SIZES = ["d", "m"]


def load_config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def expected_outputs(screens: list[str], sizes: list[str]) -> list[str]:
    """capture.mjs 對每個畫面產出的檔案：首屏 png＋量測 json，以及給人看的整頁 png。"""
    names = []
    for screen in screens:
        for size in sizes:
            names += [f"{screen}_{size}.png", f"{screen}_{size}.json", f"{screen}_{size}_full.png"]
    return sorted(names)


def test_ui_review_json_is_valid():
    cfg = load_config()
    assert isinstance(cfg, dict)
    globs = cfg["frontendGlobs"]
    assert isinstance(globs, list) and all(isinstance(g, str) for g in globs)
    assert REQUIRED_GLOBS <= set(globs)
    assert isinstance(cfg["capture"], str)


def test_capture_points_to_existing_script():
    # 契約：不經 shell，依空白切開，在 repo 根目錄執行；{out} 換成輸出資料夾
    argv = shlex.split(load_config()["capture"])
    assert argv[0] == "node"
    assert "{out}" in argv
    script = REPO / argv[1]
    assert script.is_file(), f"capture 指向的腳本不存在：{argv[1]}"
    assert script.resolve().is_relative_to(REPO)
    assert not script.is_symlink()


def test_screens_cover_required_and_script_implements_them():
    cfg = json.loads((VISUAL / "screens.json").read_text(encoding="utf-8"))
    assert REQUIRED_SCREENS <= set(cfg["screens"])
    assert cfg["sizes"] == SIZES
    source = (VISUAL / "capture.mjs").read_text(encoding="utf-8")
    for screen in cfg["screens"]:
        key = rf"""(?m)^\t(?:{re.escape(screen)}|'{re.escape(screen)}'): \{{"""
        assert re.search(key, source), f"capture.mjs 沒有實作畫面 {screen}"


def test_expected_output_file_list():
    cfg = json.loads((VISUAL / "screens.json").read_text(encoding="utf-8"))
    names = expected_outputs(cfg["screens"], cfg["sizes"])
    # 4 個必拍畫面 × 桌機／手機 × （首屏 png、量測 json、整頁 png）
    assert len(names) == len(set(names)) >= 24
    for screen in REQUIRED_SCREENS:
        for size in SIZES:
            assert f"{screen}_{size}.png" in names
            assert f"{screen}_{size}.json" in names
            assert f"{screen}_{size}_full.png" in names
    # 腳本用同一組命名規則寫檔
    source = (VISUAL / "capture.mjs").read_text(encoding="utf-8")
    assert "`${name}_${size}`" in source
    for suffix in (".png", ".json", "_full.png"):
        assert f"`${{prefix}}{suffix}`" in source


def test_playwright_is_not_a_repo_dependency():
    pkg = json.loads((REPO / "frontend" / "package.json").read_text(encoding="utf-8"))
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    assert not [name for name in deps if "playwright" in name or "puppeteer" in name]


def test_capture_output_dir_is_git_ignored():
    ignored = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "tests/ui-visual/out/" in ignored


def test_chart_screens_avoid_fullpage_resize_flicker():
    """ecobite#29：含 Chart.js 圖表的畫面（dashboard）不能用 fullPage:true 拍整頁。

    Chromium 手機模擬下 fullPage 會讓 viewport 暫時縮成 4×4，圖表被縮成 0 寬再還原並重播進場動畫，
    整頁截圖連拍 9 次仍在變動。改用先撐高 viewport 的 fullPageScreenshot；穩定判定不得放寬。
    """
    source = (VISUAL / "capture.mjs").read_text(encoding="utf-8")
    dashboard = re.search(r"(?ms)^\tdashboard: \{.*?^\t\},", source)
    assert dashboard and "growViewport: true" in dashboard.group(0)
    assert "async function fullPageScreenshot(" in source
    # 其他畫面維持原本的 fullPage:true，輸出不變
    assert "{ fullPage: true }" in source
    # 穩定判定不放寬：仍是連續兩張位元組完全相同才存檔，連拍上限不變，失敗仍丟錯
    stable = re.search(r"(?ms)^async function stableScreenshot\(.*?^\}", source)
    assert stable
    body = stable.group(0)
    assert "cur.equals(prev)" in body
    assert "i < 8" in body
    assert "throw new Error(`${path.basename(file)} 連拍 9 次畫面仍在變動`)" in body
