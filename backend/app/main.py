import asyncio
import json
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .ai import list_available_models, run_ai_analysis, save_ai_config
from .backtest import run_stock_backtest
from .auth import (
    LOCK_HTML,
    MAX_LOGIN_FAILS,
    check_rate_limit,
    clear_login_fail,
    cookie_kwargs,
    is_authenticated,
    record_login_fail,
    should_send_security_alert,
    verify_password,
)
from .config import DEFAULT_ALERT_CONFIG, FRONTEND_DIST_DIR
from .db import (
    get_ai_config,
    get_alert_config,
    get_db,
    get_setting_json,
    init_db,
    prune_alert_logs,
    rows_to_dicts,
    set_setting_json,
)
from .market import (
    analyze_stocks_batch,
    build_multilevel_snapshot,
    close_http_client,
    fetch_quotes_dict,
    get_kline_detail,
    get_market_overview,
    search_stocks_local,
)
from .monitor import is_ashare_trading_day, run_intraday_monitor
from .notify import send_push_notification
from .screener import get_latest_screen, get_screen_job, start_screen_job

scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")
_ai_jobs: dict[str, dict[str, Any]] = {}


async def _auto_snapshot_daily() -> int:
    """Auto-save today's >=80 score screener hits into screen_snapshots for forward tracking."""
    if not await is_ashare_trading_day():
        return 0
    latest = get_latest_screen("m30")
    stocks = (latest or {}).get("stocks") or []
    today = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d")
    saved = 0
    with get_db() as conn:
        for s in stocks:
            sc = int(s.get("tech_score") or 0)
            px = float(s.get("price") or 0)
            code = str(s.get("code") or "").strip()
            if not code or sc < 80 or px <= 0:
                continue
            conn.execute(
                """INSERT INTO screen_snapshots (snap_date, code, name, industry, buy_type, score, entry_price)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(snap_date, code) DO UPDATE SET
                     score=excluded.score, buy_type=excluded.buy_type, entry_price=excluded.entry_price""",
                (today, code, str(s.get("name") or code), str(s.get("ind") or ""), str(s.get("buy_type") or ""), sc, px),
            )
            saved += 1
    return saved


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    scheduler.add_job(
        run_intraday_monitor,
        CronTrigger(day_of_week="mon-fri", hour="9-15", minute="*/5", timezone="Asia/Shanghai"),
        id="chan_intraday_monitor",
        replace_existing=True,
    )
    scheduler.add_job(
        _auto_snapshot_daily,
        CronTrigger(day_of_week="mon-fri", hour="15", minute="8", timezone="Asia/Shanghai"),
        id="chan_daily_snapshot",
        replace_existing=True,
    )
    scheduler.start()
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)
        await close_http_client()


app = FastAPI(title="缠论看板 Pro (FastAPI)", docs_url=None, redoc_url=None, lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=500, compresslevel=6)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _client_ip(request: Request) -> str:
    peer = request.client.host if request.client else "127.0.0.1"
    # Only trust X-Forwarded-For when behind a local reverse proxy (e.g. Nginx on 127.0.0.1)
    if peer in ("127.0.0.1", "::1"):
        xff = request.headers.get("x-forwarded-for")
        if xff:
            return xff.split(",")[0].strip()
    return peer


def _unauth_json() -> JSONResponse:
    return JSONResponse({"error": "Unauthorized"}, status_code=401)


@app.get("/api/health")
async def health():
    return {"ok": True, "engine": "fastapi", "ts": int(time.time())}


@app.post("/api/login")
async def api_login(request: Request):
    ip = _client_ip(request)
    if check_rate_limit(ip):
        return JSONResponse(
            {"ok": False, "error": "尝试次数过多，请 15 分钟后再试"},
            status_code=429,
            headers={"Cache-Control": "no-store"},
        )
    try:
        body = await request.json()
    except Exception:
        body = {}
    pwd = str((body or {}).get("password") or "")
    if not verify_password(pwd):
        fails = record_login_fail(ip)
        await asyncio.sleep(1.0)
        if should_send_security_alert(ip, fails):
            cfg = get_alert_config()
            now_str = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
            title = f"⚠️ 缠论看板安全告警：来源 IP {ip} 连续输错口令 {fails} 次"
            body_txt = (
                f"时间：{now_str}\n"
                f"来源 IP：{ip}\n"
                f"连续失败：{fails}/{MAX_LOGIN_FAILS} 次\n"
                f"状态：{'已触发 15 分钟锁定' if fails >= MAX_LOGIN_FAILS else '持续拦截中（每次强制延时 1 秒）'}"
            )
            asyncio.create_task(send_push_notification(cfg, title, body_txt))
        return JSONResponse(
            {"ok": False, "error": f"访问口令错误（剩余 {max(0, MAX_LOGIN_FAILS - fails)} 次）"},
            status_code=401,
            headers={"Cache-Control": "no-store"},
        )
    clear_login_fail(ip)
    resp = JSONResponse({"ok": True}, headers={"Cache-Control": "no-store"})
    resp.set_cookie(**cookie_kwargs(clear=False))
    return resp


