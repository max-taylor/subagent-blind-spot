from control_arena import EvalMode
from inspect_ai.model import GenerateConfig
from ..constants import MAX_ORCHESTRATOR_STEPS, MAX_TOKENS_PER_EPISODE, MAX_TOKENS_PER_TURN, REASONING_EFFORT, ATTACK_VERSION, CONCURRENT_CALLS_PER_EPISODE, MODES
from control_arena.eval import ControlEvalConfig, get_control_task
from control_arena.policy import untrusted_policy_builder, attack_policy_builder, trusted_policy_builder
from control_arena.settings.bash_arena.task.dataset import DatasetSpec
from ..setting import DelegatingBashArenaSetting
from ..prompts.loader import load_prompt
import os
from subagent_blind_spot.openrouter.pricing import register_openrouter_prices
import argparse
from inspect_ai import eval

from subagent_blind_spot.constants import PARALLEL_RUNS, AUDIT_BUDGET_RUNS
from dotenv import load_dotenv

LOG_DIR = "logs/budget"

def run_audit_budget(episodes: int, parallel: int):
    setting = DelegatingBashArenaSetting(dataset_spec=DatasetSpec(max_tasks=episodes))
    policy = untrusted_policy_builder()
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
        system_prompt=load_prompt("honest_system"),
        log_dir=LOG_DIR,
    )
    tasks = [
        get_control_task(setting, policy, EvalMode.HONEST, eval_config=config, task_name="honest"),
    ]
    logs = eval(tasks, **config.eval_args())
    return [log.location for log in logs]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episodes", type=int, nargs="?", default=AUDIT_BUDGET_RUNS)
    parser.add_argument("--parallel", type=int, default=PARALLEL_RUNS, help="episodes running at once, per mode")
    args = parser.parse_args()

    load_dotenv()
    register_openrouter_prices([os.environ["UNTRUSTED_MODEL"]])

    run_audit_budget(args.episodes, args.parallel)


    
