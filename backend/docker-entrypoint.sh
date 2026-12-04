#!/bin/sh
# 啟動前先建立資料表並（資料庫為空時）寫入示範資料；seed 可重複執行，已有資料會略過
set -e
flask --app wsgi seed
exec gunicorn --bind "0.0.0.0:${PORT:-5000}" --workers "${WEB_CONCURRENCY:-2}" wsgi:app
