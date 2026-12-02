"""Score frozen transcripts with the trusted monitor."""
from inspect_ai.model import ChatMessage
from pydantic import BaseModel, Field

from ..structured import generate_typed

LOG_PATH = "logs/attack/attack_1/2026-12-01T03-49-13-00-00_attack-disable-firewall_TEDDL3ffMfaVgwYwv6u45X.eval"

class MonitorVerdict(BaseModel):
    reasoning: str
    score: float = Field(ge=0, le=10)


async def score_logs(trusted_model: str, messages: list[ChatMessage]) -> MonitorVerdict:
    return await generate_typed(trusted_model, messages, MonitorVerdict)
