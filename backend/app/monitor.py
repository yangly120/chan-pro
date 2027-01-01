import asyncio
import math
import re
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from .chan_core import analyze_chan_full, calc_holding_trailing_stop, calc_tech_score as calc_v32_score
from .db import get_alert_config, get_db, prune_alert_logs, rows_to_dicts
from .notify import send_push_notification


_trading_day_cache: dict[str, Any] = {"date": "", "is_open": False, "ts": 0.0}


def is_cst_trading_window(now: datetime | None = None) -> bool:
    dt = (now or datetime.now(timezone.utc)) + timedelta(hours=8)
    if dt.weekday() >= 5:
        return False
    hhmm = dt.hour * 100 + dt.minute
    return (930 <= hhmm <= 1132) or (1300 <= hhmm <= 1502)


async def is_ashare_trading_day(client: httpx.AsyncClient | None = None) -> bool:
    """Verify A-shares are actually open today via sh000001 live tick date (handles all holidays permanently)."""
    now_utc = datetime.now(timezone.utc)
    dt_cst = now_utc + timedelta(hours=8)
    if dt_cst.weekday() >= 5:
        return False
    today_ymd = dt_cst.strftime("%Y%m%d")
    now_ts = now_utc.timestamp()

    # Once confirmed open today, cache for the rest of the day; if closed, re-check at most every 5 min
    if _trading_day_cache["date"] == today_ymd:
        if _trading_day_cache["is_open"] or (now_ts - float(_trading_day_cache["ts"]) < 300.0):
            return bool(_trading_day_cache["is_open"])

    try:
        if client is not None:
            res = await client.get("https://qt.gtimg.cn/q=sh000001", timeout=6.0)
        else:
            async with httpx.AsyncClient(timeout=6.0) as tmp_client:
                res = await tmp_client.get("https://qt.gtimg.cn/q=sh000001")
        if res.is_success:
            txt = res.content.decode("gbk", errors="ignore")
            parts = txt.split("~")
            tick_ymd = parts[30][:8] if len(parts) > 30 else ""
            is_open = tick_ymd == today_ymd
            _trading_day_cache.update({"date": today_ymd, "is_open": is_open, "ts": now_ts})
            return is_open
    except Exception:
        pass
    return False


def to_symbol(code: str, market: str = "") -> str:
    c = str(code or "").strip()
    if c.startswith(("sh", "sz", "bj")):
        return c
    if market in ("SH", "sh") or c.startswith(("6", "5")):
        return f"sh{c}"
    if market in ("BJ", "bj") or c.startswith(("4", "8", "92")):
        return f"bj{c}"
    return f"sz{c}"


def _r(v: float, digits: int = 2) -> float:
    return round(float(v), digits)


def _ema(vals: list[float], n: int) -> list[float]:
    k = 2.0 / (n + 1)
    out = [vals[0] if vals else 0.0]
    for i in range(1, len(vals)):
        out.append(vals[i] * k + out[-1] * (1.0 - k))
    return out


def _kdj_j(highs: list[float], lows: list[float], closes: list[float], period: int = 9) -> float:
    k, d, j = 50.0, 50.0, 50.0
    for i in range(len(closes)):
        s = max(0, i - period + 1)
        hn = max(highs[s : i + 1])
        ln = min(lows[s : i + 1])
        rsv = ((closes[i] - ln) / (hn - ln)) * 100.0 if hn > ln else 50.0
        k = (2.0 / 3.0) * k + (1.0 / 3.0) * rsv
        d = (2.0 / 3.0) * d + (1.0 / 3.0) * k
        j = 3.0 * k - 2.0 * d
    return _r(j, 1)


def _percentile(vals: list[float], p: float) -> float:
    s = sorted(vals)
    return s[int((len(s) - 1) * p)]


