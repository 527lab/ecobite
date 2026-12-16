#!/usr/bin/env bash
# 產生交件用原始碼壓縮檔：dist/惜食先鋒隊＿續食雷達EcoBite＿SourceCode.zip
# 用法：bash scripts/package.sh
# 以 git archive 打包「已提交（HEAD）」的檔案，因此天生不含 node_modules、.venv、dist、資料庫、.env 等
# 被 .gitignore 排除的東西；檔案清單的排除規則再多一層保險。需要 git 與 python3（驗證用）。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# 檔名含全形底線（U+FF3F，UTF-8 位元組 EF BC BF）：用 printf 產生，不受 locale／編輯器影響
SEP="$(printf '\xef\xbc\xbf')"
TEAM="惜食先鋒隊"
PROJECT="續食雷達EcoBite"
ZIP_NAME="${TEAM}${SEP}${PROJECT}${SEP}SourceCode.zip"
OUT_DIR="$ROOT/dist"
OUT="$OUT_DIR/$ZIP_NAME"

# 大小上限（位元組）：超過視為異常
MAX_BYTES=$((20 * 1024 * 1024))

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "錯誤：請在 git 工作目錄內執行。" >&2
  exit 1
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "警告：有尚未提交的修改，zip 只包含已提交（HEAD）的內容。" >&2
fi

mkdir -p "$OUT_DIR"
rm -f "$OUT"
PREFIX="ecobite/"

# 檔案清單直接從 HEAD 的 tree 讀（不是 index），以 NUL 分隔、以陣列傳給 git archive，
# 所以路徑含空白或萬用字元也安全。即使被誤提交，下列路徑也不打包（.env.example 例外）。
mapfile -d '' -t FILES < <(
  git ls-tree -r --name-only -z HEAD | python3 -I -c '
import re
import sys

excluded = re.compile(
    r"(^|/)(node_modules|\.venv|venv|dist|instance|secrets|__pycache__|\.git|\.claude)/"
    r"|(^|/)\.env($|\.(?!example$))"
    r"|\.(db|sqlite3?|zip)$",
    re.IGNORECASE,
)
for name in sys.stdin.buffer.read().split(b"\0"):
    path = name.decode("utf-8")
    if path and not excluded.search(path):
        sys.stdout.write(path + "\0")
'
)
if [ "${#FILES[@]}" -eq 0 ]; then
  echo "錯誤：沒有可打包的檔案（HEAD 是空的？）" >&2
  exit 1
fi
git -c core.quotepath=false archive --format=zip --prefix="$PREFIX" -o "$OUT" HEAD -- "${FILES[@]}"

echo "已產生：$OUT"
echo
echo "== zip 內容 =="
python3 -I -m zipfile -l "$OUT"

echo
echo "== 檢查 =="
python3 -I - "$OUT" "$MAX_BYTES" <<'PY'
import os
import re
import sys
import zipfile

path, max_bytes = sys.argv[1], int(sys.argv[2])
bad_name = re.compile(
    r"(^|/)(\.env($|\.(?!example$))|id_rsa|id_ed25519|[^/]*\.(pem|key|p12|pfx|db|sqlite3?|zip))$"
    r"|(^|/)(node_modules|\.venv|venv|dist|instance|secrets|\.git|\.claude)/",
    re.IGNORECASE,
)
secret_content = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"
    rb"|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{32,}|xox[baprs]-[A-Za-z0-9-]{10,}"
)
problems = []
with zipfile.ZipFile(path) as zf:
    infos = zf.infolist()
    for info in infos:
        if bad_name.search(info.filename):
            problems.append(f"不該出現的檔案：{info.filename}")
        if not info.is_dir() and info.file_size < 2_000_000 and secret_content.search(zf.read(info)):
            problems.append(f"疑似金鑰內容：{info.filename}")
    names = {i.filename for i in infos}
    for required in ("ecobite/README.md", "ecobite/docs/API.md", "ecobite/backend/wsgi.py"):
        if required not in names:
            problems.append(f"缺少必要檔案：{required}")
size = os.path.getsize(path)
print(f"檔案數：{len(infos)}　大小：{size / 1024:.1f} KiB")
if size > max_bytes:
    problems.append(f"zip 過大：{size} bytes（上限 {max_bytes}）")
if problems:
    print("檢查失敗：")
    for p in problems:
        print(" -", p)
    sys.exit(1)
print("檢查通過：無金鑰類／資料庫／依賴目錄檔案，大小合理。")
PY