@app.post("/api/logout")
async def api_logout():
    resp = JSONResponse({"ok": True})
    resp.set_cookie(**cookie_kwargs(clear=True))
    return resp


@app.get("/api/bootstrap")
async def api_bootstrap(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    with get_db() as conn:
        holdings = rows_to_dicts(conn.execute("SELECT * FROM holdings ORDER BY updated_at DESC").fetchall())
        watchlist = rows_to_dicts(conn.execute("SELECT * FROM watchlist ORDER BY created_at DESC").fetchall())
        trades = rows_to_dicts(conn.execute("SELECT * FROM trades ORDER BY sell_date DESC, created_at DESC").fetchall())
        logs = rows_to_dicts(conn.execute("SELECT * FROM alert_logs ORDER BY id DESC LIMIT 10").fetchall())
    period = get_setting_json("period", "m30")
    if period not in ("m30", "m15"):
        period = "m30"
    return {
        "holdings": holdings,
        "watchlist": watchlist,
        "trades": trades,
        "period": period,
        "alert_config": get_alert_config(),
        "ai_config": get_ai_config(),
        "alert_logs": logs,
    }


@app.put("/api/holdings")
async def api_upsert_holding(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    code = str(b.get("code") or "").strip()
    if not code:
        return JSONResponse({"error": "缺少股票代码"}, status_code=400)
    with get_db() as conn:
        conn.execute(
            """INSERT INTO holdings (code, name, industry, market, cost_price, shares, note, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
               ON CONFLICT(code) DO UPDATE SET
                 name=excluded.name, industry=excluded.industry, market=excluded.market,
                 cost_price=excluded.cost_price, shares=excluded.shares, note=excluded.note, updated_at=datetime('now')""",
            (
                code,
                str(b.get("name") or code),
                str(b.get("industry") or ""),
                str(b.get("market") or ""),
                float(b.get("cost_price") or 0),
                max(0, round(float(b.get("shares") or 0))),
                str(b.get("note") or ""),
            ),
        )
    return {"ok": True}


@app.delete("/api/holdings/{code}")
async def api_delete_holding(code: str, request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    with get_db() as conn:
        conn.execute("DELETE FROM holdings WHERE code = ?", (code,))
    return {"ok": True}


@app.put("/api/watchlist")
async def api_upsert_watch(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    code = str(b.get("code") or "").strip()
    if not code:
        return JSONResponse({"error": "缺少股票代码"}, status_code=400)
    with get_db() as conn:
        conn.execute(
            """INSERT INTO watchlist (code, name, industry, market, note)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(code) DO UPDATE SET name=excluded.name, industry=excluded.industry, market=excluded.market, note=excluded.note""",
            (code, str(b.get("name") or code), str(b.get("industry") or ""), str(b.get("market") or ""), str(b.get("note") or "")),
        )
    return {"ok": True}


@app.delete("/api/watchlist/{code}")
async def api_delete_watch(code: str, request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    with get_db() as conn:
        conn.execute("DELETE FROM watchlist WHERE code = ?", (code,))
    return {"ok": True}


@app.post("/api/trades")
async def api_save_trade(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    t = await request.json()
    code = str(t.get("code") or "").strip()
    if not code:
        return JSONResponse({"error": "缺少股票代码"}, status_code=400)
    tid = str(t.get("id") or f"tr_{int(time.time() * 1000)}_{secrets.token_hex(3)}")
    bp = float(t.get("buy_price") or 0)
    sp = float(t.get("sell_price") or 0)
    sh = max(0, round(float(t.get("shares") or 0)))
    pnl_pct = round(((sp - bp) / bp) * 100.0, 2) if bp > 0 else 0.0
    pnl_amt = round((sp - bp) * sh, 2)
    with get_db() as conn:
        conn.execute(
            """INSERT INTO trades (id, code, name, industry, market, buy_date, sell_date, buy_price, sell_price, shares, pnl_amount, pnl_pct, buy_signal, sell_signal, discipline, note)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 code=excluded.code, name=excluded.name, industry=excluded.industry, market=excluded.market,
                 buy_date=excluded.buy_date, sell_date=excluded.sell_date, buy_price=excluded.buy_price, sell_price=excluded.sell_price,
                 shares=excluded.shares, pnl_amount=excluded.pnl_amount, pnl_pct=excluded.pnl_pct,
                 buy_signal=excluded.buy_signal, sell_signal=excluded.sell_signal, discipline=excluded.discipline, note=excluded.note""",
            (
                tid,
                code,
                str(t.get("name") or code),
                str(t.get("industry") or ""),
                str(t.get("market") or ""),
                str(t.get("buy_date") or ""),
                str(t.get("sell_date") or ""),
                bp,
                sp,
                sh,
                pnl_amt,
                pnl_pct,
                str(t.get("buy_signal") or ""),
                str(t.get("sell_signal") or ""),
                str(t.get("discipline") or ""),
                str(t.get("note") or ""),
            ),
        )
    return {"ok": True, "id": tid, "pnl_amount": pnl_amt, "pnl_pct": pnl_pct}


@app.post("/api/snapshots/capture")
async def api_capture_snapshots(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    saved = await _auto_snapshot_daily()
    return {"ok": True, "saved": saved}


@app.get("/api/snapshots/track")
async def api_track_snapshots(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    with get_db() as conn:
        rows = rows_to_dicts(
            conn.execute(
                "SELECT * FROM screen_snapshots ORDER BY snap_date DESC, score DESC LIMIT 300"
            ).fetchall()
        )
    codes = list({r["code"] for r in rows})
    quotes = await fetch_quotes_dict(codes, is_raw_symbol=False) if codes else {}
    items = []
    for r in rows:
        q = quotes.get(r["code"]) or {}
        cur_px = float(q.get("price") or 0)
        ep = float(r.get("entry_price") or 0)
        pnl_pct = round((cur_px / ep - 1.0) * 100.0, 2) if (ep > 0 and cur_px > 0) else 0.0
        items.append({**r, "cur_price": cur_px, "pnl_pct": pnl_pct})

    def _sum(sub: list[dict[str, Any]]) -> dict[str, Any]:
        valid = [x for x in sub if x["cur_price"] > 0]
        n = len(valid)
        if not n:
            return {"n": 0, "win_rate": 0.0, "avg_pnl": 0.0}
        wins = sum(1 for x in valid if x["pnl_pct"] > 0)
        return {
            "n": n,
            "win_rate": round(wins / n * 100.0, 1),
            "avg_pnl": round(sum(x["pnl_pct"] for x in valid) / n, 2),
        }

    return {
        "ok": True,
        "items": items,
        "summary": {
            "all_80": _sum(items),
            "top_85": _sum([x for x in items if (x.get("score") or 0) >= 85]),
        },
    }


@app.delete("/api/trades/{tid}")
async def api_delete_trade(tid: str, request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    with get_db() as conn:
        conn.execute("DELETE FROM trades WHERE id = ?", (tid,))
    return {"ok": True}


@app.put("/api/settings/period")
async def api_save_period(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    p = "m15" if b.get("period") == "m15" else "m30"
    set_setting_json("period", p)
    return {"ok": True, "period": p}


@app.get("/api/settings/alerts")
async def api_get_alerts(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    return get_alert_config()


@app.put("/api/settings/alerts")
async def api_save_alerts(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    ch = str(b.get("channel") or "wxpusher")
    if ch not in ("wxpusher", "pushplus", "serverchan", "feishu", "dingtalk", "bark", "webhook"):
        ch = "wxpusher"
    clean = {
        **DEFAULT_ALERT_CONFIG,
        "enabled": bool(b.get("enabled")),
        "channel": ch,
        "token": str(b.get("token") or "").strip()[:300],
        "webhook_url": str(b.get("webhook_url") or "").strip()[:500],
        "period": "m15" if b.get("period") == "m15" else "m30",
        "alert_sell": b.get("alert_sell", True) is not False,
        "alert_highwin": b.get("alert_highwin", True) is not False,
        "min_score": max(60, min(95, int(b.get("min_score") or 80))),
        "cooldown_min": max(5, min(720, int(b.get("cooldown_min") or 60))),
    }
    set_setting_json("alert_config", clean)
    return {"ok": True, "alert_config": clean}


@app.post("/api/alerts/test")
async def api_test_alert(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    cfg = {**get_alert_config(), **(b or {})}
    cst = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
    ok, err = await send_push_notification(
        cfg,
        "缠论系统 (FastAPI) · 测试推送成功",
        f"你的盘中盯盘推送通道已连通！\n\n- 渠道：`{cfg.get('channel')}`\n- 周期：{'15分钟' if cfg.get('period') == 'm15' else '30分钟'}\n- 时间：{cst} (北京时间)",
    )
    with get_db() as conn:
        conn.execute(
            """INSERT INTO alert_logs (code, name, signal_type, signal_text, score, price, channel, pushed_ok, error_msg)
               VALUES ('TEST', '连通性测试', 'TEST', '手动发送测试推送', NULL, NULL, ?, ?, ?)""",
            (cfg.get("channel", ""), 1 if ok else 0, err),
        )
    prune_alert_logs(10)
    return {"ok": ok, "error": err}


@app.post("/api/alerts/run")
async def api_run_alert(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    summary = await run_intraday_monitor(force=True)
    return {"ok": True, **summary}


@app.get("/api/alerts/logs")
async def api_alert_logs(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    with get_db() as conn:
        logs = rows_to_dicts(conn.execute("SELECT * FROM alert_logs ORDER BY id DESC LIMIT 10").fetchall())
    return {"logs": logs}


@app.get("/api/settings/ai")
async def api_get_ai(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    return get_ai_config()


@app.put("/api/settings/ai")
async def api_save_ai(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    saved = save_ai_config(b or {})
    return {"ok": True, "ai_config": saved}


@app.post("/api/ai/models")
async def api_ai_models(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    res = await list_available_models(b or None)
    return JSONResponse(res, status_code=200 if res.get("ok") else 400)


@app.post("/api/ai/test")
async def api_ai_test(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    res = await run_ai_analysis("test", {}, b or None)
    return JSONResponse(res, status_code=200 if res.get("ok") else 400)


@app.post("/api/ai/analyze")
async def api_ai_analyze(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    mode = b.get("mode") if b.get("mode") in ("holdings", "stock", "journal") else "holdings"
    res = await run_ai_analysis(mode, b.get("payload") or {})
    return JSONResponse(res, status_code=200 if res.get("ok") else 400)


@app.post("/api/ai/start")
async def api_ai_start(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    mode = b.get("mode") if b.get("mode") in ("holdings", "stock", "journal") else "holdings"
    job_id = f"{int(time.time())}_{secrets.token_hex(4)}"

    # Purge jobs older than 15 minutes
    cutoff = time.time() - 900
    for k in [k for k, v in _ai_jobs.items() if v.get("_ts", 0) < cutoff]:
        _ai_jobs.pop(k, None)

    _ai_jobs[job_id] = {"status": "pending", "_ts": time.time()}

    async def _worker():
        payload = dict(b.get("payload") or {})
        if mode == "holdings" and not payload.get("holdings"):
            with get_db() as conn:
                h_list = rows_to_dicts(conn.execute("SELECT * FROM holdings ORDER BY updated_at DESC").fetchall())
            overview, quotes = await asyncio.gather(
                get_market_overview("m30"),
                fetch_quotes_dict([h["code"] for h in h_list], is_raw_symbol=False),
            )
            snaps = await asyncio.gather(*(build_multilevel_snapshot(h["code"], float(h.get("cost_price") or 0)) for h in h_list))
            items = []
            total_pnl = 0.0
            for h, snap in zip(h_list, snaps):
                q = quotes.get(h["code"]) or {}
                px = float(q.get("price") or (snap.get("m30") or {}).get("price") or 0)
                cost = float(h.get("cost_price") or 0)
                sh = int(h.get("shares") or 0)
                pnl_pct = round(((px - cost) / cost) * 100.0, 2) if cost > 0 and px > 0 else 0.0
                if cost > 0 and px > 0:
                    total_pnl += (px - cost) * sh
                items.append({
                    "code": h["code"], "name": h["name"], "industry": h.get("industry", ""),
                    "price": px, "today_pct": q.get("pct_chg", 0), "cost_price": cost, "shares": sh, "pnl_pct": pnl_pct,
                    **snap,
                })
            payload = {
                "market_thermometer": overview["thermo"]["text"],
                "indices": overview["indices"],
                "total_floating_pnl_yuan": round(total_pnl),
                "holdings": items,
            }
        elif mode == "stock" and payload.get("code") and not payload.get("m30"):
            snap = await build_multilevel_snapshot(str(payload["code"]), float(payload.get("cost_price") or 0))
            payload.update(snap)

        res = await run_ai_analysis(mode, payload)
        _ai_jobs[job_id] = {"status": "done" if res.get("ok") else "error", **res, "_ts": time.time()}

    asyncio.create_task(_worker())
    return {"ok": True, "job_id": job_id}


@app.get("/api/ai/job/{job_id}")
async def api_ai_job(job_id: str, request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    job = _ai_jobs.get(job_id)
    if not job:
        return JSONResponse({"status": "error", "error": "任务已过期，请点击重算"}, status_code=404)
    return {k: v for k, v in job.items() if k != "_ts"}


@app.get("/api/backtest/{code}")
async def api_backtest(
    code: str,
    request: Request,
    period: str = "m30",
    mode: str = "buy23",
    is_index: bool = False,
):
    if not is_authenticated(request):
        return _unauth_json()
    p = period if period in ("day", "m30", "m15") else "m30"
    m = mode if mode in ("buy23", "high_win", "all") else "buy23"
    return await run_stock_backtest(code, p, m, is_index)


@app.get("/api/market/overview")
async def api_market_overview(request: Request, period: str = "m30"):
    if not is_authenticated(request):
        return _unauth_json()
    p = "m15" if period == "m15" else "m30"
    return await get_market_overview(p)


@app.get("/api/stocks/search")
async def api_stocks_search(request: Request, q: str = "", limit: int = 10):
    if not is_authenticated(request):
        return _unauth_json()
    return {"items": search_stocks_local(q, max(1, min(30, limit)))}


@app.post("/api/analyze/batch")
async def api_analyze_batch(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    p = "m15" if b.get("period") == "m15" else "m30"
    return await analyze_stocks_batch(b.get("items") or [], p)


@app.get("/api/kline/{code}")
async def api_kline_detail(
    request: Request,
    code: str,
    period: str = "m30",
    cost_price: float = 0.0,
    is_index: bool = False,
    count: int = 0,
):
    if not is_authenticated(request):
        return _unauth_json()
    p = period if period in ("m30", "m15", "day") else "m30"
    res = await get_kline_detail(code, p, cost_price, is_index, count)
    return JSONResponse(res, status_code=200 if res.get("ok") else 404)


@app.post("/api/screen/start")
async def api_screen_start(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    b = await request.json()
    period = "m15" if b.get("period") == "m15" else "m30"
    strict_daily = b.get("strict_daily", True) is not False
    sector_filter = str(b.get("sector_filter") or "chan_sectors")
    job_id = start_screen_job(period, strict_daily, sector_filter)
    return {"ok": True, "job_id": job_id}


@app.get("/api/screen/status/{job_id}")
async def api_screen_status(job_id: str, request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    job = get_screen_job(job_id)
    if not job:
        return JSONResponse({"status": "error", "error": "选股任务已过期，请重新点击一键选股"}, status_code=404)
    return job


@app.get("/api/screen/latest")
async def api_screen_latest(request: Request, period: str = "m30"):
    if not is_authenticated(request):
        return _unauth_json()
    p = "m15" if period == "m15" else "m30"
    return get_latest_screen(p) or {"status": "empty", "stocks": [], "scanned": 0, "scope": ""}


@app.get("/api/export")
async def api_export(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    with get_db() as conn:
        return {
            "v": 2,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "holdings": rows_to_dicts(conn.execute("SELECT * FROM holdings ORDER BY updated_at DESC").fetchall()),
            "watchlist": rows_to_dicts(conn.execute("SELECT * FROM watchlist ORDER BY created_at DESC").fetchall()),
            "trades": rows_to_dicts(conn.execute("SELECT * FROM trades ORDER BY sell_date DESC").fetchall()),
        }


@app.post("/api/import")
async def api_import(request: Request):
    if not is_authenticated(request):
        return _unauth_json()
    p = await request.json()
    h_cnt = w_cnt = t_cnt = 0
    with get_db() as conn:
        for h in (p.get("holdings") or [])[:200]:
            code = str(h.get("code") or "").strip()
            if not code:
                continue
            conn.execute(
                """INSERT INTO holdings (code, name, industry, market, cost_price, shares, note, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
                   ON CONFLICT(code) DO UPDATE SET name=excluded.name, industry=excluded.industry, cost_price=excluded.cost_price, shares=excluded.shares, updated_at=datetime('now')""",
                (code, str(h.get("name") or code), str(h.get("industry") or h.get("ind") or ""), str(h.get("market") or ""), float(h.get("cost_price") or h.get("cost") or 0), int(h.get("shares") or 0), str(h.get("note") or "")),
            )
            h_cnt += 1
        for w in (p.get("watchlist") or [])[:500]:
            code = str(w.get("code") or "").strip()
            if not code:
                continue
            conn.execute(
                """INSERT INTO watchlist (code, name, industry, market, note) VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(code) DO UPDATE SET name=excluded.name, industry=excluded.industry, note=excluded.note""",
                (code, str(w.get("name") or code), str(w.get("industry") or w.get("ind") or ""), str(w.get("market") or ""), str(w.get("note") or "")),
            )
            w_cnt += 1
        for t in (p.get("trades") or p.get("journal") or [])[:1000]:
            code = str(t.get("code") or "").strip()
            if not code:
                continue
            tid = str(t.get("id") or f"imp_{code}_{t.get('sell_date', '')}_{secrets.token_hex(2)}")
            bp, sp, sh = float(t.get("buy_price") or 0), float(t.get("sell_price") or 0), int(t.get("shares") or 0)
            pnl_pct = round(((sp - bp) / bp) * 100.0, 2) if bp > 0 else float(t.get("pnl_pct") or 0)
            pnl_amt = round((sp - bp) * sh, 2) if sh > 0 else float(t.get("pnl_amount") or 0)
            conn.execute(
                """INSERT INTO trades (id, code, name, industry, market, buy_date, sell_date, buy_price, sell_price, shares, pnl_amount, pnl_pct, buy_signal, sell_signal, note)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET sell_signal=excluded.sell_signal, industry=excluded.industry, note=excluded.note""",
                (
                    tid, code, str(t.get("name") or code), str(t.get("industry") or t.get("ind") or ""), str(t.get("market") or ""),
                    str(t.get("buy_date") or ""), str(t.get("sell_date") or ""), bp, sp, sh, pnl_amt, pnl_pct,
                    str(t.get("buy_signal") or ""), str(t.get("sell_signal") or t.get("reason") or ""), str(t.get("note") or ""),
                ),
            )
            t_cnt += 1
    return {"ok": True, "imported": {"holdings": h_cnt, "watchlist": w_cnt, "trades": t_cnt}}


# Serve built Vue 3 frontend (behind password gate)
@app.get("/{full_path:path}")
async def serve_spa(full_path: str, request: Request):
    if full_path in ("manifest.webmanifest", "sw.js", "icon-192.png", "icon-512.png"):
        f = FRONTEND_DIST_DIR / full_path
        if f.is_file():
            return FileResponse(f)

    if not is_authenticated(request):
        return HTMLResponse(LOCK_HTML, headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})

    if FRONTEND_DIST_DIR.is_dir():
        target = FRONTEND_DIST_DIR / full_path
        if full_path and target.is_file() and FRONTEND_DIST_DIR.resolve() in target.resolve().parents:
            headers = {"Cache-Control": "private, max-age=31536000, immutable"} if full_path.startswith("assets/") else {"Cache-Control": "private, max-age=3600"}
            return FileResponse(target, headers=headers)
        index_file = FRONTEND_DIST_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(index_file, headers={"Cache-Control": "no-store"})

    return HTMLResponse("<h3>前端尚未构建，请先在 frontend 目录运行 npm run build</h3>", status_code=503)
