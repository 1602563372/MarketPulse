from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RuleBase(BaseModel):
    symbol: str = Field(..., min_length=1)
    condition: Literal["above", "below"]
    target_price: float = Field(..., gt=0)
    enabled: bool = True
    cooldown_seconds: int | None = Field(default=None, ge=0)

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("symbol 不能为空")
        return value


class RuleCreate(RuleBase):
    pass


class RuleUpdate(BaseModel):
    symbol: str | None = Field(default=None, min_length=1)
    condition: Literal["above", "below"] | None = None
    target_price: float | None = Field(default=None, gt=0)
    enabled: bool | None = None
    cooldown_seconds: int | None = Field(default=None, ge=0)

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("symbol 不能为空")
        return value


class RuleResponse(RuleBase):
    id: str
    cooldown_seconds: int
