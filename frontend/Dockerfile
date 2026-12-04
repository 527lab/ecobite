# 前端靜態服務：先以 Vite 建置，再由 nginx 提供靜態檔，並把 /api 轉給 backend 服務（見 docker-compose.yml）
FROM node:20-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# 預設空字串＝同源呼叫 /api（由 nginx 轉發）；要直連別的後端網址時以 build arg 覆寫
ARG VITE_API_BASE=
ARG VITE_USE_MOCK=0
ENV VITE_API_BASE=$VITE_API_BASE VITE_USE_MOCK=$VITE_USE_MOCK
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
