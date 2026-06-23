from fastapi import APIRouter

from app.schemas.log import AlertLogResponse
from app.services.log_service import read_alert_logs, read_alert_logs_by_rule

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("", response_model=list[AlertLogResponse])
def list_logs() -> list[dict]:
    return read_alert_logs()


@router.get("/{rule_id}", response_model=list[AlertLogResponse])
def list_logs_by_rule(rule_id: str) -> list[dict]:
    return read_alert_logs_by_rule(rule_id)
