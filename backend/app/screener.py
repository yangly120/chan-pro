import asyncio
import json
import re
import secrets
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx

from .chan_core import analyze_chan_full, calc_continuation_indicator, calc_tech_score
from .config import FRONTEND_DIST_DIR, PROJECT_ROOT
from .monitor import to_symbol

_stock_list_cache: list[dict[str, Any]] | None = None
_quotes_cache: dict[str, Any] = {"ts": 0.0, "quotes": {}, "sectors": [], "ind_by_code": {}}
_quotes_lock = asyncio.Lock()
_sector_chan_cache: dict[str, dict[str, Any]] = {}
_screen_jobs: dict[str, dict[str, Any]] = {}
_latest_results: dict[str, dict[str, Any]] = {}


def load_stock_list() -> list[dict[str, Any]]:
    global _stock_list_cache
    if _stock_list_cache is not None:
        return _stock_list_cache
    candidates = [
        FRONTEND_DIST_DIR / "stock_list.json",
        PROJECT_ROOT / "frontend" / "public" / "stock_list.json",
    ]
    for p in candidates:
        if p.is_file():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                _stock_list_cache = data
                return data
    _stock_list_cache = []
    return []


async def _fetch_kline(client: httpx.AsyncClient, code: str, period: str, count: int) -> list[dict[str, Any]]:
    sym = to_symbol(code)
    url = (
        f"https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get?param={sym},day,,,{count},qfq"
        if period == "day"
        else f"https://ifzq.gtimg.cn/appstock/app/kline/mkline?param={sym},{period},,{count}"
    )
    raw = []
    for attempt in range(2):
        try:
            res = await client.get(url)
            if res.is_success:
                j = res.json()
                root = (j.get("data") or {}).get(sym) or {}
                raw = (root.get("qfqday") or root.get("day") or []) if period == "day" else (root.get(period) or [])
                if raw:
                    break
        except Exception:
            if attempt == 0:
                await asyncio.sleep(0.15)

    bars: list[dict[str, Any]] = []
    for r in raw:
        if not isinstance(r, list) or len(r) < 6:
            continue
        try:
            o, c, h, l, v = float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])
        except (ValueError, TypeError):
            continue
        if c > 0:
            bars.append({"date": str(r[0]), "open": o, "close": c, "high": h, "low": l, "vol": v})
    return bars


async def _fetch_all_quotes(client: httpx.AsyncClient, force: bool = False) -> dict[str, Any]:
    now = time.time()
    if not force and _quotes_cache["quotes"] and now - _quotes_cache["ts"] < 120:
        return _quotes_cache
    async with _quotes_lock:
        now = time.time()
        if not force and _quotes_cache["quotes"] and now - _quotes_cache["ts"] < 120:
            return _quotes_cache
        return await _fetch_all_quotes_unlocked(client)


