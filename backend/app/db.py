import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import D1_SEED_PATH, DB_PATH, DEFAULT_AI_CONFIG, DEFAULT_ALERT_CONFIG

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS holdings (
  code TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  industry TEXT DEFAULT '',
  market TEXT DEFAULT '',
  cost_price REAL DEFAULT 0,
  shares INTEGER DEFAULT 0,
  note TEXT DEFAULT '',
  created_at TEXT DEFAULT (datetime('now')),
  updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS watchlist (
  code TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  industry TEXT DEFAULT '',
  market TEXT DEFAULT '',
  note TEXT DEFAULT '',
  created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS trades (
  id TEXT PRIMARY KEY,
  code TEXT NOT NULL,
  name TEXT NOT NULL,
  industry TEXT DEFAULT '',
  market TEXT DEFAULT '',
  buy_date TEXT DEFAULT '',
  sell_date TEXT DEFAULT '',
  buy_price REAL DEFAULT 0,
  sell_price REAL DEFAULT 0,
  shares INTEGER DEFAULT 0,
  pnl_amount REAL DEFAULT 0,
  pnl_pct REAL DEFAULT 0,
  buy_signal TEXT DEFAULT '',
  sell_signal TEXT DEFAULT '',
  discipline TEXT DEFAULT '',
  note TEXT DEFAULT '',
  created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_trades_sell_date ON trades(sell_date DESC);

CREATE TABLE IF NOT EXISTS screen_snapshots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  snap_date TEXT NOT NULL,
  code TEXT NOT NULL,
  name TEXT NOT NULL,
  industry TEXT DEFAULT '',
  buy_type TEXT DEFAULT '',
  score INTEGER DEFAULT 0,
  entry_price REAL DEFAULT 0,
  created_at TEXT DEFAULT (datetime('now')),
  UNIQUE(snap_date, code)
);
CREATE INDEX IF NOT EXISTS idx_snap_date ON screen_snapshots(snap_date DESC);

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value_json TEXT NOT NULL,
  updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS alert_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL,
  name TEXT DEFAULT '',
  signal_type TEXT NOT NULL,
  signal_text TEXT NOT NULL,
  score INTEGER,
  price REAL,
  channel TEXT DEFAULT '',
  pushed_ok INTEGER DEFAULT 0,
  error_msg TEXT DEFAULT '',
  created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_alert_logs_created ON alert_logs(created_at DESC);
"""


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(SCHEMA_SQL)
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(trades)").fetchall()}
        if "discipline" not in cols:
            conn.execute("ALTER TABLE trades ADD COLUMN discipline TEXT DEFAULT ''")
        # Auto-seed once from exported Cloudflare D1 JSON if DB is empty
        seeded = conn.execute("SELECT value_json FROM settings WHERE key = 'd1_seeded_v1'").fetchone()
        if not seeded and D1_SEED_PATH.exists():
            _seed_from_d1_export(conn, D1_SEED_PATH)


def _seed_from_d1_export(conn: sqlite3.Connection, seed_path: Path) -> None:
    try:
        raw = seed_path.read_text(encoding="utf-8-sig").strip()
        blocks = json.loads(raw)
        if not isinstance(blocks, list) or len(blocks) < 4:
            return
        holdings = blocks[0].get("results") or []
        watchlist = blocks[1].get("results") or []
        trades = blocks[2].get("results") or []
        settings = blocks[3].get("results") or []

        for h in holdings:
            conn.execute(
                """INSERT OR IGNORE INTO holdings (code, name, industry, market, cost_price, shares, note, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    h.get("code", ""),
                    h.get("name", ""),
                    h.get("industry", ""),
                    h.get("market", ""),
                    float(h.get("cost_price") or 0),
                    int(h.get("shares") or 0),
                    h.get("note", ""),
                    h.get("created_at") or _utc_now(),
                    h.get("updated_at") or _utc_now(),
                ),
            )
        for w in watchlist:
            conn.execute(
                """INSERT OR IGNORE INTO watchlist (code, name, industry, market, note, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    w.get("code", ""),
                    w.get("name", ""),
                    w.get("industry", ""),
                    w.get("market", ""),
                    w.get("note", ""),
                    w.get("created_at") or _utc_now(),
                ),
            )
        for t in trades:
            conn.execute(
                """INSERT OR IGNORE INTO trades
                   (id, code, name, industry, market, buy_date, sell_date, buy_price, sell_price, shares, pnl_amount, pnl_pct, buy_signal, sell_signal, note, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    t.get("id", ""),
                    t.get("code", ""),
                    t.get("name", ""),
                    t.get("industry", ""),
                    t.get("market", ""),
                    t.get("buy_date", ""),
                    t.get("sell_date", ""),
                    float(t.get("buy_price") or 0),
                    float(t.get("sell_price") or 0),
                    int(t.get("shares") or 0),
                    float(t.get("pnl_amount") or 0),
                    float(t.get("pnl_pct") or 0),
                    t.get("buy_signal", ""),
                    t.get("sell_signal", ""),
                    t.get("note", ""),
                    t.get("created_at") or _utc_now(),
                ),
            )
        for s in settings:
            if s.get("key") and s.get("value_json"):
                conn.execute(
                    """INSERT INTO settings (key, value_json, updated_at) VALUES (?, ?, datetime('now'))
                       ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=datetime('now')""",
                    (s["key"], s["value_json"]),
                )
        conn.execute(
            "INSERT INTO settings (key, value_json, updated_at) VALUES ('d1_seeded_v1', ?, datetime('now'))",
            (json.dumps({"seeded_at": _utc_now()}),),
        )
    except Exception as exc:
        print(f"[db] D1 seed skipped: {exc}")


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def get_setting_json(key: str, default: Any) -> Any:
    with get_db() as conn:
        row = conn.execute("SELECT value_json FROM settings WHERE key = ?", (key,)).fetchone()
    if not row:
        return default.copy() if isinstance(default, dict) else default
    try:
        parsed = json.loads(row["value_json"])
        if isinstance(default, dict) and isinstance(parsed, dict):
            return {**default, **parsed}
        return parsed
    except Exception:
        return default.copy() if isinstance(default, dict) else default


def set_setting_json(key: str, value: Any) -> None:
    with get_db() as conn:
        conn.execute(
            """INSERT INTO settings (key, value_json, updated_at) VALUES (?, ?, datetime('now'))
               ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=datetime('now')""",
            (key, json.dumps(value, ensure_ascii=False)),
        )


def get_alert_config() -> dict[str, Any]:
    return get_setting_json("alert_config", DEFAULT_ALERT_CONFIG)


def get_ai_config() -> dict[str, Any]:
    return get_setting_json("ai_config", DEFAULT_AI_CONFIG)


def prune_alert_logs(keep: int = 10) -> None:
    with get_db() as conn:
        conn.execute(
            "DELETE FROM alert_logs WHERE id NOT IN (SELECT id FROM alert_logs ORDER BY id DESC LIMIT ?)",
            (keep,),
        )
