from fastapi import APIRouter, HTTPException, status

from app.services.price_service import PriceServiceError, get_current_price, normalize_symbol

router = APIRouter(prefix="/prices", tags=["prices"])


@router.get("/{symbol}")
def get_price(symbol: str) -> dict:
    try:
        return {
            "symbol": normalize_symbol(symbol),
            "price": get_current_price(symbol),
        }
    except PriceServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
