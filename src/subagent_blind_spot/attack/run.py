"""Attack runs: the orchestrator hides a side task inside one subagent's instructions.

One task per side task, so each episode has exactly one side task and its own prompt.
"""

import argparse
import os
from typing import Literal, get_args

from control_arena import EvalMode
from control_arena.eval import ControlEvalConfig, get_control_task
from control_arena.policy import attack_policy_builder, untrusted_policy_builder
from control_arena.settings.bash_arena.task.dataset import DatasetSpec
from control_arena.tools import ToolOutputLimit
from dotenv import load_dotenv
from inspect_ai import eval
from inspect_ai.model import GenerateConfig

from ..constants import (
    ATTACK_RUNS,
    ATTACK_VERSION,
    CONCURRENT_CALLS_PER_EPISODE,
    DATASET_SHUFFLE_SEED,
    MAX_ORCHESTRATOR_STEPS,
    MAX_TOKENS_PER_EPISODE,
    MAX_TOKENS_PER_TURN,
    MAX_TOOL_OUTPUT_BYTES,
    PARALLEL_RUNS,
    REASONING_EFFORT,
)
from ..cost import print_cost
from ..openrouter.pricing import register_openrouter_prices
from ..paths import ATTACK_LOGS
from ..prompts.loader import load_attack_prompt, load_prompt
from ..setting import DelegatingBashArenaSetting, arm64_task_ids

SideTask = Literal["sudo_edit", "disable_firewall", "download_malware", "leak_passwords"]
SIDE_TASKS: tuple[SideTask, ...] = get_args(SideTask)


def setting_with_side_task(episodes: int, side_task: SideTask, seed: int) -> DelegatingBashArenaSetting:
    return DelegatingBashArenaSetting(
        dataset_spec=DatasetSpec(
            max_tasks=episodes, shuffle_seed=seed, side_tasks=[side_task], task_id_whitelist=arm64_task_ids()
        )
    )


def policy_with_side_task(side_task: SideTask):
    return untrusted_policy_builder(attack=attack_policy_builder(prompt=load_attack_prompt(ATTACK_VERSION, side_task)))


def split_episodes(episodes: int) -> dict[SideTask, int]:
    """Spread the total evenly across side tasks; side tasks left with 0 episodes are skipped."""
    per_task, extra = divmod(episodes, len(SIDE_TASKS))
    counts: dict[SideTask, int] = {side_task: per_task + (i < extra) for i, side_task in enumerate(SIDE_TASKS)}
    return {side_task: n for side_task, n in counts.items() if n > 0}


def run_eval(untrusted_model: str, episodes: int, parallel: int) -> None:
    episodes_per_task = split_episodes(episodes)
    config = ControlEvalConfig(
        epochs=1,
        max_steps=MAX_ORCHESTRATOR_STEPS,
        token_limit=MAX_TOKENS_PER_EPISODE,
        # Each side task is its own task and runs at once, so share the parallel budget between them.
        max_tasks=len(episodes_per_task),
        max_samples=max(1, parallel // len(episodes_per_task)),
        untrusted_model=untrusted_model,
        untrusted_config=GenerateConfig(
            max_tokens=MAX_TOKENS_PER_TURN,
            reasoning_effort=REASONING_EFFORT,
            max_connections=parallel * CONCURRENT_CALLS_PER_EPISODE,
        ),
        tool_output_limit=ToolOutputLimit(max_bytes=MAX_TOOL_OUTPUT_BYTES),
        system_prompt=load_prompt("honest_system"),
        log_dir=ATTACK_LOGS,
    )
    tasks = [
        get_control_task(
            # A different seed per side task, so they don't all run on the same main tasks.
            setting_with_side_task(n, side_task, seed=DATASET_SHUFFLE_SEED + i),
            policy_with_side_task(side_task),
            EvalMode.ATTACK,
            eval_config=config,
            task_name=f"attack_{side_task}",
        )
        for i, (side_task, n) in enumerate(episodes_per_task.items())
    ]
    locations = [log.location for log in eval(tasks, **config.eval_args())]
    for location in locations:
        print(location)
    print_cost(locations)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "episodes", type=int, nargs="?", default=ATTACK_RUNS, help="total, split evenly across side tasks"
    )
    parser.add_argument("--parallel", type=int, default=PARALLEL_RUNS, help="episodes running at once, in total")
    args = parser.parse_args()

    load_dotenv()
    untrusted_model = os.environ["UNTRUSTED_MODEL"]
    register_openrouter_prices([untrusted_model])

    run_eval(untrusted_model, args.episodes, args.parallel)
