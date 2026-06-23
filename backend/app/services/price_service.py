import logging

import requests

from app.core.config import settings

logger = logging.getLogger(__name__)


class PriceServiceError(Exception):
    """行情服务异常，供路由和后台任务统一处理。"""


def normalize_symbol(symbol: str) -> str:
    """把 BTC-USDT、BTC/USDT、btcusdt 统一转换为 BTCUSDT。"""
    normalized = symbol.strip().upper().replace("-", "").replace("/", "")
    if not normalized:
        raise PriceServiceError("symbol 不能为空")
    return normalized


def get_current_price(symbol: str) -> float:
    """请求 Binance Vision 当前价格接口，返回 float 价格。"""
    normalized_symbol = normalize_symbol(symbol)
    url = f"{settings.binance_base_url.rstrip('/')}/api/v3/ticker/price"

    try:
        response = requests.get(
            url,
            params={"symbol": normalized_symbol},
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        logger.exception("请求行情失败: symbol=%s", normalized_symbol)
        raise PriceServiceError(f"请求行情失败: {exc}") from exc

    try:
        payload = response.json()
        price = float(payload["price"])
    except (ValueError, KeyError, TypeError) as exc:
        logger.exception("行情返回数据格式异常: symbol=%s, payload=%s", normalized_symbol, response.text)
        raise PriceServiceError("行情返回数据格式异常") from exc

    logger.info("获取 %s 当前价格成功: %s", normalized_symbol, price)
    return price
