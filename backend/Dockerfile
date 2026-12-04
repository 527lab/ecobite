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
# 用 sh -c 讓平台（如 Render）注入的 $PORT 生效；exec 讓 gunicorn 成為 PID 1 以正確接收訊號
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-5000} --workers ${WEB_CONCURRENCY:-2} wsgi:app"]
