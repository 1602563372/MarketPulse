from fastapi import APIRouter, Query

from app.schemas.watchlist import WatchedCoinCreate, WatchedCoinResponse, WatchedCoinUpdate
from app.services import watchlist_service

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.get("", response_model=list[WatchedCoinResponse])
def list_watchlist(only_enabled: bool = Query(default=False)) -> list[dict]:
    return watchlist_service.list_watched_coins(only_enabled=only_enabled)


@router.get("/{symbol}", response_model=WatchedCoinResponse)
def get_watchlist_item(symbol: str) -> dict:
    return watchlist_service.get_watched_coin(symbol)


@router.post("", response_model=WatchedCoinResponse, status_code=201)
def add_watchlist_item(coin: WatchedCoinCreate) -> dict:
    return watchlist_service.add_watched_coin(coin)


@router.patch("/{symbol}", response_model=WatchedCoinResponse)
def update_watchlist_item(symbol: str, coin_update: WatchedCoinUpdate) -> dict:
    return watchlist_service.update_watched_coin(symbol, coin_update)


@router.delete("/{symbol}", response_model=WatchedCoinResponse)
def delete_watchlist_item(symbol: str) -> dict:
    return watchlist_service.delete_watched_coin(symbol)
