import json
import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from zoneinfo import ZoneInfo

import yaml

from app.core.config import settings
from app.services.price_service import normalize_symbol

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS migration_state (
    source TEXT PRIMARY KEY,
    imported_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rules (
    id TEXT PRIMARY KEY,
    symbol TEXT NOT NULL,
    condition TEXT NOT NULL CHECK (condition IN ('above', 'below')),
    target_price REAL NOT NULL CHECK (target_price > 0),
    enabled INTEGER NOT NULL DEFAULT 1,
    cooldown_seconds INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_rules_enabled ON rules(enabled);
CREATE INDEX IF NOT EXISTS idx_rules_symbol ON rules(symbol);

CREATE TABLE IF NOT EXISTS alert_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    normalized_symbol TEXT NOT NULL,
    condition TEXT NOT NULL,
    target_price REAL NOT NULL,
    current_price REAL NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_alert_logs_rule_id ON alert_logs(rule_id);
CREATE INDEX IF NOT EXISTS idx_alert_logs_created_at ON alert_logs(created_at);

CREATE TABLE IF NOT EXISTS watched_coins (
    symbol TEXT NOT NULL,
    normalized_symbol TEXT PRIMARY KEY,
    enabled INTEGER NOT NULL DEFAULT 1,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_watched_coins_enabled ON watched_coins(enabled);
"""


@contextmanager
def get_connection():
    conn = sqlite3.connect(settings.database_file, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_database() -> None:
    settings.database_file.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(SCHEMA_SQL)
        _migrate_legacy_rules(conn)
        _migrate_legacy_alert_logs(conn)


def now_iso() -> str:
    return datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")


def _is_migration_done(conn: sqlite3.Connection, source: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM migration_state WHERE source = ?",
        (source,),
    ).fetchone()
    return row is not None


def _mark_migration_done(conn: sqlite3.Connection, source: str) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO migration_state (source, imported_at) VALUES (?, ?)",
        (source, now_iso()),
    )


def _coerce_bool(value: object, default: bool = True) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "on"}
    return bool(value)


def _load_legacy_rules() -> list[dict]:
    if not settings.rules_file.exists():
        return []

    with settings.rules_file.open("r", encoding="utf-8") as file:
        payload = yaml.safe_load(file) or {}

    rules = payload.get("rules", [])
    if not isinstance(rules, list):
        raise ValueError("rules.yaml 格式错误: rules 必须是列表")
    return [dict(rule) for rule in rules if isinstance(rule, dict)]


def _prepare_rule(raw_rule: dict) -> dict:
    rule_id = str(raw_rule["id"]).strip()
    symbol = str(raw_rule["symbol"]).strip()
    condition = str(raw_rule["condition"]).strip()
    target_price = float(raw_rule["target_price"])
    cooldown_value = raw_rule.get("cooldown_seconds")
    cooldown_seconds = (
        settings.default_cooldown_seconds if cooldown_value is None else int(cooldown_value)
    )

    if not rule_id:
        raise ValueError("id 不能为空")
    if not symbol:
        raise ValueError("symbol 不能为空")
    if condition not in {"above", "below"}:
        raise ValueError("condition 必须是 above 或 below")
    if target_price <= 0:
        raise ValueError("target_price 必须大于 0")
    if cooldown_seconds < 0:
        raise ValueError("cooldown_seconds 不能小于 0")

    return {
        "id": rule_id,
        "symbol": symbol,
        "condition": condition,
        "target_price": target_price,
        "enabled": _coerce_bool(raw_rule.get("enabled"), default=True),
        "cooldown_seconds": cooldown_seconds,
    }


def _insert_watched_coin_from_symbol(conn: sqlite3.Connection, symbol: str) -> None:
    normalized_symbol = normalize_symbol(symbol)
    timestamp = now_iso()
    conn.execute(
        """
        INSERT OR IGNORE INTO watched_coins
            (symbol, normalized_symbol, enabled, note, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (symbol, normalized_symbol, 1, "", timestamp, timestamp),
    )


def _migrate_legacy_rules(conn: sqlite3.Connection) -> None:
    source = "legacy_rules_yaml"
    if _is_migration_done(conn, source):
        return

    imported_count = 0
    for raw_rule in _load_legacy_rules():
        try:
            rule = _prepare_rule(raw_rule)
        except Exception:
            logger.warning("跳过无法迁移的旧规则: %s", raw_rule, exc_info=True)
            continue

        timestamp = now_iso()
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO rules
                (id, symbol, condition, target_price, enabled, cooldown_seconds, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rule["id"],
                rule["symbol"],
                rule["condition"],
                rule["target_price"],
                1 if rule["enabled"] else 0,
                rule["cooldown_seconds"],
                timestamp,
                timestamp,
            ),
        )
        imported_count += cursor.rowcount
        _insert_watched_coin_from_symbol(conn, rule["symbol"])

    _mark_migration_done(conn, source)
    logger.info("旧规则迁移完成: imported=%s", imported_count)


def _load_legacy_alert_logs() -> list[dict]:
    if not settings.alert_log_file.exists():
        return []

    logs: list[dict] = []
    with settings.alert_log_file.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                logger.warning("跳过损坏的旧告警日志行: line=%s", line_number)
                continue
            if isinstance(payload, dict):
                logs.append(payload)
    return logs


def _migrate_legacy_alert_logs(conn: sqlite3.Connection) -> None:
    source = "legacy_alert_logs_jsonl"
    if _is_migration_done(conn, source):
        return

    imported_count = 0
    for log in _load_legacy_alert_logs():
        try:
            cursor = conn.execute(
                """
                INSERT INTO alert_logs
                    (rule_id, symbol, normalized_symbol, condition, target_price, current_price, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(log["rule_id"]),
                    str(log["symbol"]),
                    str(log["normalized_symbol"]),
                    str(log["condition"]),
                    float(log["target_price"]),
                    float(log["current_price"]),
                    str(log["message"]),
                    str(log["created_at"]),
                ),
            )
        except Exception:
            logger.warning("跳过无法迁移的旧告警日志: %s", log, exc_info=True)
            continue
        imported_count += cursor.rowcount

    _mark_migration_done(conn, source)
    logger.info("旧告警日志迁移完成: imported=%s", imported_count)
