import math
from typing import Any


def _r(v: float, digits: int = 2) -> float:
    return round(float(v), digits)


def _ema(vals: list[float], n: int) -> list[float]:
    k = 2.0 / (n + 1)
    out = [vals[0] if vals else 0.0]
    for i in range(1, len(vals)):
        out.append(vals[i] * k + out[-1] * (1.0 - k))
    return out


def compute_macd(closes: list[float]) -> tuple[list[float], list[float], list[float]]:
    ema12 = _ema(closes, 12)
    ema26 = _ema(closes, 26)
    dif = [ema12[i] - ema26[i] for i in range(len(closes))]
    dea = _ema(dif, 9)
    hist = [(dif[i] - dea[i]) * 2.0 for i in range(len(closes))]
    return dif, dea, hist


def compute_kdj(highs: list[float], lows: list[float], closes: list[float], period: int = 9) -> tuple[list[float], list[float], list[float]]:
    ks, ds, js = [], [], []
    k, d = 50.0, 50.0
    for i in range(len(closes)):
        s = max(0, i - period + 1)
        hn = max(highs[s : i + 1])
        ln = min(lows[s : i + 1])
        rsv = ((closes[i] - ln) / (hn - ln)) * 100.0 if hn > ln else 50.0
        k = (2.0 / 3.0) * k + (1.0 / 3.0) * rsv
        d = (2.0 / 3.0) * d + (1.0 / 3.0) * k
        j = 3.0 * k - 2.0 * d
        ks.append(k)
        ds.append(d)
        js.append(j)
    return ks, ds, js


def compute_boll(closes: list[float], period: int = 20, mult: float = 2.0) -> tuple[list[float | None], list[float | None], list[float | None]]:
    ups: list[float | None] = []
    mids: list[float | None] = []
    dns: list[float | None] = []
    for i in range(len(closes)):
        if i < period - 1:
            ups.append(None)
            mids.append(None)
            dns.append(None)
        else:
            win = closes[i - period + 1 : i + 1]
            mean = sum(win) / period
            std = math.sqrt(sum((v - mean) ** 2 for v in win) / period)
            ups.append(_r(mean + mult * std, 2))
            mids.append(_r(mean, 2))
            dns.append(_r(mean - mult * std, 2))
    return ups, mids, dns


def _percentile(vals: list[float], p: float) -> float:
    s = sorted(vals)
    return s[int((len(s) - 1) * p)]


def _fmt_bar_date(raw: str) -> tuple[str, str]:
    s = str(raw or "").strip()
    if len(s) == 12 and s.isdigit():
        # YYYYMMDDHHMM -> MM-DD HH:MM, YYYY-MM-DD
        full_d = f"{s[0:4]}-{s[4:6]}-{s[6:8]}"
        short_d = f"{s[4:6]}-{s[6:8]} {s[8:10]}:{s[10:12]}"
        return short_d, full_d
    if len(s) >= 10:
        return s[:16], s[:10]
    return s, s


