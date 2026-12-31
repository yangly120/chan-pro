import asyncio
import re
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from .chan_core import analyze_chan_full, calc_continuation_indicator, calc_holding_trailing_stop, calc_tech_score
from .monitor import to_symbol
from .screener import _build_sector_kline, _fetch_all_quotes, _sector_chan_cache, load_stock_list

_client: httpx.AsyncClient | None = None
_quote_cache: dict[str, tuple[float, str]] = {}
_kline_cache: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_breadth_cache: dict[str, Any] = {"ts": 0.0, "up_pct": 50.0, "up": 0, "total": 0}
_sector_tag_cache: dict[str, tuple[float, str]] = {}
_sector_warming: set[str] = set()
_overview_cache: dict[str, tuple[float, dict[str, Any]]] = {}

MARKET_INDICES = [
    {"symbol": "sh000001", "name": "上证指数"},
    {"symbol": "sz399006", "name": "创业板指"},
    {"symbol": "sh000688", "name": "科创50"},
    {"symbol": "sh000300", "name": "沪深300"},
    {"symbol": "sh000852", "name": "中证1000"},
]


def get_http_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            timeout=12.0,
            limits=httpx.Limits(max_connections=60, max_keepalive_connections=30),
        )
    return _client


async def close_http_client() -> None:
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
        _client = None


async def fetch_quotes_dict(symbols_or_codes: list[str], is_raw_symbol: bool = False) -> dict[str, dict[str, Any]]:
    if not symbols_or_codes:
        return {}
    syms = [s if is_raw_symbol else to_symbol(s) for s in symbols_or_codes]
    out: dict[str, dict[str, Any]] = {}
    client = get_http_client()
    batches = [syms[i : i + 80] for i in range(0, len(syms), 80)]

    async def _one(batch: list[str]) -> None:
        key = ",".join(batch)
        now = time.time()
        hit = _quote_cache.get(key)
        if hit and now - hit[0] < 3.0:
            txt = hit[1]
        else:
            try:
                res = await client.get(f"https://qt.gtimg.cn/q={key}")
                txt = res.content.decode("gbk", errors="ignore") if res.is_success else ""
            except Exception:
                txt = ""
            if txt:
                if len(_quote_cache) > 500:
                    _quote_cache.clear()
                _quote_cache[key] = (now, txt)
        for line in txt.split(";"):
            m = re.search(r'v_([a-z]{2}\d{6})="([^"]+)"', line)
            if not m:
                continue
            sym = m.group(1)
            code = sym[2:]
            p = m.group(2).split("~")
            if len(p) < 38:
                continue
            try:
                price = float(p[3])
                prev_close = float(p[4]) if len(p) > 4 and p[4] else 0.0
                pct = float(p[32])
                amt_wan = float(p[37]) if p[37] else 0.0
                mcap = float(p[45]) if len(p) > 45 and p[45] else 0.0
            except ValueError:
                continue
            if price > 0:
                rec = {
                    "symbol": sym,
                    "code": code,
                    "name": p[1] or code,
                    "price": price,
                    "prev_close": prev_close,
                    "pct_chg": pct,
                    "amount_yi": round(amt_wan / 10000.0, 2),
                    "mcap_yi": round(mcap, 1),
                }
                out[sym if is_raw_symbol else code] = rec

    await asyncio.gather(*(_one(b) for b in batches))
    return out


async def fetch_kline_bars(symbol_or_code: str, period: str = "m30", count: int = 240, is_raw_symbol: bool = False) -> list[dict[str, Any]]:
    sym = symbol_or_code if is_raw_symbol else to_symbol(symbol_or_code)
    cache_key = f"{sym}:{period}:{count}"
    now = time.time()
    hit = _kline_cache.get(cache_key)
    ttl = 30.0 if period == "day" else 10.0
    if hit and now - hit[0] < ttl:
        return hit[1]

    client = get_http_client()
    try:
        if period == "day":
            url = f"https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get?param={sym},day,,,{count},qfq"
            res = await client.get(url)
            j = res.json() if res.is_success else {}
            root = (j.get("data") or {}).get(sym) or {}
            raw = root.get("qfqday") or root.get("day") or []
        else:
            url = f"https://ifzq.gtimg.cn/appstock/app/kline/mkline?param={sym},{period},,{count}"
            res = await client.get(url)
            j = res.json() if res.is_success else {}
            root = (j.get("data") or {}).get(sym) or {}
            raw = root.get(period) or []
    except Exception:
        raw = []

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

    if bars:
        if len(_kline_cache) > 1500:
            cutoff = now - 60.0
            for k in [k for k, v in _kline_cache.items() if v[0] < cutoff]:
                _kline_cache.pop(k, None)
        _kline_cache[cache_key] = (now, bars)
    return bars


