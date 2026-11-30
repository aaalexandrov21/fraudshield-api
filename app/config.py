import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    high_amount_threshold: float = float(os.getenv("HIGH_AMOUNT_THRESHOLD", "10000"))
    max_tx_per_minute: int = int(os.getenv("MAX_TX_PER_MINUTE", "5"))
    risky_countries: tuple[str, ...] = tuple(
        c.strip().upper()
        for c in os.getenv("RISKY_COUNTRIES", "KP,IR,SY,CU").split(",")
        if c.strip()
    )
    redis_url: str = os.getenv("REDIS_URL", "")


settings = Settings()
