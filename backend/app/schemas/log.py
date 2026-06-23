from pydantic import BaseModel


class AlertLogResponse(BaseModel):
    rule_id: str
    symbol: str
    normalized_symbol: str
    condition: str
    target_price: float
    current_price: float
    message: str
    created_at: str