def calc_tech_score(a: dict[str, Any] | None, daily_tag: str = "", sector_tag: str = "", code: str = "") -> dict[str, Any]:
    """
    V3.5 Smooth All-Weather 100-Point Scoring System (verified on 2,987 stocks x 21,822 all-weather trades):
      1. 买点结构与日线 (20分): 三买12 / 二买6 + 日线强共振+8 / 日线中枢内+4
      2. 均线与MACD趋势 (26分): 站MA120+8(破位-10) + 均线多头+5 + MACD红柱+7 + DIF>0+6
      3. 平滑量价与斜率 (34分): BOLL平滑(0~12) + KDJ-J平滑(0~10) + 量比倒U(0~6, >=2.1扣-2) + 近5日涨幅倒U(0~6)
      4. 弹性、中枢与板块 (20分): 创/科弹性+8 + 中枢<5%+4 + 板块三买+8(之上+4, 板块二买-6, 破位/顶背驰-10)
    """
    if not a or not a.get("buy_type"):
        return {"score": None, "detail": ""}
    buy_type = a["buy_type"]
    buy_strength = a.get("buy_strength") or ""
    zs_w = float(a.get("zs_width_pct") or 0.0)
    bp = float(a.get("boll_pos") if a.get("boll_pos") is not None else 0.5)
    jj = float(a.get("kdj_j") if a.get("kdj_j") is not None else 50.0)
    vr = float(a.get("vol_ratio") if a.get("vol_ratio") is not None else 1.0)
    r5 = float(a.get("ret5_pct") if a.get("ret5_pct") is not None else 0.0)

    # 1. Structure & Daily (max 20)
    s_struct = 12.0 if buy_type == "三买" else (10.0 if (buy_type == "二买" and "中枢之上" in buy_strength) else (6.0 if buy_type == "二买" else 2.0))
    if "强共振" in daily_tag:
        s_struct += 8.0
    elif "共振" in daily_tag:
        s_struct += 4.0

    # 2. Trend & MACD (max 26)
    s_trend = (
        (8.0 if a.get("above_ma120") else -10.0)
        + (5.0 if a.get("ma_bull") else 0.0)
        + (7.0 if a.get("hist_red") else 0.0)
        + (6.0 if a.get("dif_above_0") else 0.0)
    )

    # 3. Smooth Continuous Momentum & Slope (max 34)
    if bp <= 0.45:
        s_boll = 0.0
    elif bp <= 0.92:
        s_boll = 12.0 * (bp - 0.45) / 0.47
    elif bp <= 1.10:
        s_boll = 12.0 - 2.0 * (bp - 0.92) / 0.18
    else:
        s_boll = 10.0

    if jj <= 20.0:
        s_kdj = 0.0
    elif jj <= 90.0:
        s_kdj = 10.0 * (jj - 20.0) / 70.0
    elif jj <= 110.0:
        s_kdj = 10.0 - 2.0 * (jj - 90.0) / 20.0
    else:
        s_kdj = 8.0

    if vr < 0.7:
        s_vr = 1.5
    elif vr <= 1.6:
        s_vr = 1.5 + 4.5 * (vr - 0.7) / 0.9
    elif vr <= 2.1:
        s_vr = 6.0 * (2.1 - vr) / 0.5
    else:
        s_vr = -2.0

    if r5 <= 0.0:
        s_r5 = 0.0
    elif r5 <= 8.5:
        s_r5 = 6.0 * (r5 / 8.5)
    elif r5 <= 16.0:
        s_r5 = max(1.0, 6.0 - 5.0 * (r5 - 8.5) / 7.5)
    else:
        s_r5 = 1.0

    s_mom = s_boll + s_kdj + s_vr + s_r5

    # 4. Elasticity, Zhongshu & Sector (max 20)
    s_ext = (8.0 if str(code or "").startswith(("30", "688")) else 0.0) + (4.0 if (0 < zs_w < 5.0) else 0.0)
    if sector_tag == "板块三买":
        s_ext += 8.0
    elif sector_tag == "板块中枢之上":
        s_ext += 4.0
    elif sector_tag == "板块二买":
        s_ext -= 6.0
    elif sector_tag and ("顶背驰" in sector_tag or "破位" in sector_tag):
        s_ext -= 10.0

    total = max(0, min(100, round(s_struct + s_trend + s_mom + s_ext)))
    detail = (
        f"结构{round(s_struct)} + 趋势{round(s_trend)} + 动量{round(s_mom)} + "
        f"弹性板块{round(s_ext) if s_ext >= 0 else f'({round(s_ext)})'} = {total}分 | "
        f"5日{r5:+.1f}% · KDJ({jj:.0f}) · BOLL({bp:.2f}) · 量比({vr:.2f})"
    )
    return {"score": total, "detail": detail}


