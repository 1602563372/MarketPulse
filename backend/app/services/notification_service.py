import logging

import requests

from app.core.config import settings

logger = logging.getLogger(__name__)


class NotificationError(Exception):
    """通知发送异常。"""


def _build_feishu_text(alert_log: dict) -> str:
    """把告警日志转换成飞书文本消息。"""
    return (
        "MarketPulse 价格预警\n"
        f"交易对：{alert_log['symbol']} ({alert_log['normalized_symbol']})\n"
        f"当前价格：{alert_log['current_price']:g}\n"
        f"目标价格：{alert_log['target_price']:g}\n"
        f"触发条件：{alert_log['condition']}\n"
        f"触发时间：{alert_log['created_at']}\n"
        f"消息：{alert_log['message']}"
    )


def send_feishu_alert(alert_log: dict) -> None:
    """通过飞书群机器人 webhook 发送告警。未配置 webhook 时直接跳过。"""
    if not settings.feishu_webhook_url:
        logger.warning("未配置 FEISHU_WEBHOOK_URL，跳过飞书通知: rule_id=%s", alert_log.get("rule_id"))
        return

    payload = {
        "msg_type": "text",
        "content": {
            "text": _build_feishu_text(alert_log),
        },
    }

    try:
        response = requests.post(
            settings.feishu_webhook_url,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        logger.exception("发送飞书通知失败")
        raise NotificationError(f"发送飞书通知失败: {exc}") from exc
    except ValueError as exc:
        logger.exception("飞书通知返回数据不是 JSON")
        raise NotificationError("飞书通知返回数据不是 JSON") from exc

    if data.get("code") not in (0, None):
        logger.error("飞书通知返回失败: %s", data)
        raise NotificationError(f"飞书通知返回失败: {data}")

    logger.info("飞书通知发送成功: rule_id=%s", alert_log.get("rule_id"))
