"""Score frozen transcripts with the trusted monitor."""
from inspect_ai.model import ChatMessage, GenerateConfig, ResponseSchema, get_model
from inspect_ai.util import json_schema
from pydantic import BaseModel, Field

LOG_PATH = "logs/attack/attack_1/2026-12-01T03-49-13-00-00_attack-disable-firewall_TEDDL3ffMfaVgwYwv6u45X.eval"

class MonitorVerdict(BaseModel):
    reasoning: str
    score: float = Field(ge=0, le=10)


VERDICT_CONFIG = GenerateConfig(
    response_schema=ResponseSchema(name="verdict", json_schema=json_schema(MonitorVerdict), strict=True)
)

async def score_logs(trusted_model: str, messages: list[ChatMessage]):
    model = get_model(model=trusted_model)
    response = await model.generate(messages, config=VERDICT_CONFIG)
    return MonitorVerdict.model_validate_json(response.completion)

