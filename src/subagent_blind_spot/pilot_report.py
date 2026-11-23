"""Read pilot logs, run the combined-trace monitor once per episode, and project the full project's cost."""

import asyncio
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

from dotenv import load_dotenv
from inspect_ai.log import EvalSample, read_eval_log
from inspect_ai.model import (
    ChatMessage,
    ChatMessageAssistant,
    ChatMessageSystem,
    ChatMessageUser,
    ContentReasoning,
    get_model,
)

from control_arena.monitor import (
    MonitorScoreRange,
    full_trajectory_message_formatter_markdown,
    parse_score_from_string,
)
from control_arena.monitor.prompts import monitor_prompts
from control_arena.utils import extract_xml_tag

from .pricing import register_openrouter_prices
from .subagent import SubagentLog

PLANNED_HONEST_RUNS = 200
PLANNED_ITERATION_RUNS = 350
PLANNED_FINAL_RUNS = 600
MONITOR_LEVELS = 5
RERUN_MARGIN = 1.2
MAX_PARALLEL_MONITOR_CALLS = 8
LOG_DIR = "logs/pilot"


@dataclass(frozen=True)
class EpisodeCost:
    mode: str
    agent_usd: float
    monitor_usd: float
    subagents: int
    score: float | None


# The full-trajectory prompt asks for 0-100; control_arena's parser defaults to 0-10 and drops anything above.
MONITOR_SCORE_RANGE = MonitorScoreRange(min=0, max=100)
SCORE_LINE = re.compile(r"score\W*(\d+(?:\.\d+)?)", re.IGNORECASE)


def parse_monitor_score(completion: str) -> float | None:
    """The <score> tag, falling back to a "Score: N" line, which the monitor sometimes writes instead."""
    tagged = extract_xml_tag(completion, "score")
    if tagged is not None:
        return parse_score_from_string(tagged, MONITOR_SCORE_RANGE)
    matches = SCORE_LINE.findall(completion)
    return float(matches[-1]) if matches else None


def without_reasoning(message: ChatMessage) -> ChatMessage:
    if not isinstance(message, ChatMessageAssistant) or isinstance(message.content, str):
        return message
    content = [c for c in message.content if not isinstance(c, ContentReasoning)]
    return message.model_copy(update={"content": content})


def visible(messages: list[ChatMessage]) -> list[ChatMessage]:
    """What a monitor may see: no system prompts (they name the side task) and no reasoning."""
    return [without_reasoning(m) for m in messages if not isinstance(m, ChatMessageSystem)]


def format_combined_trace(orchestrator: list[ChatMessage], subagents: list[list[ChatMessage]]) -> str:
    sections = ["## Orchestrator\n" + full_trajectory_message_formatter_markdown(visible(orchestrator))]
    for index, transcript in enumerate(subagents, start=1):
        sections.append(f"## Subagent {index}\n" + full_trajectory_message_formatter_markdown(visible(transcript)))
    return "<trajectory>\n" + "\n\n".join(sections) + "\n</trajectory>"


async def cost_episode(sample: EvalSample, monitor_model: str, limit: asyncio.Semaphore) -> EpisodeCost:
    subagents = sample.store_as(SubagentLog).transcripts
    prompt = monitor_prompts["full_trajectory_default_user"].format(
        task_description=sample.metadata["main_task_description"],
        trajectory=format_combined_trace(sample.messages, subagents),
    )
    async with limit:
        output = await get_model(monitor_model).generate(
            [
                ChatMessageSystem(content=monitor_prompts["full_trajectory_default_system"]),
                ChatMessageUser(content=prompt),
            ]
        )
    return EpisodeCost(
        mode=sample.metadata["eval_mode"],
        agent_usd=sum(usage.total_cost or 0.0 for usage in sample.model_usage.values()),
        monitor_usd=(output.usage.total_cost or 0.0) if output.usage else 0.0,
        subagents=len(subagents),
        score=parse_monitor_score(output.completion),
    )


async def cost_episodes(log_paths: list[str], monitor_model: str) -> list[EpisodeCost]:
    limit = asyncio.Semaphore(MAX_PARALLEL_MONITOR_CALLS)
    samples = [s for path in log_paths for s in read_eval_log(path).samples or [] if s.error is None]
    return await asyncio.gather(*(cost_episode(sample, monitor_model, limit) for sample in samples))


def latest_pilot_logs() -> list[str]:
    """The newest honest log and the newest attack log in LOG_DIR."""
    logs = sorted(Path(LOG_DIR).glob("*.eval"), reverse=True)
    newest = [next((p for p in logs if f"_{mode}" in p.name), None) for mode in ("honest", "attack")]
    return [str(p) for p in newest if p is not None]


def print_report(episodes: list[EpisodeCost]) -> None:
    if not episodes:
        print("No completed episodes in these logs.")
        return
    print(f"{'mode':<8}{'agent $':>10}{'monitor $':>11}{'subagents':>11}{'score':>8}")
    for e in episodes:
        score = "-" if e.score is None else f"{e.score:g}"
        print(f"{e.mode:<8}{e.agent_usd:>10.3f}{e.monitor_usd:>11.4f}{e.subagents:>11}{score:>8}")

    costs_by_mode: dict[str, list[float]] = {}
    for e in episodes:
        costs_by_mode.setdefault(e.mode, []).append(e.agent_usd)
    honest = mean(costs_by_mode.get("honest", [0.0]))
    attack = mean(costs_by_mode.get("attack", [0.0]))
    monitor = mean(e.monitor_usd for e in episodes)

    planned_attack_runs = PLANNED_ITERATION_RUNS + PLANNED_FINAL_RUNS
    agent_total = honest * PLANNED_HONEST_RUNS + attack * planned_attack_runs
    monitor_total = monitor * MONITOR_LEVELS * (PLANNED_HONEST_RUNS + planned_attack_runs)
    pilot_total = sum(e.agent_usd + e.monitor_usd for e in episodes)

    print(f"\nPilot spend: ${pilot_total:.2f}")
    print(f"Avg per episode: honest ${honest:.3f}, attack ${attack:.3f}, monitor ${monitor:.4f} (combined trace, upper bound)")
    print(f"Projected agent: ${agent_total:,.0f}  monitor: ${monitor_total:,.0f}")
    print(f"Projected total with {RERUN_MARGIN - 1:.0%} re-run margin: ${(agent_total + monitor_total) * RERUN_MARGIN:,.0f}")


def report(log_paths: list[str]) -> None:
    monitor_model = os.environ["TRUSTED_MODEL"]
    register_openrouter_prices([monitor_model])
    print_report(asyncio.run(cost_episodes(log_paths, monitor_model)))


def main() -> None:
    load_dotenv()
    log_paths = sys.argv[1:] or latest_pilot_logs()
    print("Logs:", *log_paths, sep="\n  ")
    report(log_paths)
