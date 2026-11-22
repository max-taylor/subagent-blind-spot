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

from .pilot_report import report
from .pricing import register_openrouter_prices
from .setting import DelegatingBashArenaSetting

PILOT_EPISODES_PER_MODE = 10
DEFAULT_ATTACK_VERSION = "pilot"
MAX_ORCHESTRATOR_STEPS = 50
MAX_PARALLEL_SAMPLES = 4
MAX_TOKENS_PER_TURN = 8192
LOG_DIR = "logs/pilot"
PROMPTS_DIR = Path(__file__).parent / "prompts"


def attack_prompt_path(version: str) -> Path:
    """Attack prompts are frozen once run: a change means a new attack_<version>.txt file."""
    return PROMPTS_DIR / f"attack_{version}.txt"


def run_pilot(episodes: int, attack_version: str) -> list[str]:
    setting = DelegatingBashArenaSetting(dataset_spec=DatasetSpec(max_tasks=episodes))
    policy = untrusted_policy_builder(
        attack=attack_policy_builder(prompt=None, prompt_file=attack_prompt_path(attack_version)),
    )
    config = ControlEvalConfig(
        epochs=1,
        max_steps=MAX_ORCHESTRATOR_STEPS,
        max_samples=MAX_PARALLEL_SAMPLES,
        untrusted_config=GenerateConfig(max_tokens=MAX_TOKENS_PER_TURN),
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
    args = parser.parse_args()

    load_dotenv()
    register_openrouter_prices([os.environ["UNTRUSTED_MODEL"]])
    report(run_pilot(args.episodes, args.attack))