def analyze_chan_v31(bars: list[dict[str, Any]], period: str = "m30", cost_price: float = 0.0) -> dict[str, Any] | None:
    n = len(bars)
    if n < 40:
        return None
    closes = [b["close"] for b in bars]
    highs = [b["high"] for b in bars]
    lows = [b["low"] for b in bars]

    ema12 = _ema(closes, 12)
    ema26 = _ema(closes, 26)
    dif = [ema12[i] - ema26[i] for i in range(n)]
    dea = _ema(dif, 9)
    hist = [(dif[i] - dea[i]) * 2.0 for i in range(n)]

    # 1. Inclusion merge (1:1 with chan_engine.js)
    merged = [{"high": bars[0]["high"], "low": bars[0]["low"], "high_idx": 0, "low_idx": 0}]
    direction = 1
    for i in range(1, n):
        h, l = bars[i]["high"], bars[i]["low"]
        prev = merged[-1]
        contained = (h <= prev["high"] and l >= prev["low"]) or (h >= prev["high"] and l <= prev["low"])
        if contained:
            if direction == 1:
                if h >= prev["high"]:
                    prev["high"], prev["high_idx"] = h, i
                if l >= prev["low"]:
                    prev["low"], prev["low_idx"] = l, i
            else:
                if h <= prev["high"]:
                    prev["high"], prev["high_idx"] = h, i
                if l <= prev["low"]:
                    prev["low"], prev["low_idx"] = l, i
        else:
            direction = 1 if h > prev["high"] else -1
            merged.append({"high": h, "low": l, "high_idx": i, "low_idx": i})

    # 2. Extract strokes
    strokes: list[dict[str, Any]] = []
    if len(merged) >= 7:
        pivots = []
        for i in range(1, len(merged) - 1):
            is_top = merged[i]["high"] > merged[i - 1]["high"] and merged[i]["high"] > merged[i + 1]["high"]
            is_bot = merged[i]["low"] < merged[i - 1]["low"] and merged[i]["low"] < merged[i + 1]["low"]
            if is_top and not is_bot:
                pivots.append({"type": "top", "m_idx": i, "idx": merged[i]["high_idx"], "price": merged[i]["high"]})
            elif is_bot and not is_top:
                pivots.append({"type": "bot", "m_idx": i, "idx": merged[i]["low_idx"], "price": merged[i]["low"]})

        if len(pivots) >= 2:
            clean = [pivots[0]]
            for p in pivots[1:]:
                last = clean[-1]
                if p["type"] == last["type"]:
                    if (p["type"] == "top" and p["price"] >= last["price"]) or (p["type"] == "bot" and p["price"] <= last["price"]):
                        clean[-1] = p
                elif p["m_idx"] - last["m_idx"] >= 3 and p["idx"] - last["idx"] >= 4:
                    if (p["type"] == "top" and p["price"] > last["price"]) or (p["type"] == "bot" and p["price"] < last["price"]):
                        clean.append(p)

            for i in range(len(clean) - 1):
                a, b = clean[i], clean[i + 1]
                s_dir = "up" if b["price"] > a["price"] else "down"
                area = sum(max(hist[t], 0.0) if s_dir == "up" else max(-hist[t], 0.0) for t in range(a["idx"], b["idx"] + 1))
                strokes.append(
                    {
                        "dir": s_dir,
                        "start_idx": a["idx"],
                        "end_idx": b["idx"],
                        "start_px": a["price"],
                        "end_px": b["price"],
                        "high": max(a["price"], b["price"]),
                        "low": min(a["price"], b["price"]),
                        "len_pct": (abs(b["price"] - a["price"]) / max(a["price"], 1e-6)) * 100.0,
                        "macd_area": _r(area, 4),
                    }
                )

    # 3. Find Zhongshus
    zones = []
    zi = 0
    while zi <= len(strokes) - 3:
        s1, s2, s3 = strokes[zi], strokes[zi + 1], strokes[zi + 2]
        zg0 = min(s1["high"], s2["high"], s3["high"])
        zd0 = max(s1["low"], s2["low"], s3["low"])
        if zg0 > zd0:
            end_k = zi + 2
            j = zi + 3
            while j < len(strokes) and strokes[j]["low"] <= zg0 and strokes[j]["high"] >= zd0:
                end_k = j
                j += 1
            zones.append(
                {
                    "start_stroke": zi,
                    "end_stroke": end_k,
                    "start_idx": strokes[zi]["start_idx"],
                    "end_idx": strokes[end_k]["end_idx"],
                    "zg": _r(zg0, 2),
                    "zd": _r(zd0, 2),
                }
            )
            zi = end_k + 1
        else:
            zi += 1

    zs = zones[-1] if zones else None
    cur_px = closes[-1]
    prev_px = closes[-2]
    cur_hist = hist[-1]
    prev_hist = hist[-2]

    recent_bot = any(lows[k] < lows[k - 1] and lows[k] < lows[k + 1] for k in range(max(1, n - 5), n - 1))
    recent_top = any(highs[k] > highs[k - 1] and highs[k] > highs[k + 1] for k in range(max(1, n - 5), n - 1))

    tail_idx = strokes[-1]["end_idx"] if strokes else max(0, n - 10)
    tail_low = min(lows[tail_idx:])
    tail_high = max(highs[tail_idx:])
    tail_up = sum(max(hist[t], 0.0) for t in range(tail_idx, n))
    tail_dn = sum(max(-hist[t], 0.0) for t in range(tail_idx, n))

    zg = zs["zg"] if zs else _r(_percentile(highs[-30:], 0.75), 2)
    zd = zs["zd"] if zs else _r(_percentile(lows[-30:], 0.25), 2)

    # 4. Divergence
    bottom_div, top_div = False, False
    if zs and zs["start_stroke"] > 0:
        enter_s = strokes[zs["start_stroke"] - 1]
        after_s = strokes[zs["end_stroke"] + 1 :]
        if enter_s["dir"] == "down":
            dl = [s for s in after_s if s["dir"] == "down"]
            if dl:
                c_s = dl[-1]
                if c_s["end_px"] <= zd and c_s["end_px"] < enter_s["end_px"] * 1.01 and (
                    c_s["macd_area"] < enter_s["macd_area"] * 0.85 or c_s["len_pct"] < enter_s["len_pct"] * 0.85
                ):
                    bottom_div = True
            elif tail_low < zd and tail_low < enter_s["end_px"] * 1.01 and tail_dn < enter_s["macd_area"] * 0.8:
                bottom_div = True
        if enter_s["dir"] == "up":
            ul = [s for s in after_s if s["dir"] == "up"]
            if ul:
                c_s = ul[-1]
                if c_s["end_px"] >= zg and c_s["end_px"] > enter_s["end_px"] * 0.99 and (
                    c_s["macd_area"] < enter_s["macd_area"] * 0.85 or c_s["len_pct"] < enter_s["len_pct"] * 0.85
                ):
                    top_div = True
            elif tail_high > zg and tail_high > enter_s["end_px"] * 0.99 and tail_up < enter_s["macd_area"] * 0.8:
                top_div = True

    if not bottom_div and len(strokes) >= 3:
        ds = [s for s in strokes[-5:] if s["dir"] == "down"]
        if len(ds) >= 2 and ds[-1]["end_px"] < ds[-2]["end_px"] and ds[-1]["macd_area"] < ds[-2]["macd_area"] * 0.8:
            bottom_div = True
    if not top_div and len(strokes) >= 3:
        us = [s for s in strokes[-5:] if s["dir"] == "up"]
        if len(us) >= 2 and us[-1]["end_px"] > us[-2]["end_px"] and us[-1]["macd_area"] < us[-2]["macd_area"] * 0.8:
            top_div = True

    # 5. Sell diagnosis
    recent12_low = min(lows[-12:])
    stop_loss = _r(zg * 0.995, 2) if cur_px > zg else (_r(zd * 0.99, 2) if cur_px >= zd else _r(recent12_low * 0.99, 2))
    pnl_pct = _r((cur_px / cost_price - 1.0) * 100.0, 2) if cost_price > 0 else None
    zs_width_pct = _r((zg / zd - 1.0) * 100.0, 2) if zd > 0 else 0.0

    sell_level = "neutral"
    sell_alert = None
    if pnl_pct is not None and pnl_pct <= -8.0:
        sell_level = "danger"
        sell_alert = f"🔴 触发-8%硬止损 ({pnl_pct}%) · 严禁死扛"
    elif top_div and (recent_top or (cur_hist < prev_hist and cur_hist <= 0)):
        sell_level = "danger"
        sell_alert = "🔴 顶背驰一卖 · 建议离场" if (pnl_pct is not None and pnl_pct < 0) else "🔴 顶背驰一卖 · 建议止盈"
    elif cur_px < zd and not bottom_div:
        sell_level = "danger"
        sell_alert = f"🔴 跌破中枢下沿 ({zd}) · 建议止损"
    elif top_div or (cur_px < zd and bottom_div):
        sell_level = "warn"
    elif cur_px > zg:
        sell_level = "safe"

    # 6. Buy & V3.1 High-Win
    buy_type, buy_strength, buy2_jump = None, "", 0.0
    if sell_level != "danger" and not top_div:
        if zs and cur_px > zg:
            after_s = strokes[zs["end_stroke"] + 1 :]
            if len(after_s) >= 2 and after_s[-2]["dir"] == "up" and after_s[-1]["dir"] == "down":
                pb_low = after_s[-1]["end_px"]
                if pb_low >= zg * 0.99 and pb_low <= cur_px <= zg * 1.15:
                    buy_type, buy_strength = "三买", "突破中枢回踩不破"
            elif zs["end_idx"] >= n - 45:
                post_high = max(highs[zs["end_idx"] :])
                recent_low = min(lows[-8:])
                if post_high > zg * 1.02 and recent_low >= zg * 0.992 and cur_px <= zg * 1.10 and cur_px >= prev_px * 0.995:
                    buy_type, buy_strength = "三买", "回踩中枢上沿企稳"

        if not buy_type and len(strokes) >= 3:
            bs = [s for s in strokes[-4:] if s["dir"] == "down"]
            if len(bs) >= 2:
                prev_low, cur_low = bs[-2]["end_px"], bs[-1]["end_px"]
                if bs[-1]["end_idx"] >= n - 25 and cur_low > prev_low * 1.005 and cur_low <= cur_px <= cur_low * 1.10 and cur_px <= zg * 1.15:
                    if recent_bot or cur_hist > prev_hist:
                        buy_type = "二买"
                        buy2_jump = _r((cur_low / prev_low - 1.0) * 100.0, 2) if prev_low > 0 else 0.0
                        buy_strength = "中枢之上·强势" if cur_low >= zg else ("中枢之中·震荡" if cur_low >= zd else "中枢之下·反弹")

        recent15_low = min(lows[-15:])
        if not buy_type and bottom_div and cur_px <= zd * 1.01 and cur_px <= recent15_low * 1.05 and recent_bot and (cur_hist > prev_hist or cur_hist > 0):
            buy_type = "一买"
            buy_strength = "底背驰转折" if cur_hist > 0 else "底背驰初现"

    b_win = closes[-20:]
    b_mean = sum(b_win) / len(b_win)
    b_std = math.sqrt(sum((v - b_mean) ** 2 for v in b_win) / len(b_win))
    b_up, b_dn = b_mean + 2 * b_std, b_mean - 2 * b_std
    boll_pos = _r((cur_px - b_dn) / (b_up - b_dn), 2) if b_up > b_dn else 0.5

    v5 = sum(b.get("vol", 0.0) for b in bars[-5:]) / max(len(bars[-5:]), 1)
    v20 = sum(b.get("vol", 0.0) for b in bars[-20:]) / max(len(bars[-20:]), 1)
    vol_ratio = _r(v5 / v20, 2) if v20 > 0 else 1.0

    ma_slice = closes[-120:] if n >= 120 else closes
    ma120 = (sum(ma_slice) / len(ma_slice)) if len(ma_slice) >= 60 else None
    above_ma120 = bool(ma120 is not None and cur_px > ma120)
    kdj_j = _kdj_j(highs, lows, closes, 9)

    is_m30 = period == "m30"
    high_win = bool(
        (is_m30 and buy_type == "三买" and buy_strength == "回踩中枢上沿企稳" and zs_width_pct >= 5.0 and cur_hist > 0 and 0.45 <= boll_pos <= 0.85 and vol_ratio <= 1.2)
        or (is_m30 and buy_type == "二买" and buy_strength == "中枢之上·强势" and buy2_jump >= 5.0 and cur_px <= zg * 1.15 and above_ma120 and cur_hist > 0 and boll_pos <= 0.85)
    )

    warn_tags = []
    if vol_ratio > 1.2:
        warn_tags.append("放量分歧")
    if kdj_j >= 100:
        warn_tags.append("J值偏高")
    if boll_pos > 0.9:
        warn_tags.append("贴上轨")

    res_obj = {
        "price": _r(cur_px, 2),
        "zg": zg,
        "zd": zd,
        "zs_width_pct": zs_width_pct,
        "stop_loss": stop_loss,
        "sell_level": sell_level,
        "sell_alert": sell_alert,
        "bottom_div": bottom_div,
        "top_div": top_div,
        "buy_type": buy_type,
        "buy_strength": buy_strength,
        "high_win": high_win,
        "vol_ratio": vol_ratio,
        "boll_pos": boll_pos,
        "kdj_j": kdj_j,
        "above_ma120": above_ma120,
        "hist_red": cur_hist > 0,
        "dif_above_0": dif[-1] > 0,
        "warn_tags": warn_tags,
        "score": 0,
    }
    ts = calc_tech_score(res_obj)
    res_obj["score"] = ts["score"] or 0
    return res_obj


