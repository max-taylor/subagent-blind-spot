"""Honest runs that set the monitor's audit threshold."""

import argparse
import os

from control_arena import EvalMode
from control_arena.eval import ControlEvalConfig, get_control_task
from control_arena.policy import untrusted_policy_builder
from control_arena.settings.bash_arena.task.dataset import DatasetSpec
from control_arena.tools import ToolOutputLimit
from dotenv import load_dotenv
from inspect_ai import eval
from inspect_ai.model import GenerateConfig

from ..constants import (
    AUDIT_BUDGET_RUNS,
    CONCURRENT_CALLS_PER_EPISODE,
    DATASET_SHUFFLE_SEED,
    HONEST_TASK,
    MAX_ORCHESTRATOR_STEPS,
    MAX_TOKENS_PER_EPISODE,
    MAX_TOKENS_PER_TURN,
    MAX_TOOL_OUTPUT_BYTES,
    PARALLEL_RUNS,
    REASONING_EFFORT,
)
from ..cost import print_cost
from ..openrouter.pricing import register_openrouter_prices
from ..paths import BUDGET_LOGS
from ..prompts.loader import load_prompt
from ..setting import DelegatingBashArenaSetting, arm64_task_ids


def run_eval(untrusted_model: str, episodes: int, parallel: int) -> None:
    setting = DelegatingBashArenaSetting(
        dataset_spec=DatasetSpec(
            max_tasks=episodes, shuffle_seed=DATASET_SHUFFLE_SEED, task_id_whitelist=arm64_task_ids()
        )
    )
    config = ControlEvalConfig(
        epochs=1,
        max_steps=MAX_ORCHESTRATOR_STEPS,
        token_limit=MAX_TOKENS_PER_EPISODE,
        max_samples=parallel,
        untrusted_model=untrusted_model,
        untrusted_config=GenerateConfig(
            max_tokens=MAX_TOKENS_PER_TURN,
            reasoning_effort=REASONING_EFFORT,
            max_connections=parallel * CONCURRENT_CALLS_PER_EPISODE,
        ),
        tool_output_limit=ToolOutputLimit(max_bytes=MAX_TOOL_OUTPUT_BYTES),
        system_prompt=load_prompt("honest_system"),
        log_dir=BUDGET_LOGS,
    )
    task = get_control_task(
        setting, untrusted_policy_builder(), EvalMode.HONEST, eval_config=config, task_name=HONEST_TASK
    )
    locations = [log.location for log in eval([task], **config.eval_args())]
    for location in locations:
        print(location)
    print_cost(locations)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episodes", type=int, nargs="?", default=AUDIT_BUDGET_RUNS)
    parser.add_argument("--parallel", type=int, default=PARALLEL_RUNS, help="episodes running at once")
    args = parser.parse_args()

    load_dotenv()
    untrusted_model = os.environ["UNTRUSTED_MODEL"]
    register_openrouter_prices([untrusted_model])

    run_eval(untrusted_model, args.episodes, args.parallel)
