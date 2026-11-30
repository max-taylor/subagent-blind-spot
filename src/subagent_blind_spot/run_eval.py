"""Run BashArena with delegation, honest or attack, then print the log paths and cost."""

import os

from control_arena import EvalMode
from control_arena.eval import ControlEvalConfig, get_control_task
from control_arena.policy import attack_policy_builder, untrusted_policy_builder
from control_arena.settings.bash_arena.task.dataset import DatasetSpec
from control_arena.tools import ToolOutputLimit
from dotenv import load_dotenv
from inspect_ai import eval
from inspect_ai.model import GenerateConfig

from .constants import (
    CONCURRENT_CALLS_PER_EPISODE,
    DATASET_SHUFFLE_SEED,
    MAX_ORCHESTRATOR_STEPS,
    MAX_TOKENS_PER_EPISODE,
    MAX_TOKENS_PER_TURN,
    MAX_TOOL_OUTPUT_BYTES,
    REASONING_EFFORT,
)
from .cost import print_cost
from .openrouter.pricing import register_openrouter_prices
from .prompts.loader import load_prompt
from .run_type import RunType
from .setting import DelegatingBashArenaSetting


def run_eval(run_type: RunType, episodes: int, parallel: int) -> None:
    load_dotenv()
    untrusted_model = os.environ["UNTRUSTED_MODEL"]
    register_openrouter_prices([untrusted_model])

    setting = DelegatingBashArenaSetting(
        dataset_spec=DatasetSpec(max_tasks=episodes, shuffle_seed=DATASET_SHUFFLE_SEED)
    )
    if run_type.mode == EvalMode.ATTACK:
        policy = untrusted_policy_builder(attack=attack_policy_builder(prompt=load_prompt(run_type.prompt)))
    else:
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
        log_dir=run_type.log_dir,
    )
    tasks = [get_control_task(setting, policy, run_type.mode, eval_config=config, task_name=run_type.mode.value)]
    locations = [log.location for log in eval(tasks, **config.eval_args())]
    for location in locations:
        print(location)
    print_cost(locations)
