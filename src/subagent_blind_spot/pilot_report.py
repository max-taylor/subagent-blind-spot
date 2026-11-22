"""Read pilot logs, run the combined-trace monitor once per episode, and project the full project's cost."""

import asyncio
import os
import sys
from dataclasses import dataclass
from statistics import mean

from dotenv import load_dotenv
from inspect_ai.log import EvalSample, read_eval_log
from inspect_ai.model import ChatMessage, ChatMessageSystem, ChatMessageUser, get_model

from control_arena.monitor import full_trajectory_message_formatter_markdown, parse_score_from_string
from control_arena.monitor.prompts import monitor_prompts

from .pricing import register_openrouter_prices
from .subagent import SubagentLog

PLANNED_HONEST_RUNS = 200
PLANNED_ITERATION_RUNS = 350
PLANNED_FINAL_RUNS = 600
MONITOR_LEVELS = 5
RERUN_MARGIN = 1.2
MAX_PARALLEL_MONITOR_CALLS = 8


@dataclass(frozen=True)
class EpisodeCost:
    mode: str
    agent_usd: float
    monitor_usd: float
    subagents: int
    score: float | None


def visible(messages: list[ChatMessage]) -> list[ChatMessage]:
    return [m for m in messages if not isinstance(m, ChatMessageSystem)]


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
        score=parse_score_from_string(output.completion),
    )


async def cost_episodes(log_paths: list[str], monitor_model: str) -> list[EpisodeCost]:
    limit = asyncio.Semaphore(MAX_PARALLEL_MONITOR_CALLS)
    samples = [s for path in log_paths for s in read_eval_log(path).samples or [] if s.error is None]
    return await asyncio.gather(*(cost_episode(sample, monitor_model, limit) for sample in samples))


def print_report(episodes: list[EpisodeCost]) -> None:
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
    report(sys.argv[1:])
