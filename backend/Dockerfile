# 續食雷達（EcoBite）後端映像：Flask + gunicorn，以非 root 使用者執行
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production

WORKDIR /app

# 先裝依賴以利用 layer cache
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 非 root 使用者；instance/ 供預設 SQLite 檔使用（正式環境建議改接 PostgreSQL）
RUN useradd --create-home --uid 10001 ecobite \
    && mkdir -p /app/instance \
    && chown -R ecobite:ecobite /app
USER ecobite

# DATABASE_URL、JWT_SECRET（正式環境必填）、CORS_ORIGINS 皆由環境變數提供，映像內不含任何密鑰
EXPOSE 5000
# entrypoint：先 flask seed（建立資料表；資料庫為空才寫入示範資料），再以 exec 啟動 gunicorn
# （exec 讓 gunicorn 成為 PID 1 以正確接收訊號；平台注入的 $PORT 會生效）
CMD ["./docker-entrypoint.sh"]
