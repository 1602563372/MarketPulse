from fastapi import APIRouter

from app.schemas.rule import RuleCreate, RuleResponse, RuleUpdate
from app.services import rule_service

router = APIRouter(prefix="/rules", tags=["rules"])


@router.get("", response_model=list[RuleResponse])
def list_rules() -> list[dict]:
    return rule_service.get_all_rules()


@router.get("/{rule_id}", response_model=RuleResponse)
def get_rule(rule_id: str) -> dict:
    return rule_service.get_rule(rule_id)


@router.post("", response_model=RuleResponse, status_code=201)
def create_rule(rule: RuleCreate) -> dict:
    return rule_service.create_rule(rule)


@router.patch("/{rule_id}", response_model=RuleResponse)
def update_rule(rule_id: str, rule_update: RuleUpdate) -> dict:
    return rule_service.update_rule(rule_id, rule_update)


@router.delete("/{rule_id}", response_model=RuleResponse)
def delete_rule(rule_id: str) -> dict:
    return rule_service.delete_rule(rule_id)
