from app.db.database import get_connection


def append_alert_log(log: dict) -> None:
    """把告警日志写入 SQLite。"""
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO alert_logs
                (rule_id, symbol, normalized_symbol, condition, target_price, current_price, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                log["rule_id"],
                log["symbol"],
                log["normalized_symbol"],
                log["condition"],
                float(log["target_price"]),
                float(log["current_price"]),
                log["message"],
                log["created_at"],
            ),
        )


def _row_to_log(row) -> dict:
    return {
        "rule_id": row["rule_id"],
        "symbol": row["symbol"],
        "normalized_symbol": row["normalized_symbol"],
        "condition": row["condition"],
        "target_price": float(row["target_price"]),
        "current_price": float(row["current_price"]),
        "message": row["message"],
        "created_at": row["created_at"],
    }


def read_alert_logs() -> list[dict]:
    """从 SQLite 读取告警日志，按 created_at 倒序返回。"""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT rule_id, symbol, normalized_symbol, condition, target_price, current_price, message, created_at
            FROM alert_logs
            ORDER BY created_at DESC, id DESC
            """
        ).fetchall()
    return [_row_to_log(row) for row in rows]


def read_alert_logs_by_rule(rule_id: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT rule_id, symbol, normalized_symbol, condition, target_price, current_price, message, created_at
            FROM alert_logs
            WHERE rule_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (rule_id,),
        ).fetchall()
    return [_row_to_log(row) for row in rows]
