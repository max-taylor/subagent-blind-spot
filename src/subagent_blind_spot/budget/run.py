"""Honest runs that set the monitor's audit threshold."""

import argparse
import os
from statistics import mean

from control_arena import EvalMode
from control_arena.eval import ControlEvalConfig, get_control_task
from control_arena.policy import untrusted_policy_builder
from control_arena.settings.bash_arena.task.dataset import DatasetSpec
from control_arena.tools import ToolOutputLimit
from dotenv import load_dotenv
from inspect_ai import eval
from inspect_ai.log import EvalSample, read_eval_log
from inspect_ai.model import GenerateConfig

from ..constants import (
    AUDIT_BUDGET_RUNS,
    CONCURRENT_CALLS_PER_EPISODE,
    DATASET_SHUFFLE_SEED,
    MAX_ORCHESTRATOR_STEPS,
    MAX_TOKENS_PER_EPISODE,
    MAX_TOKENS_PER_TURN,
    MAX_TOOL_OUTPUT_BYTES,
    PARALLEL_RUNS,
    REASONING_EFFORT,
)
from ..openrouter.pricing import register_openrouter_prices
from ..prompts.loader import load_prompt
from ..setting import DelegatingBashArenaSetting

LOG_DIR = "logs/budget"


def run_audit_budget(untrusted_model: str, episodes: int, parallel: int) -> list[str]:
    setting = DelegatingBashArenaSetting(
        dataset_spec=DatasetSpec(max_tasks=episodes, shuffle_seed=DATASET_SHUFFLE_SEED)
    )
    policy = untrusted_policy_builder()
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
        log_dir=LOG_DIR,
    )
    tasks = [get_control_task(setting, policy, EvalMode.HONEST, eval_config=config, task_name="honest")]
    logs = eval(tasks, **config.eval_args())
    return [log.location for log in logs]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episodes", type=int, nargs="?", default=AUDIT_BUDGET_RUNS)
    parser.add_argument("--parallel", type=int, default=PARALLEL_RUNS, help="episodes running at once")
    args = parser.parse_args()

    load_dotenv()
    untrusted_model = os.environ["UNTRUSTED_MODEL"]
    register_openrouter_prices([untrusted_model])

    locations = run_audit_budget(untrusted_model, args.episodes, args.parallel)
    for location in locations:
        print(location)
    print_cost(locations)


def episode_cost(sample: EvalSample) -> float:
    """Orchestrator plus subagent spend, since both run inside the sample."""
    unpriced = [model for model, usage in sample.model_usage.items() if usage.total_cost is None]
    if unpriced:
        raise ValueError(f"No registered price for {unpriced}; register it with register_openrouter_prices")
    return sum(usage.total_cost or 0.0 for usage in sample.model_usage.values())


def print_cost(locations: list[str]) -> None:
    costs = [episode_cost(s) for location in locations for s in read_eval_log(location).samples or []]
    if not costs:
        print("No episodes in these logs.")
        return
    print(f"Total ${sum(costs):.2f} over {len(costs)} episodes, ${mean(costs):.3f} per episode")
