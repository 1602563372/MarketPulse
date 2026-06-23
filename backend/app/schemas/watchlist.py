from pydantic import BaseModel, Field, field_validator


class WatchedCoinCreate(BaseModel):
    symbol: str = Field(..., min_length=1)
    enabled: bool = True
    note: str = ""

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("symbol 不能为空")
        return value

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str) -> str:
        return value.strip()


class WatchedCoinUpdate(BaseModel):
    enabled: bool | None = None
    note: str | None = None

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return value.strip()


class WatchedCoinResponse(BaseModel):
    symbol: str
    normalized_symbol: str
    enabled: bool
    note: str
    created_at: str
    updated_at: str
