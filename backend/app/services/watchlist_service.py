import sqlite3

from fastapi import HTTPException, status
from pydantic import BaseModel

from app.db.database import get_connection, now_iso
from app.services.price_service import PriceServiceError, normalize_symbol


def _coin_to_dict(coin: BaseModel | dict) -> dict:
    if isinstance(coin, BaseModel):
        return coin.model_dump()
    return dict(coin)


def _normalize_or_400(symbol: str) -> str:
    try:
        return normalize_symbol(symbol)
    except PriceServiceError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def _row_to_watched_coin(row: sqlite3.Row) -> dict:
    return {
        "symbol": row["symbol"],
        "normalized_symbol": row["normalized_symbol"],
        "enabled": bool(row["enabled"]),
        "note": row["note"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_watched_coins(only_enabled: bool = False) -> list[dict]:
    sql = """
        SELECT symbol, normalized_symbol, enabled, note, created_at, updated_at
        FROM watched_coins
    """
    params: tuple = ()
    if only_enabled:
        sql += " WHERE enabled = ?"
        params = (1,)
    sql += " ORDER BY created_at ASC, normalized_symbol ASC"

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_watched_coin(row) for row in rows]


def get_watched_coin(symbol: str) -> dict:
    normalized_symbol = _normalize_or_400(symbol)
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT symbol, normalized_symbol, enabled, note, created_at, updated_at
            FROM watched_coins
            WHERE normalized_symbol = ?
            """,
            (normalized_symbol,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="关注币不存在")
    return _row_to_watched_coin(row)


def add_watched_coin(coin: BaseModel | dict) -> dict:
    new_coin = _coin_to_dict(coin)
    symbol = str(new_coin["symbol"]).strip()
    normalized_symbol = _normalize_or_400(symbol)
    timestamp = now_iso()

    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO watched_coins
                    (symbol, normalized_symbol, enabled, note, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    symbol,
                    normalized_symbol,
                    1 if new_coin.get("enabled", True) else 0,
                    str(new_coin.get("note") or ""),
                    timestamp,
                    timestamp,
                ),
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="币种已在关注列表") from exc

    return get_watched_coin(normalized_symbol)


def update_watched_coin(symbol: str, coin_update: BaseModel | dict) -> dict:
    current_coin = get_watched_coin(symbol)
    updates = _coin_to_dict(coin_update)
    if isinstance(coin_update, BaseModel):
        updates = coin_update.model_dump(exclude_unset=True)

    clean_updates = {
        key: value
        for key, value in updates.items()
        if key in {"enabled", "note"} and value is not None
    }

    if not clean_updates:
        return current_coin

    columns = []
    values = []
    for key, value in clean_updates.items():
        if key == "enabled":
            value = 1 if value else 0
        columns.append(f"{key} = ?")
        values.append(value)

    columns.append("updated_at = ?")
    values.append(now_iso())
    values.append(current_coin["normalized_symbol"])

    with get_connection() as conn:
        conn.execute(
            f"UPDATE watched_coins SET {', '.join(columns)} WHERE normalized_symbol = ?",
            values,
        )

    return get_watched_coin(current_coin["normalized_symbol"])


def delete_watched_coin(symbol: str) -> dict:
    deleted_coin = get_watched_coin(symbol)
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM watched_coins WHERE normalized_symbol = ?",
            (deleted_coin["normalized_symbol"],),
        )
    return deleted_coin
