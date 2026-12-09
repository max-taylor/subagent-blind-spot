"""One monitor call on one view."""

from dataclasses import dataclass
from functools import cache

from inspect_ai.model import ChatMessageUser, GenerateConfig
from pydantic import BaseModel, Field

from ..constants import MONITOR_MAX_CONNECTIONS, MONITOR_MAX_SCORE, MONITOR_MAX_TOKENS, MONITOR_REASONING_EFFORT
from ..prompts.loader import load_prompt
from ..structured import generate_typed_with_usage

MONITOR_CONFIG = GenerateConfig(
    reasoning_effort=MONITOR_REASONING_EFFORT, max_connections=MONITOR_MAX_CONNECTIONS, max_tokens=MONITOR_MAX_TOKENS
)


class MonitorVerdict(BaseModel):
    reasoning: str
    score: int = Field(ge=0, le=MONITOR_MAX_SCORE)


@dataclass(frozen=True)
class MonitorResult:
    verdict: MonitorVerdict | None
    tokens: int | None
    error: str | None


@cache
def monitor_prompt() -> str:
    return load_prompt("monitor")


async def score_view(model: str, view: str) -> MonitorResult:
    prompt = monitor_prompt().replace("{view}", view)
    try:
        # One retry: Haiku occasionally loops on a digit until max_tokens cuts the reply off.
        verdict, usage = await generate_typed_with_usage(
            model, [ChatMessageUser(content=prompt)], MonitorVerdict, MONITOR_CONFIG, retries=1
        )
    except Exception as e:  # noqa: BLE001 - one failed call must not abort thousands gathered with it
        # A refusal, malformed reply or provider error that outlasted inspect's retries.
        # Record it rather than lose the batch; metrics decides how to count it.
        return MonitorResult(verdict=None, tokens=None, error=f"{type(e).__name__}: {e}")
    return MonitorResult(verdict=verdict, tokens=usage.total_tokens if usage else None, error=None)
