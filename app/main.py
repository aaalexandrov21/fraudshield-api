import time
from collections import defaultdict
from typing import Literal

import redis
from fastapi import FastAPI
from prometheus_client import Counter
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, Field

from app.config import settings

app = FastAPI(
    title="FraudShield API",
    description="Real-time payment anti-fraud scoring service",
    version=settings.app_version,
)

Instrumentator(should_group_status_codes=False).instrument(app).expose(app)

VERDICTS_TOTAL = Counter(
    "fraudshield_verdicts_total",
    "Total number of anti-fraud verdicts issued",
    ["verdict"],
)

_memory_velocity: dict[str, list[float]] = defaultdict(list)
_redis_client: redis.Redis | None = (
    redis.Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=1,
    )
    if settings.redis_url
    else None
)


class TransactionRequest(BaseModel):
    user_id: str = Field(..., min_length=1, examples=["user_42"])
    amount: float = Field(..., gt=0, examples=[1500.0])
    currency: str = Field(default="USD", min_length=3, max_length=3, examples=["USD"])
    country: str = Field(..., min_length=2, max_length=2, examples=["US"])


class FraudCheckResponse(BaseModel):
    user_id: str
    risk_score: int
    verdict: Literal["APPROVE", "REVIEW", "BLOCK"]
    triggered_rules: list[str]
    tx_count_last_minute: int


def _record_and_count_velocity(user_id: str) -> int:
    if _redis_client is not None:
        try:
            key = f"velocity:{user_id}"
            count = int(_redis_client.incr(key))
            if count == 1:
                _redis_client.expire(key, 60)
            return count
        except redis.RedisError:
            pass

    now = time.time()
    recent = [ts for ts in _memory_velocity[user_id] if now - ts < 60]
    recent.append(now)
    _memory_velocity[user_id] = recent
    return len(recent)


@app.get("/health")
def health_check() -> dict[str, str]:
    storage_status = "memory"
    service_status = "ok"

    if _redis_client is not None:
        try:
            _redis_client.ping()
            storage_status = "redis_connected"
        except redis.RedisError:
            storage_status = "redis_disconnected"
            service_status = "degraded"

    return {
        "status": service_status,
        "version": settings.app_version,
        "storage": storage_status,
    }


@app.get("/api/v1/rules")
def get_rules() -> dict[str, object]:
    return {
        "high_amount_threshold": settings.high_amount_threshold,
        "max_tx_per_minute": settings.max_tx_per_minute,
        "risky_countries": list(settings.risky_countries),
    }


@app.post("/api/v1/check", response_model=FraudCheckResponse)
def check_transaction(tx: TransactionRequest) -> FraudCheckResponse:
    score = 0
    triggered_rules: list[str] = []

    if tx.amount > settings.high_amount_threshold:
        score += 40
        triggered_rules.append("HIGH_AMOUNT")

    if tx.country.upper() in settings.risky_countries:
        score += 35
        triggered_rules.append("RISKY_COUNTRY")

    tx_count = _record_and_count_velocity(tx.user_id)
    if tx_count > settings.max_tx_per_minute:
        score += 50
        triggered_rules.append("HIGH_VELOCITY")

    score = min(score, 100)

    if score >= 75:
        verdict: Literal["APPROVE", "REVIEW", "BLOCK"] = "BLOCK"
    elif score >= 40:
        verdict = "REVIEW"
    else:
        verdict = "APPROVE"

    VERDICTS_TOTAL.labels(verdict=verdict).inc()

    return FraudCheckResponse(
        user_id=tx.user_id,
        risk_score=score,
        verdict=verdict,
        triggered_rules=triggered_rules,
        tx_count_last_minute=tx_count,
    )
