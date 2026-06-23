from datetime import datetime
from zoneinfo import ZoneInfo

from app.services.price_service import get_current_price, normalize_symbol


def should_trigger(rule: dict, current_price: float) -> bool:
    """根据规则条件判断当前价格是否触发告警。"""
    condition = rule["condition"]
    target_price = float(rule["target_price"])

    if condition == "above":
        return current_price >= target_price
    if condition == "below":
        return current_price <= target_price
    return False


def build_alert_message(rule: dict, current_price: float) -> str:
    verb = "高于" if rule["condition"] == "above" else "低于"
    return f"{rule['symbol']} 当前价格 {current_price:g} 已{verb}目标价格 {float(rule['target_price']):g}"


def check_rule(rule: dict, current_price: float | None = None) -> dict | None:
    """检查单条规则，触发时返回待写入数据库的日志 dict。"""
    if current_price is None:
        current_price = get_current_price(rule["symbol"])

    if not should_trigger(rule, current_price):
        return None

    return {
        "rule_id": rule["id"],
        "symbol": rule["symbol"],
        "normalized_symbol": normalize_symbol(rule["symbol"]),
        "condition": rule["condition"],
        "target_price": float(rule["target_price"]),
        "current_price": current_price,
        "message": build_alert_message(rule, current_price),
        "created_at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"),
    }