def search_stocks_local(query: str, limit: int = 10) -> list[dict[str, Any]]:
    q = query.strip().lower()
    if not q:
        return []
    stock_list = load_stock_list()
    exact, prefix, contains = [], [], []
    for s in stock_list:
        code = str(s.get("code") or "").lower()
        name = str(s.get("name") or "").lower()
        py = str(s.get("py") or "").lower()
        if code == q or name == q or py == q:
            exact.append(s)
        elif code.startswith(q) or name.startswith(q) or py.startswith(q):
            prefix.append(s)
        elif q in code or q in name or q in py:
            contains.append(s)
    return (exact + prefix + contains)[:limit]


async def _compute_sector_tag(industry: str, period: str) -> str:
    cache_key = f"{industry}:{period}"
    try:
        client = get_http_client()
        sec_data = await _fetch_all_quotes(client, force=False)
        bars = await _build_sector_kline(client, industry, sec_data["quotes"], sec_data["ind_by_code"], period, member_limit=3)
        sa = analyze_chan_full(bars, period, 0.0, include_chart=False)
        tag = ""
        if sa:
            if sa["top_div"]:
                tag = "板块顶背驰"
            elif sa["sell_level"] == "danger":
                tag = "板块破位"
            elif sa["buy_type"] in ("三买", "二买"):
                tag = f"板块{sa['buy_type']}"
            elif sa["price"] > sa["zhongshu"]["zg"]:
                tag = "板块中枢之上"
        _sector_tag_cache[cache_key] = (time.time(), tag)
        return tag
    finally:
        _sector_warming.discard(cache_key)


async def get_sector_tag_for_industry(industry: str, period: str, non_blocking: bool = False) -> str:
    if not industry:
        return ""
    now = time.time()
    # Reuse screener's computed sector tags directly if fresh (<5 min) for 0ms 1:1 consistency
    sc_cached = _sector_chan_cache.get(period)
    if sc_cached and now - sc_cached.get("ts", 0) < 300.0:
        tags = sc_cached.get("tags") or {}
        if industry in tags:
            return tags[industry]
    cache_key = f"{industry}:{period}"
    hit = _sector_tag_cache.get(cache_key)
    if hit and now - hit[0] < 300.0:
        return hit[1]
    if non_blocking:
        if cache_key not in _sector_warming:
            _sector_warming.add(cache_key)
            asyncio.create_task(_compute_sector_tag(industry, period))
        return hit[1] if hit else ""
    return await _compute_sector_tag(industry, period)