async def _fetch_all_quotes_unlocked(client: httpx.AsyncClient) -> dict[str, Any]:
    now = time.time()

    stock_list = load_stock_list()
    ind_by_code = {s["code"]: (s.get("ind") or "") for s in stock_list if s.get("code")}
    codes = [s["code"] for s in stock_list if s.get("code") and str(s["code"]).startswith(("6", "0", "3"))]

    quotes: dict[str, dict[str, Any]] = {}
    batches = [codes[i : i + 80] for i in range(0, len(codes), 80)]
    sem = asyncio.Semaphore(14)

    async def _fetch_batch(batch: list[str]) -> None:
        syms = ",".join(to_symbol(c) for c in batch)
        async with sem:
            try:
                res = await client.get(f"https://qt.gtimg.cn/q={syms}")
                if not res.is_success:
                    return
                txt = res.content.decode("gbk", errors="ignore")
                for line in txt.split(";"):
                    m = re.search(r'v_([a-z]{2}\d{6})="([^"]+)"', line)
                    if not m:
                        continue
                    p = m.group(2).split("~")
                    if len(p) < 46:
                        continue
                    code = m.group(1)[2:]
                    try:
                        price = float(p[3])
                        pct = float(p[32])
                        amt_wan = float(p[37]) if p[37] else 0.0
                        mcap = float(p[45]) if len(p) > 45 and p[45] else 0.0
                    except ValueError:
                        continue
                    if price > 0:
                        quotes[code] = {
                            "code": code,
                            "name": p[1] or code,
                            "price": price,
                            "pct_chg": pct,
                            "amount_yi": round(amt_wan / 10000.0, 2),
                            "mcap_yi": round(mcap, 1),
                        }
            except Exception:
                return

    await asyncio.gather(*(_fetch_batch(b) for b in batches))

    # Aggregate sectors
    sec_agg: dict[str, dict[str, Any]] = defaultdict(lambda: {"name": "", "count": 0, "amount_yi": 0.0, "pct_sum": 0.0})
    for q in quotes.values():
        ind = ind_by_code.get(q["code"], "")
        if not ind or "ST" in q["name"] or "退" in q["name"]:
            continue
        s = sec_agg[ind]
        s["name"] = ind
        s["count"] += 1
        s["amount_yi"] += q["amount_yi"]
        s["pct_sum"] += q["pct_chg"]

    sectors = []
    for s in sec_agg.values():
        if s["count"] >= 2:
            sectors.append(
                {
                    "name": s["name"],
                    "count": s["count"],
                    "amount_yi": round(s["amount_yi"], 2),
                    "avg_pct": round(s["pct_sum"] / s["count"], 2),
                }
            )
    sectors.sort(key=lambda x: x["avg_pct"], reverse=True)

    _quotes_cache["ts"] = now
    _quotes_cache["quotes"] = quotes
    _quotes_cache["sectors"] = sectors
    _quotes_cache["ind_by_code"] = ind_by_code
    return _quotes_cache


