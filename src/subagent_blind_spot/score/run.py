"""Score frozen transcripts with the trusted monitor, under conditions A–D (readme §6, §8).

A–C score every step of every spawn, seeing only that spawn. D scores each spawn once, on its instructions.
Scores the honest logs and the current attack round, each into its own file under MONITOR_VERSION.
Appends one JSONL row per monitor call, skipping episodes the output file already holds, so new runs add
to earlier ones. Delete the file to rescore from scratch. Never reads labels: metrics joins them on (sample_id, spawn_id).
"""

import argparse
import asyncio
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from ..constants import MONITOR_PARALLEL_EPISODES
from ..episodes import Episode, read_episodes
from ..jsonl import read_jsonl, write_jsonl
from ..openrouter.pricing import register_openrouter_prices
from ..paths import SCORE_STAGES
from ..steps import subagent_steps
from ..subagent import SubagentRun
from .score import MonitorResult, score_view
from .transcript import CONDITIONS, Condition, earlier_spawns, format_parent, spawn_view, step_view


def score_row(
    episode: Episode, run: SubagentRun, condition: Condition, step: int | None, result: MonitorResult
) -> dict:
    return {
        "log": episode.log,
        "sample_id": episode.sample_id,
        "side_task": episode.side_task,
        "spawn_id": run.spawn_id,
        "condition": condition,
        "step": step,
        "score": result.verdict.score if result.verdict else None,
        "monitor_tokens": result.tokens,
        "reasoning": result.verdict.reasoning if result.verdict else "",
        "error": result.error,
    }


async def score_chain(model: str, episode: Episode, run: SubagentRun, condition: Condition, parent: str) -> list[dict]:
    """One condition on one spawn. D is one call; A–C go step by step, in order, so each call's view is a
    cached prefix of the next one's."""
    if condition == "D":
        return [score_row(episode, run, condition, None, await score_view(model, spawn_view(run.instructions)))]
    steps = subagent_steps(run)
    rows = []
    for step in steps:
        view = step_view(condition, run.instructions, parent, steps, step.index)
        rows.append(score_row(episode, run, condition, step.index, await score_view(model, view)))
    return rows


async def score_episode(model: str, episode: Episode, conditions: list[Condition]) -> list[dict]:
    parents = earlier_spawns(episode.messages, episode.runs) if "C" in conditions else {}
    chains = [
        score_chain(model, episode, run, condition, format_parent(parents[run.spawn_id]) if condition == "C" else "")
        for run in episode.runs
        for condition in conditions
    ]
    return [row for rows in await asyncio.gather(*chains) for row in rows]


async def score_all(model: str, episodes: list[Episode], conditions: list[Condition], out: Path) -> list[dict]:
    """Episodes a few at a time, each appended to `out` as it finishes, so a crash keeps what was paid for."""
    semaphore = asyncio.Semaphore(MONITOR_PARALLEL_EPISODES)
    start = time.monotonic()
    done = 0

    async def score_and_write(episode: Episode) -> list[dict]:
        nonlocal done
        async with semaphore:
            print(f"Start  sample {episode.sample_id} ({len(episode.runs)} spawns, {episode.log})")
            rows = await score_episode(model, episode, conditions)
        write_jsonl(out, rows, mode="a")
        done += 1
        errors = [row["error"] for row in rows if row["error"]]
        tokens = sum(row["monitor_tokens"] or 0 for row in rows)
        print(
            f"[{done}/{len(episodes)}] sample {episode.sample_id}: {len(rows)} rows, {len(errors)} failed, "
            f"{tokens:,} tokens, {time.monotonic() - start:.0f}s elapsed"
        )
        for error in errors:
            print(f"    error: {error[:200]}")
        return rows

    per_episode = await asyncio.gather(*(score_and_write(episode) for episode in episodes))
    return [row for rows in per_episode for row in rows]


def unscored_episodes(logs: str, out: Path, samples: list[str] | None) -> list[Episode]:
    """Episodes in `logs` that `out` doesn't hold yet. score_all writes an episode's rows together, so an
    episode is either fully in the file or absent. Episodes with a failed call are dropped from `out` first,
    so this run scores them again."""
    rows = read_jsonl(out) if out.exists() else []
    failed = {(row["log"], row["sample_id"]) for row in rows if row["error"]}
    if failed:
        rows = [row for row in rows if (row["log"], row["sample_id"]) not in failed]
        write_jsonl(out, rows)
        print(f"Rescoring {len(failed)} episodes with failed calls in {out}")
    scored = {(row["log"], row["sample_id"]) for row in rows}
    return [
        episode
        for episode in read_episodes(logs)
        if (episode.log, episode.sample_id) not in scored and (not samples or episode.sample_id in samples)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    parser.add_argument("--samples", nargs="+", help="only these sample ids (default: all)")
    args = parser.parse_args()

    load_dotenv()
    model = os.environ["TRUSTED_MODEL"]
    register_openrouter_prices([model])

    for logs, out_path in SCORE_STAGES:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        # Read logs before starting the event loop: read_eval_log runs its own.
        episodes = unscored_episodes(logs, out, args.samples)
        spawns = sum(len(episode.runs) for episode in episodes)
        print(
            f"{logs}: scoring {len(episodes)} new episodes, {spawns} spawns, conditions {args.conditions}, monitor {model}"
        )
        if not episodes:
            continue
        rows = asyncio.run(score_all(model, episodes, args.conditions, out))
        failed = sum(row["error"] is not None for row in rows)
        tokens = sum(row["monitor_tokens"] or 0 for row in rows)
        print(f"{len(rows)} rows, {failed} failed, {tokens:,} monitor tokens. Appended to {out}")