async def get_market_overview(period: str = "m30") -> dict[str, Any]:
    now = time.time()
    ov_hit = _overview_cache.get(period)
    if ov_hit and now - ov_hit[0] < 4.0:
        return ov_hit[1]
    syms = [ix["symbol"] for ix in MARKET_INDICES]
    q_map = await fetch_quotes_dict(syms, is_raw_symbol=True)

    async def _diag_index(ix: dict[str, str]) -> dict[str, Any]:
        sym = ix["symbol"]
        q = q_map.get(sym) or {}
        bars = await fetch_kline_bars(sym, period, 240, is_raw_symbol=True)
        if bars and q.get("price"):
            last = dict(bars[-1])
            last["close"] = q["price"]
            last["high"] = max(last["high"], q["price"])
            last["low"] = min(last["low"], q["price"])
            bars = [*bars[:-1], last]
        a = analyze_chan_full(bars, period, 0.0, include_chart=False)
        ret_2d = None
        if len(bars) >= 17:
            base = bars[-17]["close"]
            if base > 0:
                ret_2d = round(((bars[-1]["close"] / base) - 1.0) * 100.0, 2)
        return {
            "symbol": sym,
            "name": ix["name"],
            "price": q.get("price") or (a["price"] if a else 0),
            "pct_chg": q.get("pct_chg", 0),
            "zg": a["zhongshu"]["zg"] if a else None,
            "zd": a["zhongshu"]["zd"] if a else None,
            "pos_label": a["pos_label"] if a else "",
            "bottom_div": a["bottom_div"] if a else False,
            "top_div": a["top_div"] if a else False,
            "ret_2d": ret_2d,
        }

    async def _get_breadth() -> dict[str, Any]:
        now = time.time()
        if _breadth_cache["total"] > 0 and now - _breadth_cache["ts"] < 15.0:
            return {
                "up_pct": _breadth_cache["up_pct"],
                "est_limit_up": _breadth_cache.get("est_limit_up", 0),
                "est_limit_down": _breadth_cache.get("est_limit_down", 0),
            }
        stock_list = load_stock_list()
        valid = [s["code"] for s in stock_list if s.get("code") and str(s["code"]).startswith(("6", "0", "3"))]
        step = max(1, len(valid) // 360)
        sample = valid[::step][:360]
        sq = await fetch_quotes_dict(sample, is_raw_symbol=False)
        up = sum(1 for v in sq.values() if v.get("pct_chg", 0) > 0)
        tot = len(sq)
        up_pct = round((up / tot) * 100.0, 1) if tot > 0 else 50.0
        scale = len(valid) / max(tot, 1)
        lu = sum(1 for c, v in sq.items() if v.get("pct_chg", 0) >= (19.5 if c.startswith(("30", "688")) else 9.7))
        ld = sum(1 for c, v in sq.items() if v.get("pct_chg", 0) <= (-19.5 if c.startswith(("30", "688")) else -9.7))
        est_lu = round(lu * scale)
        est_ld = round(ld * scale)
        _breadth_cache.update({"ts": now, "up_pct": up_pct, "up": up, "total": tot, "est_limit_up": est_lu, "est_limit_down": est_ld})
        return {"up_pct": up_pct, "est_limit_up": est_lu, "est_limit_down": est_ld}

    async def _get_sh_bull() -> bool:
        d_bars = await fetch_kline_bars("sh000001", "day", 70, is_raw_symbol=True)
        if len(d_bars) < 60:
            return False
        cs = [b["close"] for b in d_bars]
        ma5 = sum(cs[-5:]) / 5.0
        ma20 = sum(cs[-20:]) / 20.0
        ma60 = sum(cs[-60:]) / 60.0
        return bool(cs[-1] > ma5 and ma5 > ma20 and cs[-1] > ma60)

    idx_results, mood, sh_bull = await asyncio.gather(
        asyncio.gather(*(_diag_index(ix) for ix in MARKET_INDICES)),
        _get_breadth(),
        _get_sh_bull(),
    )
    up_pct = float(mood.get("up_pct", 50.0))

    sh = next((x for x in idx_results if x["symbol"] == "sh000001"), None)
    kc = next((x for x in idx_results if x["symbol"] == "sh000688"), None)
    both_below = bool(sh and kc and sh.get("zd") and kc.get("zd") and sh["price"] < sh["zd"] and kc["price"] < kc["zd"])
    broad_rally = up_pct >= 60.0

    if both_below and not broad_rally:
        thermo = {"level": "red", "text": f"🔴 红灯休战预警：上涨占比 {up_pct:.1f}%，上证与科创50双破中枢下沿（非多头窗口），建议空仓观望"}
    elif both_below and broad_rally:
        thermo = {"level": "yellow", "text": f"🟡 黄灯普涨修复：上涨占比 {up_pct:.1f}%，双指数仍在下沿之下，超跌普反慎追，控仓≤2成"}
    elif sh_bull and up_pct >= 45.0 and sh and sh.get("zd") and sh["price"] >= sh["zd"]:
        thermo = {"level": "green", "text": f"🟢 绿灯多头窗口（上证MA5>20>60多头排列）：上涨占比 {up_pct:.1f}%，可按 🏆 V3.3 高胜率精选积极开仓"}
    elif up_pct >= 50.0 and sh and sh.get("zd") and sh["price"] >= sh["zd"]:
        thermo = {"level": "yellow", "text": f"🟡 黄灯偏暖（上证暂非标准多头排列）：上涨占比 {up_pct:.1f}%，轻仓精选 🏆 高胜率三买"}
    else:
        thermo = {"level": "yellow", "text": f"🟡 黄灯震荡（上证非多头窗口）：上涨占比 {up_pct:.1f}%，严格控仓，慎开新仓"}

    updated = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%H:%M:%S")
    res_ov = {"indices": list(idx_results), "thermo": thermo, "mood": mood, "updated_at": updated}
    _overview_cache[period] = (time.time(), res_ov)
    return res_ov


async def analyze_stocks_batch(items: list[dict[str, Any]], period: str = "m30") -> dict[str, Any]:
    if not items:
        return {"results": {}}
    codes = [str(it.get("code") or "").strip() for it in items if it.get("code")]
    stock_list = load_stock_list()
    ind_map = {s["code"]: (s.get("ind") or "") for s in stock_list if s.get("code")}

    quotes = await fetch_quotes_dict(codes, is_raw_symbol=False)
    sem = asyncio.Semaphore(16)
    results: dict[str, Any] = {}
    any_warming = [False]

    async def _one(it: dict[str, Any]) -> None:
        code = str(it.get("code") or "").strip()
        if not code:
            return
        cost_price = float(it.get("cost_price") or 0)
        ind = str(it.get("industry") or ind_map.get(code) or "")
        q = quotes.get(code) or {}

        async with sem:
            if period != "day":
                bars, d_bars = await asyncio.gather(
                    fetch_kline_bars(code, period, 240, is_raw_symbol=False),
                    fetch_kline_bars(code, "day", 180, is_raw_symbol=False),
                )
            else:
                bars = await fetch_kline_bars(code, period, 240, is_raw_symbol=False)
                d_bars = []

            a = analyze_chan_full(bars, period, cost_price, include_chart=False)
            if not a:
                results[code] = {
                    "price": q.get("price", 0),
                    "prev_close": q.get("prev_close", 0),
                    "pct": q.get("pct_chg", 0),
                    "amount_yi": q.get("amount_yi", 0),
                    "ind": ind,
                    "sig": None,
                    "score": None,
                    "scoreDetail": "",
                }
                return

            daily_tag = ""
            if period != "day" and d_bars:
                da = analyze_chan_full(d_bars, "day", cost_price, include_chart=False)
                if da:
                    if da["sell_level"] == "danger" and "顶背驰" in str(da.get("sell_badge") or ""):
                        daily_tag = "日线顶背驰一卖"
                    elif da["sell_level"] == "danger":
                        daily_tag = "日线破位"
                    elif da["top_div"]:
                        daily_tag = "日线顶背驰"
                    elif a.get("buy_type"):
                        if a["buy_type"] in ("三买", "二买"):
                            if da["price"] >= da["zhongshu"]["zd"]:
                                daily_tag = "日线中枢之上·强共振" if da["price"] > da["zhongshu"]["zg"] else "日线中枢内·稳健共振"
                        else:
                            daily_tag = "日线同步底背驰" if da["bottom_div"] else "日线未破位"
                if daily_tag:
                    a["daily_tag"] = daily_tag

            # Non-blocking on cold cache so homepage renders in <1s; return warming=True so UI auto-refreshes once ready
            sec_key = f"{ind}:{period}"
            if ind and sec_key not in _sector_tag_cache:
                any_warming[0] = True
            sec_tag = await get_sector_tag_for_industry(ind, period, non_blocking=True) if ind else ""
            if sec_tag:
                a["sector_chan_tag"] = sec_tag

            if cost_price > 0 and d_bars:
                live_px = float(q.get("price") or a["price"] or 0)
                tinfo = calc_holding_trailing_stop(d_bars, cost_price, live_px, str(it.get("buy_date") or ""))
                if tinfo:
                    a["trail_info"] = tinfo
                    eff_stop = tinfo.get("trail_stop_px") or tinfo.get("be_stop_px") or 0
                    if eff_stop and eff_stop > float(a.get("stop_loss_px") or 0):
                        a["stop_loss_px"] = eff_stop
                    if tinfo.get("trail_triggered") or tinfo.get("be_triggered"):
                        a["sell_level"] = "danger"

            sc = calc_tech_score(a, daily_tag, sec_tag, code)
            cont = calc_continuation_indicator(a, code, sec_tag)
            if cont["tag"]:
                a["continuation_tag"] = cont["tag"]
                a["continuation_detail"] = cont["detail"]
                a["continuation_score"] = cont["score"]
            results[code] = {
                "price": q.get("price") or a["price"],
                "prev_close": q.get("prev_close", 0),
                "pct": q.get("pct_chg", 0),
                "amount_yi": q.get("amount_yi", 0),
                "ind": ind,
                "sig": a,
                "score": sc["score"],
                "scoreDetail": sc["detail"],
            }

    await asyncio.gather(*(_one(it) for it in items))
    return {"results": results, "warming": any_warming[0]}


async def get_kline_detail(
    code: str,
    period: str = "m30",
    cost_price: float = 0.0,
    is_index: bool = False,
    count: int = 0,
) -> dict[str, Any]:
    default_cnt = 200 if period == "day" else 240
    req_cnt = max(120, min(640, int(count))) if count and count > 0 else default_cnt
    bars, q_map = await asyncio.gather(
        fetch_kline_bars(code, period, req_cnt, is_raw_symbol=is_index),
        fetch_quotes_dict([code], is_raw_symbol=is_index),
    )
    q = q_map.get(code) or {}
    if is_index and bars and q.get("price"):
        last = dict(bars[-1])
        last["close"] = q["price"]
        last["high"] = max(last["high"], q["price"])
        last["low"] = min(last["low"], q["price"])
        bars = [*bars[:-1], last]

    a = analyze_chan_full(bars, period, cost_price, include_chart=True)
    if not a:
        return {"ok": False, "error": "暂未获取到该标的有效 K 线数据"}

    # When dynamically zoomed out (req_cnt > default_cnt), keep signals/score/zhongshu 100% identical to list/screener (bars[-default_cnt:])
    if len(bars) > default_cnt:
        a_ref = analyze_chan_full(bars[-default_cnt:], period, cost_price, include_chart=False)
        if a_ref:
            chart_payload = a.get("chart")
            a = dict(a_ref)
            if chart_payload is not None:
                a["chart"] = chart_payload

    daily_tag = ""
    sector_tag = ""
    ind = ""
    if not is_index:
        stock_list = load_stock_list()
        rec = next((s for s in stock_list if s.get("code") == code), None)
        ind = str(rec.get("ind") or "") if rec else ""
        if period != "day":
            d_task = fetch_kline_bars(code, "day", 180, is_raw_symbol=False)
            s_task = get_sector_tag_for_industry(ind, period) if ind else asyncio.sleep(0, result="")
            d_bars, sector_tag = await asyncio.gather(d_task, s_task)
            if d_bars:
                da = analyze_chan_full(d_bars, "day", cost_price, include_chart=False)
                if da:
                    if da["sell_level"] == "danger" and "顶背驰" in str(da.get("sell_badge") or ""):
                        daily_tag = "日线顶背驰一卖"
                    elif da["sell_level"] == "danger":
                        daily_tag = "日线破位"
                    elif da["top_div"]:
                        daily_tag = "日线顶背驰"
                    elif a.get("buy_type"):
                        if a["buy_type"] in ("三买", "二买"):
                            if da["price"] >= da["zhongshu"]["zd"]:
                                daily_tag = "日线中枢之上·强共振" if da["price"] > da["zhongshu"]["zg"] else "日线中枢内·稳健共振"
                        else:
                            daily_tag = "日线同步底背驰" if da["bottom_div"] else "日线未破位"
                if daily_tag:
                    a["daily_tag"] = daily_tag
            if sector_tag:
                a["sector_chan_tag"] = sector_tag

    sc = calc_tech_score(a, daily_tag, sector_tag, code)
    cont = calc_continuation_indicator(a, code, sector_tag)
    if cont["tag"]:
        a["continuation_tag"] = cont["tag"]
        a["continuation_detail"] = cont["detail"]
        a["continuation_score"] = cont["score"]
    return {
        "ok": True,
        "analysis": a,
        "price": q.get("price") or a["price"],
        "pct_chg": q.get("pct_chg", 0),
        "industry": ind,
        "daily_tag": daily_tag,
        "sector_tag": sector_tag,
        "tech_score": sc["score"],
        "score_detail": sc["detail"],
    }


async def build_multilevel_snapshot(code: str, cost_price: float = 0.0) -> dict[str, Any]:
    b30, b15, bday = await asyncio.gather(
        fetch_kline_bars(code, "m30", 240, is_raw_symbol=False),
        fetch_kline_bars(code, "m15", 240, is_raw_symbol=False),
        fetch_kline_bars(code, "day", 180, is_raw_symbol=False),
    )

    def _compact(a: dict[str, Any] | None) -> dict[str, Any] | None:
        if not a:
            return None
        return {
            "price": a["price"],
            "zs": f"{a['zhongshu']['zd']}~{a['zhongshu']['zg']}",
            "pos": a["pos_label"],
            "stop_loss": a["stop_loss_px"],
            "sell_level": a["sell_level"],
            "sell_badge": a["sell_badge"],
            "buy_type": f"{a['buy_type']}·{a['buy_strength']}" if a.get("buy_type") else None,
            "high_win": a["high_win_buy"],
            "top_div": a["top_div"],
            "bottom_div": a["bottom_div"],
            "kdj_j": a["kdj_j"],
            "boll_pos": a["boll_pos"],
            "vol_ratio": a["vol_ratio"],
        }

    return {
        "m30": _compact(analyze_chan_full(b30, "m30", cost_price)),
        "m15": _compact(analyze_chan_full(b15, "m15", cost_price)),
        "day": _compact(analyze_chan_full(bday, "day", cost_price)),
    }