async def _build_sector_kline(
    client: httpx.AsyncClient,
    sector_name: str,
    quotes: dict[str, dict[str, Any]],
    ind_by_code: dict[str, str],
    period: str,
    member_limit: int = 3,
) -> list[dict[str, Any]]:
    members = [
        q
        for q in quotes.values()
        if ind_by_code.get(q["code"]) == sector_name and "ST" not in q["name"] and "退" not in q["name"]
    ]
    members.sort(key=lambda a: a["mcap_yi"] * 0.6 + a["amount_yi"] * 25.0, reverse=True)
    members = members[:member_limit]
    if not members:
        return []

    series = await asyncio.gather(*(_fetch_kline(client, m["code"], period, 240) for m in members))
    valid = [bars for bars in series if len(bars) >= 40]
    if not valid:
        return []

    date_cnt: dict[str, int] = defaultdict(int)
    for bars in valid:
        for b in bars:
            date_cnt[b["date"]] += 1
    min_freq = max(1, (len(valid) * 3 + 4) // 5)
    dates = sorted(dt for dt, cnt in date_cnt.items() if cnt >= min_freq)
    if len(dates) < 40:
        return []

    maps = []
    for bars in valid:
        mp = {b["date"]: b for b in bars}
        base = bars[0]["close"]
        for dt in dates:
            if dt in mp:
                base = mp[dt]["close"]
                break
        maps.append((mp, base if base > 0 else 1.0))

    composite = []
    for dt in dates:
        o_sum = c_sum = h_sum = l_sum = v_sum = 0.0
        cnt = 0
        for mp, base in maps:
            b = mp.get(dt)
            if not b:
                continue
            sc = 1000.0 / base
            o_sum += b["open"] * sc
            c_sum += b["close"] * sc
            h_sum += b["high"] * sc
            l_sum += b["low"] * sc
            v_sum += b["vol"]
            cnt += 1
        if cnt > 0:
            composite.append(
                {
                    "date": dt,
                    "open": round(o_sum / cnt, 2),
                    "close": round(c_sum / cnt, 2),
                    "high": round(h_sum / cnt, 2),
                    "low": round(l_sum / cnt, 2),
                    "vol": v_sum,
                }
            )
    return composite


async def _run_screen_job(job_id: str, period: str, require_resonance: bool, sector_filter: str) -> None:
    job = _screen_jobs[job_id]
    try:
        async with httpx.AsyncClient(timeout=12.0, limits=httpx.Limits(max_connections=40, max_keepalive_connections=20)) as client:
            job["msg"] = "Python 后端正在并发拉取全市场行情与行业板块..."
            job["pct"] = 10
            sec_data = await _fetch_all_quotes(client, force=False)
            quotes = sec_data["quotes"]
            sectors = sec_data["sectors"]
            ind_by_code = sec_data["ind_by_code"]

            allowed_sectors: set[str] | None = None
            sector_chan_tag: dict[str, str] = {}
            scope_label = "全市场活跃股"

            if sector_filter == "chan_sectors":
                cached = _sector_chan_cache.get(period)
                if cached and time.time() - cached["ts"] < 300:
                    passed = list(cached["passed"])
                    sector_chan_tag.update(cached["tags"])
                else:
                    all_secs = sorted(sectors, key=lambda x: x["amount_yi"], reverse=True)
                    job["msg"] = f"Python 后端正在扫描全部 {len(all_secs)} 个行业板块缠论结构..."
                    job["pct"] = 18
                    passed = []
                    sec_sem = asyncio.Semaphore(10)
                    s_done = 0

                    async def _scan_sec(sec: dict[str, Any]) -> None:
                        nonlocal s_done
                        async with sec_sem:
                            bars = await _build_sector_kline(client, sec["name"], quotes, ind_by_code, period, 3)
                        sa = analyze_chan_full(bars, period, 0.0, include_chart=False)
                        s_done += 1
                        if s_done % 8 == 0 or s_done == len(all_secs):
                            job["msg"] = f"正在扫描行业缠论中枢与买点 ({s_done}/{len(all_secs)})..."
                            job["pct"] = 18 + round(24 * s_done / max(len(all_secs), 1))
                        if not sa or sa["top_div"] or sa["sell_level"] == "danger":
                            return
                        if sa["buy_type"] in ("三买", "二买") or sa["price"] > sa["zhongshu"]["zg"]:
                            passed.append(sec["name"])
                            sector_chan_tag[sec["name"]] = (
                                f"板块{sa['buy_type']}" if sa["buy_type"] in ("三买", "二买") else "板块中枢之上"
                            )

                    await asyncio.gather(*(_scan_sec(s) for s in all_secs))
                    _sector_chan_cache[period] = {"ts": time.time(), "passed": list(passed), "tags": dict(sector_chan_tag)}

                if passed:
                    allowed_sectors = set(passed)
                    scope_label = f"全行业筛出 {len(passed)} 个缠论达标板块"
                else:
                    allowed_sectors = {s["name"] for s in sectors[:10]}
                    scope_label = "今日强势前10板块(兜底)"
            elif sector_filter == "top10":
                allowed_sectors = {s["name"] for s in sectors[:10]}
                scope_label = "今日强势前10板块"

            active = [
                q
                for q in quotes.values()
                if q["price"] > 0
                and "ST" not in q["name"]
                and "退" not in q["name"]
                and q["amount_yi"] >= 0.3
                and (allowed_sectors is None or ind_by_code.get(q["code"]) in allowed_sectors)
            ]
            active.sort(key=lambda x: x["amount_yi"], reverse=True)
            scan_pool = active[:500] if allowed_sectors is None else active

            job["msg"] = f"Python 后端正在高并发扫描{scope_label}下的全部个股 (共 {len(scan_pool)} 只)..."
            job["pct"] = 42

            hits: list[dict[str, Any]] = []
            stock_sem = asyncio.Semaphore(20)
            done = 0

            async def _scan_stock(q: dict[str, Any]) -> None:
                nonlocal done
                async with stock_sem:
                    bars = await _fetch_kline(client, q["code"], period, 240)
                    a = analyze_chan_full(bars, period, 0.0, include_chart=False)
                    if a and a.get("buy_type"):
                        daily_tag = ""
                        pass_res = True
                        if period != "day":
                            d_bars = await _fetch_kline(client, q["code"], "day", 180)
                            da = analyze_chan_full(d_bars, "day", 0.0, include_chart=False)
                            daily_ok = bool(da and da["sell_level"] != "danger" and not da["top_div"])
                            if not daily_ok:
                                if require_resonance:
                                    pass_res = False
                            elif a["buy_type"] in ("三买", "二买"):
                                if da["price"] < da["zhongshu"]["zd"]:
                                    if require_resonance:
                                        pass_res = False
                                else:
                                    daily_tag = "日线中枢之上·强共振" if da["price"] > da["zhongshu"]["zg"] else "日线中枢内·稳健共振"
                            else:
                                daily_tag = "日线同步底背驰" if da["bottom_div"] else "日线未破位"

                        if pass_res:
                            sec_name = ind_by_code.get(q["code"], "")
                            sec_tag = sector_chan_tag.get(sec_name, "")
                            ts = calc_tech_score(a, daily_tag, sec_tag, q["code"])
                            if (ts["score"] or 0) < 80:
                                pass
                            else:
                                cont = calc_continuation_indicator(a, q["code"], sec_tag)
                                hits.append(
                                    {
                                        "code": q["code"],
                                        "name": q["name"],
                                        "ind": sec_name,
                                        "sector_chan_tag": sec_tag,
                                        "price": q["price"],
                                        "pct_chg": q["pct_chg"],
                                        "amount_yi": q["amount_yi"],
                                        "mcap_yi": q["mcap_yi"],
                                        "buy_type": a["buy_type"],
                                        "buy_strength": a["buy_strength"],
                                        "buy_score": ts["score"] or 0,
                                        "tech_score": ts["score"] or 0,
                                        "score_detail": ts["detail"],
                                        "daily_tag": daily_tag,
                                        "high_win_buy": a["high_win_buy"],
                                        "continuation_tag": cont["tag"],
                                        "continuation_detail": cont["detail"],
                                        "continuation_score": cont["score"],
                                        "vol_ratio": a["vol_ratio"],
                                        "boll_pos": a["boll_pos"],
                                        "kdj_j": a["kdj_j"],
                                        "warn_tags": a["warn_tags"],
                                        "zg": a["zhongshu"]["zg"],
                                        "zd": a["zhongshu"]["zd"],
                                        "stop_loss_px": a["stop_loss_px"],
                                    }
                                )
                done += 1
                if done % 20 == 0 or done == len(scan_pool):
                    job["msg"] = f"Python 后端全量扫描个股 ({done}/{len(scan_pool)})，已命中 {len(hits)} 只..."
                    job["pct"] = 42 + round(56 * done / max(len(scan_pool), 1))

            await asyncio.gather(*(_scan_stock(q) for q in scan_pool))
            hits.sort(key=lambda x: (x["tech_score"] or 0, x.get("continuation_score") or 0, 1 if x["high_win_buy"] else 0, x["amount_yi"]), reverse=True)

            cst_now = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M")
            result = {
                "status": "done",
                "pct": 100,
                "msg": f"Python 选股完成：在{scope_label}中扫描 {len(scan_pool)} 只，命中 {len(hits)} 只",
                "stocks": hits,
                "scanned": len(scan_pool),
                "scope": scope_label,
                "updated_at": cst_now,
                "period": period,
                "_ts": time.time(),
            }
            _screen_jobs[job_id] = result
            _latest_results[period] = result
    except Exception as exc:
        _screen_jobs[job_id] = {"status": "error", "pct": 0, "msg": "", "error": str(exc), "_ts": time.time()}


def start_screen_job(period: str = "m30", strict_daily: bool = True, sector_filter: str = "chan_sectors") -> str:
    cutoff = time.time() - 1800
    for k in [k for k, v in _screen_jobs.items() if v.get("_ts", 0) < cutoff]:
        _screen_jobs.pop(k, None)

    job_id = f"sc_{int(time.time())}_{secrets.token_hex(3)}"
    _screen_jobs[job_id] = {
        "status": "running",
        "pct": 5,
        "msg": "正在启动 Python 后端全市场选股引擎...",
        "stocks": [],
        "scanned": 0,
        "scope": "",
        "_ts": time.time(),
    }
    asyncio.create_task(_run_screen_job(job_id, period, strict_daily, sector_filter))
    return job_id


def get_screen_job(job_id: str) -> dict[str, Any] | None:
    j = _screen_jobs.get(job_id)
    if not j:
        return None
    return {k: v for k, v in j.items() if k != "_ts"}


def get_latest_screen(period: str = "m30") -> dict[str, Any] | None:
    r = _latest_results.get(period)
    if not r:
        return None
    return {k: v for k, v in r.items() if k != "_ts"}
