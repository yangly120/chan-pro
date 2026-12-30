from datetime import datetime
from typing import Any

from .chan_core import _fmt_bar_date, analyze_chan_full
from .market import fetch_kline_bars


def _calendar_days(d1: str, d2: str) -> int:
    try:
        dt1 = datetime.strptime(d1[:10], "%Y-%m-%d")
        dt2 = datetime.strptime(d2[:10], "%Y-%m-%d")
        return max(1, (dt2 - dt1).days)
    except Exception:
        return 1


async def run_stock_backtest(
    code: str,
    period: str = "m30",
    mode: str = "buy23",
    is_index: bool = False,
) -> dict[str, Any]:
    """
    Strictly causal walk-forward V3.1 Chan backtest on the visible K-line window (up to 320 bars).
    Zero look-ahead bias: bar i only sees bars[:i+1].
    """
    bars = await fetch_kline_bars(code, period, 320, is_raw_symbol=is_index)
    if len(bars) < 90:
        return {"ok": False, "error": "历史 K 线数量不足（少于 90 根），无法回测"}

    n = len(bars)
    start_idx = 65
    trades: list[dict[str, Any]] = []
    pos: dict[str, Any] | None = None

    for i in range(start_idx, n):
        window = bars[max(0, i + 1 - 220) : i + 1]
        cur_bar = bars[i]
        cur_px = float(cur_bar["close"])
        short_dt, full_dt = _fmt_bar_date(cur_bar["date"])
        cal_day = full_dt[:10]

        cost_px = pos["buy_price"] if pos else 0.0
        sig = analyze_chan_full(window, period, cost_px, include_chart=False)
        if not sig:
            continue

        if pos is None:
            btype = sig.get("buy_type")
            bstrength = sig.get("buy_strength") or ""
            should_buy = False
            if mode == "high_win":
                if period == "m30":
                    should_buy = bool(sig.get("high_win_buy"))
                else:
                    should_buy = btype in ("三买", "二买") and bool(sig.get("hist_red"))
            elif mode == "all":
                should_buy = btype in ("三买", "二买", "一买")
            else:  # buy23 (default)
                should_buy = btype in ("三买", "二买")

            if should_buy and i < n - 1:
                pos = {
                    "buy_idx": i,
                    "buy_date": short_dt,
                    "buy_full_date": full_dt,
                    "buy_day": cal_day,
                    "buy_price": round(cur_px, 2),
                    "peak_price": cur_px,
                    "buy_signal": f"{btype}·{bstrength}" if bstrength else str(btype),
                    "high_win": bool(sig.get("high_win_buy")),
                }
        else:
            pos["peak_price"] = max(pos["peak_price"], cur_px)
            # A-share T+1 rule: cannot sell on same calendar day as buy
            if cal_day <= pos["buy_day"]:
                continue

            buy_px = pos["buy_price"]
            pnl_pct = ((cur_px / buy_px) - 1.0) * 100.0 if buy_px > 0 else 0.0
            peak_pct = ((pos["peak_price"] / buy_px) - 1.0) * 100.0 if buy_px > 0 else 0.0
            dd_from_peak = ((pos["peak_price"] - cur_px) / pos["peak_price"]) * 100.0 if pos["peak_price"] > 0 else 0.0

            sell_reason = ""
            badge = str(sig.get("sell_badge") or "")
            hard_sl = -8.0 if period == "day" else -6.0
            be_trigger = 5.0 if period == "day" else 3.0
            if pnl_pct <= hard_sl:
                sell_reason = f"{int(hard_sl)}%硬止损"
            elif peak_pct >= 8.0 and dd_from_peak >= 5.0:
                sell_reason = "峰值回撤止盈"
            elif peak_pct >= be_trigger and pnl_pct <= 0.5:
                sell_reason = "保本止盈"
            elif sig.get("sell_level") == "danger" and "顶背驰" in badge:
                sell_reason = "顶背驰一卖"
            elif sig.get("sell_level") == "danger" and "跌破中枢" in badge:
                sell_reason = "破中枢止损"

            if sell_reason:
                trades.append(
                    {
                        "buy_date": pos["buy_date"],
                        "buy_full_date": pos["buy_full_date"],
                        "sell_date": short_dt,
                        "sell_full_date": full_dt,
                        "buy_price": buy_px,
                        "sell_price": round(cur_px, 2),
                        "pnl_pct": round(pnl_pct, 2),
                        "hold_days": _calendar_days(pos["buy_full_date"], full_dt),
                        "buy_signal": pos["buy_signal"],
                        "sell_signal": sell_reason,
                        "high_win": pos["high_win"],
                        "is_open": False,
                    }
                )
                pos = None

    # Record open position at end of window
    if pos is not None:
        last_bar = bars[-1]
        cur_px = float(last_bar["close"])
        short_dt, full_dt = _fmt_bar_date(last_bar["date"])
        pnl_pct = ((cur_px / pos["buy_price"]) - 1.0) * 100.0 if pos["buy_price"] > 0 else 0.0
        trades.append(
            {
                "buy_date": pos["buy_date"],
                "buy_full_date": pos["buy_full_date"],
                "sell_date": short_dt,
                "sell_full_date": full_dt,
                "buy_price": pos["buy_price"],
                "sell_price": round(cur_px, 2),
                "pnl_pct": round(pnl_pct, 2),
                "hold_days": _calendar_days(pos["buy_full_date"], full_dt),
                "buy_signal": pos["buy_signal"],
                "sell_signal": "持仓中(未平仓)",
                "high_win": pos["high_win"],
                "is_open": True,
            }
        )

    # Compute equity curve, win rate, max drawdown, buy-and-hold benchmark
    equity = 1.0
    peak_eq = 1.0
    max_dd = 0.0
    wins: list[float] = []
    losses: list[float] = []
    hold_days_list: list[int] = []

    for tr in trades:
        p = float(tr["pnl_pct"])
        equity *= 1.0 + p / 100.0
        peak_eq = max(peak_eq, equity)
        dd = ((peak_eq - equity) / peak_eq) * 100.0 if peak_eq > 0 else 0.0
        max_dd = max(max_dd, dd)
        hold_days_list.append(int(tr["hold_days"]))
        if p > 0:
            wins.append(p)
        else:
            losses.append(p)

    total = len(trades)
    win_rate = round((len(wins) / total) * 100.0, 1) if total > 0 else 0.0
    avg_pnl = round(sum(float(t["pnl_pct"]) for t in trades) / total, 2) if total > 0 else 0.0
    avg_win = round(sum(wins) / len(wins), 2) if wins else 0.0
    avg_loss = round(abs(sum(losses) / len(losses)), 2) if losses else 0.0
    rr = round(avg_win / avg_loss, 2) if avg_loss > 0 else (99.0 if wins else 0.0)
    avg_hold = round(sum(hold_days_list) / total, 1) if total > 0 else 0.0

    base_px = float(bars[start_idx]["close"])
    end_px = float(bars[-1]["close"])
    bh_pct = round(((end_px / base_px) - 1.0) * 100.0, 2) if base_px > 0 else 0.0
    _, start_full = _fmt_bar_date(bars[start_idx]["date"])
    _, end_full = _fmt_bar_date(bars[-1]["date"])

    return {
        "ok": True,
        "code": code,
        "period": period,
        "mode": mode,
        "range": f"{start_full[:10]} ~ {end_full[:10]}",
        "bars_tested": n - start_idx,
        "summary": {
            "total": total,
            "wins": len(wins),
            "losses": len(losses),
            "win_rate": win_rate,
            "strategy_return_pct": round((equity - 1.0) * 100.0, 2),
            "buy_hold_pct": bh_pct,
            "avg_pnl_pct": avg_pnl,
            "avg_win_pct": avg_win,
            "avg_loss_pct": avg_loss,
            "profit_loss_ratio": rr,
            "max_drawdown_pct": round(max_dd, 2),
            "avg_hold_days": avg_hold,
        },
        "trades": trades,
    }