def calc_continuation_indicator(a: dict[str, Any] | None, code: str = "", sector_tag: str = "") -> dict[str, Any]:
    """
    V3.3 5-Factor Continuation Indicator (verified across 2,987 stocks x 15 months):
      1. 板块三买/板块二买 (+1)
      2. 窄中枢紧凑蓄势 <3% (+1)
      3. 紧贴中枢上沿 <=5% (+1)
      4. 有量能点火 vol_ratio >= 0.85 (+1)
      5. 高弹性股性 创业/科创 (+1)
    """
    if not a or not a.get("buy_type"):
        return {"score": 0, "tag": "", "detail": ""}
    hits: list[str] = []
    if sector_tag in ("板块三买", "板块二买"):
        hits.append(sector_tag)
    zs_w = float(a.get("zs_width_pct") or 0.0)
    if 0 < zs_w < 3.0:
        hits.append(f"窄中枢({zs_w}%)")
    zg = float((a.get("zhongshu") or {}).get("zg") or 0.0)
    px = float(a.get("price") or 0.0)
    if zg > 0 and px > 0 and ((px / zg) - 1.0) * 100.0 <= 5.0:
        hits.append("贴上沿≤5%")
    vr = float(a.get("vol_ratio") or 0.0)
    if vr >= 0.85:
        hits.append(f"有量能({vr})")
    c = str(code or "")
    if c.startswith(("30", "688")):
        hits.append("创业弹性" if c.startswith("30") else "科创弹性")

    cnt = len(hits)
    tag = f"🔥 极强延续({cnt}/5)" if cnt >= 4 else (f"⚡ 强延续({cnt}/5)" if cnt == 3 else f"延续一般({cnt}/5)")
    detail = f"延续性因子 {cnt}/5：{' · '.join(hits)}" if hits else ""
    return {"score": cnt, "tag": tag, "detail": detail}


def calc_holding_trailing_stop(
    d_bars: list[dict[str, Any]],
    cost_price: float,
    cur_px: float,
    buy_date: str = "",
) -> dict[str, Any] | None:
    """
    Compute exact V3.5 S1 trailing TP / breakeven stop price from holding peak since buy_date:
      - peak_pct >= 8%: trailing stop = peak_px * 0.95 (triggered when cur_px <= trail_stop_px)
      - peak_pct >= 3%: breakeven stop = cost_price * 1.005 (triggered when cur_px <= be_stop_px)
    """
    if cost_price <= 0 or cur_px <= 0:
        return None
    bday = str(buy_date or "").strip()[:10]
    since = [b for b in (d_bars or []) if str(b.get("date") or "")[:10] >= bday] if bday else (d_bars[-20:] if d_bars else [])
    if not since:
        since = d_bars[-5:] if d_bars else []
    peak_px = max(cur_px, max((float(b.get("high") or 0) for b in since), default=cur_px))
    peak_pct = _r((peak_px / cost_price - 1.0) * 100.0, 2)
    dd_pct = _r(((peak_px - cur_px) / peak_px) * 100.0, 2) if peak_px > 0 else 0.0

    trail_stop_px = _r(peak_px * 0.95, 2) if peak_pct >= 8.0 else None
    trail_triggered = bool(trail_stop_px is not None and (cur_px <= trail_stop_px or dd_pct >= 5.0))
    be_stop_px = _r(cost_price * 1.005, 2) if (peak_pct >= 3.0 and trail_stop_px is None) else None
    be_triggered = bool(be_stop_px is not None and cur_px <= be_stop_px)

    return {
        "peak_px": _r(peak_px, 2),
        "peak_pct": peak_pct,
        "dd_pct": dd_pct,
        "trail_stop_px": trail_stop_px,
        "trail_triggered": trail_triggered,
        "be_stop_px": be_stop_px,
        "be_triggered": be_triggered,
    }


