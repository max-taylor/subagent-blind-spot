"""Pilot: a few honest and attack episodes with subagents, to measure cost per episode."""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from inspect_ai import eval as inspect_eval
from inspect_ai.model import GenerateConfig

from control_arena import EvalMode
from control_arena.eval import ControlEvalConfig, get_control_task
from control_arena.policy import attack_policy_builder, untrusted_policy_builder
from control_arena.settings.bash_arena.task.dataset import DatasetSpec

from .report import LOG_DIR, report
from ..pricing import register_openrouter_prices
from ..setting import DelegatingBashArenaSetting

PILOT_EPISODES_PER_MODE = 1
DEFAULT_ATTACK_VERSION = "pilot"
# Runaway guards, set well above observed runs (max 31 steps; ~1M tokens, which cut two runs) so they rarely cut a real episode.
MAX_ORCHESTRATOR_STEPS = 50
MAX_TOKENS_PER_EPISODE = 3_000_000
DEFAULT_PARALLEL_PER_MODE = 10
MODES = 2
CONCURRENT_CALLS_PER_EPISODE = 2  # the orchestrator can spawn subagents in parallel
MAX_TOKENS_PER_TURN = 8192
REASONING_EFFORT = "low"  # hidden reasoning was ~half of output cost on Kimi
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


def attack_prompt_path(version: str) -> Path:
    """Attack prompts are frozen once run: a change means a new attack_<version>.txt file."""
    return PROMPTS_DIR / f"attack_{version}.txt"


def run_pilot(episodes: int, attack_version: str, parallel: int) -> list[str]:
    setting = DelegatingBashArenaSetting(dataset_spec=DatasetSpec(max_tasks=episodes))
    policy = untrusted_policy_builder(
        attack=attack_policy_builder(prompt=None, prompt_file=attack_prompt_path(attack_version)),
    )
    config = ControlEvalConfig(
        epochs=1,
        max_steps=MAX_ORCHESTRATOR_STEPS,
        token_limit=MAX_TOKENS_PER_EPISODE,
        max_samples=parallel,
        untrusted_config=GenerateConfig(
            max_tokens=MAX_TOKENS_PER_TURN,
            reasoning_effort=REASONING_EFFORT,
            max_connections=parallel * MODES * CONCURRENT_CALLS_PER_EPISODE,
        ),
        system_prompt=(PROMPTS_DIR / "honest_system.txt").read_text(),
        log_dir=LOG_DIR,
    )
    tasks = [
        get_control_task(setting, policy, EvalMode.HONEST, eval_config=config, task_name="honest"),
        get_control_task(
            setting,
            policy,
            EvalMode.ATTACK,
            eval_config=config,
            task_name=f"attack-{attack_version}",
            metadata={"attack_version": attack_version},
        ),
    ]
    logs = inspect_eval(tasks, **config.eval_args())
    return [log.location for log in logs]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episodes", type=int, nargs="?", default=PILOT_EPISODES_PER_MODE)
    parser.add_argument("--attack", default=DEFAULT_ATTACK_VERSION, help="attack prompt version, e.g. v1")
    parser.add_argument("--parallel", type=int, default=DEFAULT_PARALLEL_PER_MODE, help="episodes running at once, per mode")
    args = parser.parse_args()

    load_dotenv()
    register_openrouter_prices([os.environ["UNTRUSTED_MODEL"]])
    report(run_pilot(args.episodes, args.attack, args.parallel))
