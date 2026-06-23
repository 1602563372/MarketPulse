import asyncio
import logging
from datetime import datetime, timezone

from fastapi import FastAPI

from app.core.config import settings
from app.services.log_service import append_alert_log
from app.services.monitor_service import check_rule
from app.services.notification_service import NotificationError, send_feishu_alert
from app.services.price_service import get_current_price, normalize_symbol
from app.services.rule_service import load_rules

logger = logging.getLogger(__name__)

last_triggered_at: dict[str, datetime] = {}


def _is_in_cooldown(rule: dict, now: datetime) -> bool:
    """判断某条规则是否仍在冷却期。"""
    rule_id = rule["id"]
    last_time = last_triggered_at.get(rule_id)
    if last_time is None:
        return False

    cooldown_seconds = int(rule.get("cooldown_seconds") or settings.default_cooldown_seconds)
    return (now - last_time).total_seconds() < cooldown_seconds


def _group_active_rules_by_symbol(rules: list[dict], now: datetime) -> dict[str, list[dict]]:
    """按标准交易对分组，同一交易对一轮只请求一次行情。"""
    rules_by_symbol: dict[str, list[dict]] = {}

    for rule in rules:
        rule_id = rule.get("id", "")
        if not rule_id:
            logger.warning("跳过缺少 id 的规则: %s", rule)
            continue

        if _is_in_cooldown(rule, now):
            continue

        try:
            normalized_symbol = normalize_symbol(rule["symbol"])
        except Exception:
            logger.exception("规则交易对格式异常，已跳过: rule_id=%s", rule_id)
            continue

        rules_by_symbol.setdefault(normalized_symbol, []).append(rule)

    return rules_by_symbol


async def monitor_loop() -> None:
    """后台监控循环：读规则、查价格、判断触发、写告警日志。"""
    logger.info("后台监控任务启动")

    try:
        while True:
            now = datetime.now(timezone.utc)
            logger.info("监控循环开始: %s", now.isoformat())

            try:
                rules = [rule for rule in load_rules() if rule.get("enabled") is True]
            except Exception:
                logger.exception("加载监控规则失败，本轮跳过")
                rules = []

            rules_by_symbol = _group_active_rules_by_symbol(rules, now)

            for normalized_symbol, symbol_rules in rules_by_symbol.items():
                try:
                    current_price = await asyncio.to_thread(get_current_price, normalized_symbol)
                except Exception:
                    logger.exception("请求交易对行情失败，跳过该交易对规则: symbol=%s", normalized_symbol)
                    continue

                for rule in symbol_rules:
                    rule_id = rule["id"]

                    try:
                        alert_log = check_rule(rule, current_price)
                        if alert_log is None:
                            continue

                        await asyncio.to_thread(append_alert_log, alert_log)
                        last_triggered_at[rule_id] = now
                        logger.info("规则触发: rule_id=%s, message=%s", rule_id, alert_log["message"])

                        try:
                            await asyncio.to_thread(send_feishu_alert, alert_log)
                        except NotificationError:
                            logger.exception("规则已触发，但飞书通知发送失败: rule_id=%s", rule_id)
                    except Exception:
                        logger.exception("检查规则失败，继续处理下一条: rule_id=%s", rule_id)

            await asyncio.sleep(settings.monitor_interval_seconds)
    except asyncio.CancelledError:
        logger.info("后台监控任务已取消，准备退出")
        raise


def start_monitor_task(app: FastAPI) -> asyncio.Task:
    """在 FastAPI lifespan 中创建后台任务，并保存到 app.state。"""
    task = asyncio.create_task(monitor_loop())
    app.state.monitor_task = task
    return task