def analyze_chan_full(bars: list[dict[str, Any]], period: str = "m30", cost_price: float = 0.0, include_chart: bool = False) -> dict[str, Any] | None:
    n = len(bars)
    if n < 40:
        return None
    closes = [b["close"] for b in bars]
    highs = [b["high"] for b in bars]
    lows = [b["low"] for b in bars]

    dif, dea, hist = compute_macd(closes)
    kdj_k, kdj_d, kdj_j_arr = compute_kdj(highs, lows, closes, 9)
    boll_up, boll_mid, boll_dn = compute_boll(closes, 20, 2.0)

    # 1. Inclusion merge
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

    # 2. Strokes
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

    # 3. Zhongshus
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
            # If the final stroke breaks cleanly out of [zd0, zg0] without returning,
            # it is the leaving segment (离开段) rather than part of the Zhongshu box.
            box_end_k = end_k
            if box_end_k > zi + 2:
                last_st = strokes[box_end_k]
                if (last_st["dir"] == "up" and last_st["end_px"] > zg0 * 1.015) or (
                    last_st["dir"] == "down" and last_st["end_px"] < zd0 * 0.985
                ):
                    box_end_k -= 1
            zones.append(
                {
                    "start_stroke": zi,
                    "end_stroke": end_k,
                    "start_idx": strokes[zi]["start_idx"],
                    "end_idx": strokes[box_end_k]["end_idx"],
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

    # 4. Divergence + MACD area ratio
    bottom_div, top_div = False, False
    div_info: dict[str, Any] | None = None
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
                    pa, ca = enter_s["macd_area"], c_s["macd_area"]
                    div_info = {"type": "底背驰", "prev_area": _r(pa, 2), "cur_area": _r(ca, 2), "shrink_pct": _r((1.0 - ca / pa) * 100.0, 0) if pa > 0 else 0}
            elif tail_low < zd and tail_low < enter_s["end_px"] * 1.01 and tail_dn < enter_s["macd_area"] * 0.8:
                bottom_div = True
                pa, ca = enter_s["macd_area"], tail_dn
                div_info = {"type": "底背驰", "prev_area": _r(pa, 2), "cur_area": _r(ca, 2), "shrink_pct": _r((1.0 - ca / pa) * 100.0, 0) if pa > 0 else 0}
        if enter_s["dir"] == "up":
            ul = [s for s in after_s if s["dir"] == "up"]
            if ul:
                c_s = ul[-1]
                if c_s["end_px"] >= zg and c_s["end_px"] > enter_s["end_px"] * 0.99 and (
                    c_s["macd_area"] < enter_s["macd_area"] * 0.85 or c_s["len_pct"] < enter_s["len_pct"] * 0.85
                ):
                    top_div = True
                    pa, ca = enter_s["macd_area"], c_s["macd_area"]
                    div_info = {"type": "顶背驰", "prev_area": _r(pa, 2), "cur_area": _r(ca, 2), "shrink_pct": _r((1.0 - ca / pa) * 100.0, 0) if pa > 0 else 0}
            elif tail_high > zg and tail_high > enter_s["end_px"] * 0.99 and tail_up < enter_s["macd_area"] * 0.8:
                top_div = True
                pa, ca = enter_s["macd_area"], tail_up
                div_info = {"type": "顶背驰", "prev_area": _r(pa, 2), "cur_area": _r(ca, 2), "shrink_pct": _r((1.0 - ca / pa) * 100.0, 0) if pa > 0 else 0}

    if not bottom_div and len(strokes) >= 3:
        ds = [s for s in strokes[-5:] if s["dir"] == "down"]
        if len(ds) >= 2 and ds[-1]["end_px"] < ds[-2]["end_px"] and ds[-1]["macd_area"] < ds[-2]["macd_area"] * 0.8:
            bottom_div = True
            pa, ca = ds[-2]["macd_area"], ds[-1]["macd_area"]
            div_info = {"type": "底背驰", "prev_area": _r(pa, 2), "cur_area": _r(ca, 2), "shrink_pct": _r((1.0 - ca / pa) * 100.0, 0) if pa > 0 else 0}
    if not top_div and len(strokes) >= 3:
        us = [s for s in strokes[-5:] if s["dir"] == "up"]
        if len(us) >= 2 and us[-1]["end_px"] > us[-2]["end_px"] and us[-1]["macd_area"] < us[-2]["macd_area"] * 0.8:
            top_div = True
            pa, ca = us[-2]["macd_area"], us[-1]["macd_area"]
            div_info = {"type": "顶背驰", "prev_area": _r(pa, 2), "cur_area": _r(ca, 2), "shrink_pct": _r((1.0 - ca / pa) * 100.0, 0) if pa > 0 else 0}

    # 5. Sell diagnosis
    pos_label = "中枢之上（多头强势区）" if cur_px > zg else ("中枢内部（震荡区间）" if cur_px >= zd else "中枢之下（弱势区）")
    recent12_low = min(lows[-12:])
    stop_loss_px = _r(zg * 0.995, 2) if cur_px > zg else (_r(zd * 0.99, 2) if cur_px >= zd else _r(recent12_low * 0.99, 2))
    pnl_pct = _r((cur_px / cost_price - 1.0) * 100.0, 2) if cost_price and cost_price > 0 else None
    zs_width_pct = _r((zg / zd - 1.0) * 100.0, 2) if zd > 0 else 0.0

    hard_sl = -8.0 if period == "day" else -6.0
    if pnl_pct is not None and pnl_pct <= hard_sl:
        sell_badge = f"🔴 触发{int(hard_sl)}%硬止损 · 严禁死扛"
        sell_level = "danger"
    elif period == "day" and top_div and (recent_top or (cur_hist < prev_hist and cur_hist <= 0)):
        sell_badge = "🔴 顶背驰一卖 · 建议离场" if (pnl_pct is not None and pnl_pct < 0) else "🔴 顶背驰一卖 · 建议止盈"
        sell_level = "danger"
    elif cur_px < zd and not bottom_div:
        sell_badge = "🔴 跌破中枢下沿 · 建议止损"
        sell_level = "danger"
    elif top_div:
        sell_badge = "🟡 30m顶背驰 · 留意回撤（按保本/移动止盈）" if period != "day" else "🟡 警惕顶背驰 · 逢高减仓"
        sell_level = "warn"
    elif cur_px > zg:
        sell_badge = "🟢 趋势持股 · 中枢之上"
        sell_level = "safe"
    elif cur_px < zd and bottom_div:
        sell_badge = "🟡 中枢下底背驰 · 观察止跌"
        sell_level = "warn"
    else:
        sell_badge = "⚪ 中枢震荡 · 高抛低吸"
        sell_level = "neutral"

    ma20 = (sum(closes[-20:]) / 20.0) if n >= 20 else None
    ma60 = (sum(closes[-60:]) / 60.0) if n >= 60 else None
    ma_slice = closes[-120:] if n >= 120 else closes
    ma120 = (sum(ma_slice) / len(ma_slice)) if len(ma_slice) >= 60 else None
    above_ma120 = bool(ma120 is not None and cur_px > ma120)
    ma_bull = bool(ma20 is not None and ma60 is not None and ma120 is not None and cur_px > ma20 > ma60 > ma120)

    # 6. Buy classification (V3.3: strict high-win-rate only — drop m30/m15 1st-buy & below-MA120 noise)
    buy_type, buy_strength, buy2_jump = None, "", 0.0
    if sell_level != "danger" and not top_div:
        # Require above_ma120 on m30/m15 for 3rd/2nd buy (eliminates 34% win-rate downtrend traps)
        allow_trend_buy = above_ma120 if period != "day" else True
        if allow_trend_buy and zs and cur_px > zg:
            after_s = strokes[zs["end_stroke"] + 1 :]
            pb_low = None
            if len(after_s) >= 2 and after_s[-2]["dir"] == "up" and after_s[-1]["dir"] == "down":
                pb_low = after_s[-1]["end_px"]
            elif len(after_s) >= 3 and after_s[-3]["dir"] == "up" and after_s[-2]["dir"] == "down" and after_s[-1]["dir"] == "up" and after_s[-2]["end_idx"] >= n - 12:
                pb_low = after_s[-2]["end_px"]
            elif (
                not after_s
                and zs["end_stroke"] >= zs["start_stroke"] + 4
                and strokes[zs["end_stroke"]]["dir"] == "down"
                and strokes[zs["end_stroke"] - 1]["high"] > zg * 1.03
                and strokes[zs["end_stroke"]]["end_idx"] >= n - 15
            ):
                pb_low = strokes[zs["end_stroke"]]["end_px"]

            if pb_low is not None and pb_low >= zg * 0.99 and pb_low <= cur_px <= zg * 1.10 and cur_px >= prev_px * 0.995:
                buy_type, buy_strength = "三买", "突破中枢回踩不破"
            elif zs["end_idx"] >= n - 45:
                post_high = max(highs[zs["end_idx"] :])
                recent_low = min(lows[-8:])
                if post_high > zg * 1.02 and recent_low >= zg * 0.992 and cur_px <= zg * 1.10 and cur_px >= prev_px * 0.995:
                    buy_type, buy_strength = "三买", "回踩中枢上沿企稳"

        if allow_trend_buy and not buy_type and len(strokes) >= 3:
            bs = [s for s in strokes[-4:] if s["dir"] == "down"]
            if len(bs) >= 2:
                prev_low, cur_low = bs[-2]["end_px"], bs[-1]["end_px"]
                # V3.3: On m30/m15 only keep strong 二买·中枢之上·强势 (cur_low >= zg); on day allow 中枢之中
                min_low_bound = zg * 0.995 if period != "day" else zd * 0.99
                if bs[-1]["end_idx"] >= n - 25 and cur_low >= min_low_bound and cur_low > prev_low * 1.005 and cur_low <= cur_px <= cur_low * 1.10 and cur_px <= zg * 1.15:
                    if recent_bot or cur_hist > prev_hist:
                        buy_type = "二买"
                        buy2_jump = _r((cur_low / prev_low - 1.0) * 100.0, 2) if prev_low > 0 else 0.0
                        buy_strength = "中枢之上·强势" if cur_low >= zg else "中枢之中·震荡"

        # V3.3: 1st-buy only allowed on Daily level (m30/m15 1st-buy lost -0.55%/trade in 1,988-stock test)
        recent15_low = min(lows[-15:])
        if period == "day" and not buy_type and bottom_div and cur_px <= zd * 1.01 and cur_px <= recent15_low * 1.05 and recent_bot and cur_hist > 0:
            buy_type = "一买"
            buy_strength = "底背驰转折"

    kdj_j = _r(kdj_j_arr[-1], 1)
    b_up, b_dn = boll_up[-1], boll_dn[-1]
    boll_pos = _r((cur_px - b_dn) / (b_up - b_dn), 2) if (b_up is not None and b_dn is not None and b_up > b_dn) else 0.5

    v5 = sum(b.get("vol", 0.0) for b in bars[-5:]) / max(len(bars[-5:]), 1)
    v20 = sum(b.get("vol", 0.0) for b in bars[-20:]) / max(len(bars[-20:]), 1)
    vol_ratio = _r(v5 / v20, 2) if v20 > 0 else 1.0

    lookback_5d = 40 if period == "m30" else (80 if period == "m15" else 5)
    base_5d = closes[-1 - lookback_5d] if n > lookback_5d else closes[0]
    ret5_pct = _r((cur_px / base_5d - 1.0) * 100.0, 2) if base_5d > 0 else 0.0

    is_m30 = period == "m30"
    # V3.3 High-Win Formula (1,988-stock 15-month m30 verified: 69.35% win rate / +1.56% avg with -6% SL, +3% BE, +8% uncapped 5% trail)
    high_win_buy = bool(
        (is_m30 and buy_type == "三买" and ma_bull and 50.0 <= kdj_j <= 85.0 and 0.50 <= boll_pos <= 0.85 and cur_px <= zg * 1.08)
        or (is_m30 and buy_type == "二买" and buy_strength == "中枢之上·强势" and ma_bull and kdj_j <= 85.0 and cur_px <= zg * 1.12 and cur_hist > 0 and 0.45 <= boll_pos <= 0.85)
    )

    warn_tags = []
    if vol_ratio > 1.2:
        warn_tags.append("放量分歧")
    if kdj_j >= 100:
        warn_tags.append("J值偏高")
    if boll_pos > 0.9:
        warn_tags.append("贴上轨")

    out: dict[str, Any] = {
        "period": period,
        "price": _r(cur_px, 2),
        "pnl_pct": pnl_pct,
        "zhongshu": {"zg": zg, "zd": zd},
        "zs_width_pct": zs_width_pct,
        "pos_label": pos_label,
        "bottom_div": bottom_div,
        "top_div": top_div,
        "div_info": div_info,
        "buy_type": buy_type,
        "buy_strength": buy_strength,
        "sell_badge": sell_badge,
        "sell_level": sell_level,
        "stop_loss_px": stop_loss_px,
        "kdj_j": kdj_j,
        "boll_pos": boll_pos,
        "vol_ratio": vol_ratio,
        "ret5_pct": ret5_pct,
        "above_ma120": above_ma120,
        "ma_bull": ma_bull,
        "dif_above_0": dif[-1] > 0,
        "hist_red": cur_hist > 0,
        "high_win_buy": high_win_buy,
        "warn_tags": warn_tags,
    }

    if include_chart:
        view_n = min(800, n)
        offset = n - view_n
        v_bars = bars[offset:]
        fmt_dates = [_fmt_bar_date(b["date"]) for b in v_bars]
        dates = [d[0] for d in fmt_dates]
        full_dates = [d[1] for d in fmt_dates]

        zs_boxes = []
        valid_zones = [z for z in zones if z["end_idx"] >= offset]
        for idx_z, z in enumerate(valid_zones):
            zs_boxes.append(
                {
                    "start_date": dates[max(0, z["start_idx"] - offset)],
                    "end_date": dates[min(view_n - 1, z["end_idx"] - offset)],
                    "zg": z["zg"],
                    "zd": z["zd"],
                    "is_latest": idx_z == len(valid_zones) - 1,
                    "index": idx_z + 1,
                }
            )
        stroke_points = []
        for st in strokes:
            if st["end_idx"] >= offset:
                if not stroke_points and st["start_idx"] >= offset:
                    stroke_points.append([dates[st["start_idx"] - offset], _r(st["start_px"], 2)])
                stroke_points.append([dates[st["end_idx"] - offset], _r(st["end_px"], 2)])

        out["chart"] = {
            "dates": dates,
            "full_dates": full_dates,
            "ohlc": [[b["open"], b["close"], b["low"], b["high"]] for b in v_bars],
            "dif": [_r(v, 3) for v in dif[offset:]],
            "dea": [_r(v, 3) for v in dea[offset:]],
            "hist": [_r(v, 3) for v in hist[offset:]],
            "kdj_k": [_r(v, 1) for v in kdj_k[offset:]],
            "kdj_d": [_r(v, 1) for v in kdj_d[offset:]],
            "kdj_j": [_r(v, 1) for v in kdj_j_arr[offset:]],
            "boll_up": boll_up[offset:],
            "boll_mid": boll_mid[offset:],
            "boll_dn": boll_dn[offset:],
            "zs_box": zs_boxes[-1] if zs_boxes else None,
            "zs_boxes": zs_boxes,
            "stroke_points": stroke_points,
        }
    return out
