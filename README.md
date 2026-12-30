# 缠论看板 Pro (Python + FastAPI + Vue 3)

前后端分离架构的私有缠论选股、盯盘与 AI 风控系统，专为国内云服务器与本地私有部署设计（无需 VPN，直连行情与 DeepSeek API）。

## 目录结构
- `backend/`：Python 3.12 + FastAPI + SQLite + APScheduler（盘中每 5 分钟自动巡检 + WxPusher 推送 + DeepSeek/Gemini AI 风控官）
- `frontend/`：Vue 3 + Vite + Tailwind CSS + ECharts 5

## 本地运行（Windows）
```powershell
.\start_local.ps1
```
启动后浏览器打开：http://127.0.0.1:8088 （口令在 `.env` 的 `APP_PASSWORD` 中配置）。

## 国内轻量云服务器一键部署（Docker）
1. 将项目目录上传到服务器（连同 `backend/data/chan.db` 即可保留所有持仓、复盘与配置）；
2. 复制配置：`cp .env.example .env`，修改 `APP_PASSWORD` 与 `SESSION_SECRET`；
3. 一键启动：`docker compose up -d --build`；
4. 访问 `http://服务器公网IP:8000`（如已备案并配置 Nginx + HTTPS，将 `.env` 中 `SECURE_COOKIE=true` 后重启即可）。
