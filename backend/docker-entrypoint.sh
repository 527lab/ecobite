#!/bin/sh
# 啟動前：一律建立資料表（create_all 可重複執行）；AUTO_SEED=1 時再寫入示範資料（資料庫已有資料會略過）。
# 正式營運請不要設 AUTO_SEED，以免空資料庫重啟時又寫入公開密碼的示範帳號。
set -e
python - <<'PY'
from app import create_app
from app.extensions import db

app = create_app()
with app.app_context():
    db.create_all()
PY
if [ "${AUTO_SEED:-0}" = "1" ]; then
    flask --app wsgi seed
fi
exec gunicorn --bind "0.0.0.0:${PORT:-5000}" --workers "${WEB_CONCURRENCY:-2}" wsgi:app