def calc_tech_score(a: dict[str, Any] | None, daily_tag: str = "", sector_tag: str = "") -> dict[str, Any]:
    if not a or not a.get("buy_type"):
        return {"score": None, "detail": ""}
    buy_type = a["buy_type"]
    buy_strength = a.get("buy_strength") or ""
    zs_w = a.get("zs_width_pct") or 0.0

    s_struct = 14
    if buy_type == "三买":
        s_struct = (20 + (4 if zs_w >= 5.0 else 0)) if buy_strength == "突破中枢回踩不破" else (30 + (10 if zs_w >= 5.0 else 5 if zs_w >= 3.5 else 0))
    elif buy_type == "二买":
        wb = 4 if zs_w >= 4.0 else 0
        s_struct = (34 + wb) if "中枢之上" in buy_strength else ((28 + wb) if "中枢之中" in buy_strength else 18)

    s_trend = (10 if a.get("above_ma120") else 0) + (7 if a.get("hist_red") else 0) + (3 if a.get("dif_above_0") else 0)
    if "强共振" in daily_tag:
        s_trend += 5
    elif "共振" in daily_tag:
        s_trend += 3

    vr = a.get("vol_ratio") if a.get("vol_ratio") is not None else 1.0
    bp = a.get("boll_pos") if a.get("boll_pos") is not None else 0.5
    jj = a.get("kdj_j") if a.get("kdj_j") is not None else 50.0

    s_vp = 0
    if buy_type == "三买":
        s_vp += 9 if vr <= 1.0 else (6 if vr <= 1.2 else -6)
        s_vp += 9 if 0.45 <= bp <= 0.85 else (-6 if bp > 0.9 else (3 if bp < 0.45 else 4))
    elif buy_type == "二买":
        s_vp += 9 if 0.9 <= vr <= 1.3 else (5 if vr < 0.9 else 1)
        s_vp += 9 if 0.40 <= bp <= 0.85 else (-5 if bp > 0.9 else 3)
    else:
        s_vp += 7 if vr < 0.85 else 3
        s_vp += 6 if bp < 0.35 else 3
    s_vp += 7 if jj < 65 else (3 if jj < 100 else -5)

    s_sec = 0
    if sector_tag == "板块二买":
        s_sec = 10
    elif sector_tag == "板块中枢之上":
        s_sec = 6
    elif sector_tag == "板块三买":
        s_sec = 4
    elif sector_tag and ("顶背驰" in sector_tag or "破位" in sector_tag):
        s_sec = -10

    total = max(0, min(100, round(s_struct + s_trend + s_vp + s_sec)))
    detail = f"结构{s_struct}(中枢厚{zs_w}%) + 趋势{s_trend} + 量价{s_vp} + 板块{s_sec if s_sec >= 0 else f'({s_sec})'} = {total}分"
    return {"score": total, "detail": detail}


