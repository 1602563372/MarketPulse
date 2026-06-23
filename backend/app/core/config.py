from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置，优先读取 .env，未配置时使用默认值。"""

    project_name: str = "MarketPulse"
    binance_base_url: str = "https://data-api.binance.vision"
    database_file: Path = Path("data/market_pulse.db")
    rules_file: Path = Path("config/rules.yaml")
    alert_log_file: Path = Path("data/alert_logs.jsonl")
    app_log_file: Path = Path("logs/app.log")
    monitor_interval_seconds: int = Field(default=6, gt=0)
    default_cooldown_seconds: int = Field(default=6, ge=0)
    feishu_webhook_url: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
