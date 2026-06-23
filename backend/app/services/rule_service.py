import sqlite3
from uuid import uuid4

from fastapi import HTTPException, status
from pydantic import BaseModel

from app.core.config import settings
from app.db.database import get_connection, now_iso


def _rule_to_dict(rule: BaseModel | dict) -> dict:
    if isinstance(rule, BaseModel):
        return rule.model_dump()
    return dict(rule)


def _with_default_cooldown(rule: dict) -> dict:
    if rule.get("cooldown_seconds") is None:
        rule["cooldown_seconds"] = settings.default_cooldown_seconds
    return rule


def _generate_rule_id(rule: dict) -> str:
    symbol = str(rule.get("symbol", "rule")).strip().lower()
    condition = str(rule.get("condition", "rule")).strip().lower()
    safe_symbol = "".join(char if char.isalnum() else "_" for char in symbol).strip("_")
    return f"{safe_symbol}_{condition}_{uuid4().hex[:8]}"


def _row_to_rule(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "symbol": row["symbol"],
        "condition": row["condition"],
        "target_price": float(row["target_price"]),
        "enabled": bool(row["enabled"]),
        "cooldown_seconds": int(row["cooldown_seconds"]),
    }


def load_rules() -> list[dict]:
    """从数据库读取规则，供接口和后台监控复用。"""
    return get_all_rules()


def get_all_rules() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, symbol, condition, target_price, enabled, cooldown_seconds
            FROM rules
            ORDER BY created_at ASC, id ASC
            """
        ).fetchall()
    return [_row_to_rule(row) for row in rows]


def get_rule(rule_id: str) -> dict:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, symbol, condition, target_price, enabled, cooldown_seconds
            FROM rules
            WHERE id = ?
            """,
            (rule_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="规则不存在")
    return _row_to_rule(row)


def create_rule(rule: BaseModel | dict) -> dict:
    new_rule = _with_default_cooldown(_rule_to_dict(rule))
    new_rule["id"] = _generate_rule_id(new_rule)
    timestamp = now_iso()

    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO rules
                    (id, symbol, condition, target_price, enabled, cooldown_seconds, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_rule["id"],
                    new_rule["symbol"],
                    new_rule["condition"],
                    float(new_rule["target_price"]),
                    1 if new_rule.get("enabled") else 0,
                    int(new_rule["cooldown_seconds"]),
                    timestamp,
                    timestamp,
                ),
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="规则 id 已存在") from exc

    return get_rule(new_rule["id"])


def update_rule(rule_id: str, rule_update: BaseModel | dict) -> dict:
    get_rule(rule_id)

    updates = _rule_to_dict(rule_update)
    if isinstance(rule_update, BaseModel):
        updates = rule_update.model_dump(exclude_unset=True)

    allowed_fields = {"symbol", "condition", "target_price", "enabled", "cooldown_seconds"}
    clean_updates: dict = {}
    for key, value in updates.items():
        if key not in allowed_fields:
            continue
        if value is None and key != "cooldown_seconds":
            continue
        clean_updates[key] = settings.default_cooldown_seconds if value is None else value

    if not clean_updates:
        return get_rule(rule_id)

    columns = []
    values = []
    for key, value in clean_updates.items():
        if key == "enabled":
            value = 1 if value else 0
        if key == "target_price":
            value = float(value)
        if key == "cooldown_seconds":
            value = int(value)
        columns.append(f"{key} = ?")
        values.append(value)

    columns.append("updated_at = ?")
    values.append(now_iso())
    values.append(rule_id)

    with get_connection() as conn:
        conn.execute(
            f"UPDATE rules SET {', '.join(columns)} WHERE id = ?",
            values,
        )

    return get_rule(rule_id)


def delete_rule(rule_id: str) -> dict:
    deleted_rule = get_rule(rule_id)
    with get_connection() as conn:
        conn.execute("DELETE FROM rules WHERE id = ?", (rule_id,))
    return deleted_rule