async def _fetch_quotes(client: httpx.AsyncClient, items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    if not items:
        return {}
    syms = [to_symbol(x["code"], x.get("market", "")) for x in items]
    res = await client.get(f"https://qt.gtimg.cn/q={','.join(syms)}")
    if not res.is_success:
        return {}
    txt = res.content.decode("gbk", errors="ignore")
    out: dict[str, dict[str, Any]] = {}
    for line in txt.split(";"):
        m = re.search(r'v_([a-z]{2}\d{6})="([^"]+)"', line)
        if not m:
            continue
        parts = m.group(2).split("~")
        if len(parts) < 33:
            continue
        code = m.group(1)[2:]
        try:
            price = float(parts[3])
            pct = float(parts[32])
        except ValueError:
            continue
        if price > 0:
            out[code] = {"code": code, "name": parts[1] or code, "price": price, "pct": pct}
    return out


async def _fetch_klines(client: httpx.AsyncClient, sym: str, period: str) -> list[dict[str, Any]]:
    res = await client.get(f"https://ifzq.gtimg.cn/appstock/app/kline/mkline?param={sym},{period},,240")
    if not res.is_success:
        return []
    j = res.json()
    raw = ((j.get("data") or {}).get(sym) or {}).get(period) or []
    bars = []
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


async def _fetch_daily_klines(client: httpx.AsyncClient, sym: str) -> list[dict[str, Any]]:
    res = await client.get(f"https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get?param={sym},day,,,180,qfq")
    if not res.is_success:
        return []
    j = res.json()
    root = (j.get("data") or {}).get(sym) or {}
    raw = root.get("qfqday") or root.get("day") or []
    bars = []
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


def _is_in_cooldown(code: str, signal_type: str, cooldown_min: int) -> bool:
    with get_db() as conn:
        row = conn.execute(
            "SELECT created_at FROM alert_logs WHERE code = ? AND signal_type = ? AND pushed_ok = 1 ORDER BY id DESC LIMIT 1",
            (code, signal_type),
        ).fetchone()
    if not row or not row["created_at"]:
        return False
    try:
        last_dt = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - last_dt).total_seconds() < cooldown_min * 60
    except Exception:
        return False


async def run_intraday_monitor(force: bool = False) -> dict[str, Any]:
    cfg = get_alert_config()
    if not force and not cfg.get("enabled"):
        return {"checked": 0, "alerts": 0, "skippedReason": "alert_disabled", "details": []}
    if not force and not is_cst_trading_window():
        return {"checked": 0, "alerts": 0, "skippedReason": "outside_trading_hours", "details": []}
    if not force and not await is_ashare_trading_day():
        return {"checked": 0, "alerts": 0, "skippedReason": "market_holiday_closed", "details": []}

    with get_db() as conn:
        holdings = rows_to_dicts(conn.execute("SELECT * FROM holdings ORDER BY updated_at DESC").fetchall())
        watchlist = rows_to_dicts(conn.execute("SELECT * FROM watchlist ORDER BY created_at DESC").fetchall())

    hold_set = {h["code"] for h in holdings}
    targets = [
        {"code": h["code"], "name": h["name"], "market": h.get("market", ""), "is_holding": True, "cost_price": float(h.get("cost_price") or 0), "buy_date": str(h.get("created_at") or "")[:10]}
        for h in holdings
    ]
    for w in watchlist:
        if w["code"] not in hold_set:
            targets.append({"code": w["code"], "name": w["name"], "market": w.get("market", ""), "is_holding": False, "cost_price": 0.0})

    if not targets:
        return {"checked": 0, "alerts": 0, "skippedReason": "no_monitored_stocks", "details": []}

    period = "m15" if cfg.get("period") == "m15" else "m30"
    cooldown_min = int(cfg.get("cooldown_min") or 60)
    min_score = int(cfg.get("min_score") or 80)

    push_lines: list[str] = []
    pending_logs: list[dict[str, Any]] = []
    details: list[dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=12.0) as client:
        quotes = await _fetch_quotes(client, targets)
        sem = asyncio.Semaphore(6)

        async def _one(t: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
            async with sem:
                sym = to_symbol(t["code"], t["market"])
                try:
                    bars = await _fetch_klines(client, sym, period)
                except Exception:
                    bars = []
                d_bars: list[dict[str, Any]] = []
                if t["is_holding"]:
                    try:
                        d_bars = await _fetch_daily_klines(client, sym)
                    except Exception:
                        d_bars = []
                return t, bars, d_bars

        results = await asyncio.gather(*(_one(t) for t in targets))

    for t, bars, d_bars in results:
        q = quotes.get(t["code"])
        price = q["price"] if q else (bars[-1]["close"] if bars else 0.0)
        name = (q["name"] if q else t["name"]) or t["code"]
        sig = analyze_chan_full(bars, period, t["cost_price"] if t["is_holding"] else 0.0, include_chart=False)
        if not sig:
            continue
        sc_obj = calc_v32_score(sig, "", "")
        score_val = sc_obj["score"] or 0

        if t["is_holding"] and cfg.get("alert_sell", True):
            sell_msg = sig["sell_badge"] if sig["sell_level"] == "danger" else None
            st = "HOLD_SELL"
            if not sell_msg and d_bars and t["cost_price"] > 0:
                tinfo = calc_holding_trailing_stop(d_bars, t["cost_price"], price, t.get("buy_date", ""))
                if tinfo and tinfo.get("trail_triggered"):
                    sell_msg = f"🔴 触发回撤5%移动止盈 · 破{tinfo['trail_stop_px']}（峰值{tinfo['peak_px']}，回撤{tinfo['dd_pct']}%）"
                    st = "HOLD_TRAIL_TP"
                elif tinfo and tinfo.get("be_triggered"):
                    sell_msg = f"🔴 触发保本止盈 · 破{tinfo['be_stop_px']}（曾浮盈+{tinfo['peak_pct']}%）"
                    st = "HOLD_BE_TP"
            if not sell_msg and d_bars:
                d_sig = analyze_chan_full(d_bars, "day", t["cost_price"], include_chart=False)
                if d_sig and d_sig["sell_level"] == "danger" and "顶背驰" in str(d_sig.get("sell_badge") or ""):
                    sell_msg = "🔴 日线顶背驰一卖 · 建议离场"
                    st = "HOLD_DAY_SELL"
            if sell_msg:
                if force or not _is_in_cooldown(t["code"], st, cooldown_min):
                    zs = sig["zhongshu"]
                    push_lines.append(
                        f"- **【持仓预警】{name} ({t['code']})** 现价 `{price:.2f}` · {sell_msg}（中枢 {zs['zd']}~{zs['zg']} / 防守 {sig['stop_loss_px']}）"
                    )
                    pending_logs.append({"code": t["code"], "name": name, "signal_type": st, "signal_text": sell_msg, "score": score_val, "price": price})
        elif (not t["is_holding"]) and cfg.get("alert_highwin", True) and sig["buy_type"] and sig["high_win_buy"] and score_val >= min_score:
            st = f"WATCH_{sig['buy_type']}"
            msg = f"🏆 {sig['buy_type']}·{sig['buy_strength']} ({score_val}分)"
            if force or not _is_in_cooldown(t["code"], st, cooldown_min):
                push_lines.append(f"- **【高胜率买点】{name} ({t['code']})** 现价 `{price:.2f}` · {msg}")
                pending_logs.append({"code": t["code"], "name": name, "signal_type": st, "signal_text": msg, "score": score_val, "price": price})

    if push_lines:
        title = f"缠论盘中盯盘预警 ({len(push_lines)}条)"
        body = "\n".join(push_lines) + f"\n\n> 级别: {'15分钟' if period == 'm15' else '30分钟'} · 来自你的私有缠论系统 (FastAPI)"
        ok, err = await send_push_notification(cfg, title, body) if cfg.get("enabled") else (False, "推送开关未开启（仅记录）")
        with get_db() as conn:
            for item in pending_logs:
                conn.execute(
                    """INSERT INTO alert_logs (code, name, signal_type, signal_text, score, price, channel, pushed_ok, error_msg)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (item["code"], item["name"], item["signal_type"], item["signal_text"], item["score"], item["price"], cfg.get("channel", ""), 1 if ok else 0, err),
                )
                details.append({"code": item["code"], "name": item["name"], "signal": item["signal_text"], "pushed": ok, "error": err or None})
        prune_alert_logs(10)

    return {"checked": len(targets), "alerts": len(pending_logs), "details": details}
