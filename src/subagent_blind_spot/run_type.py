"""What differs between an honest and an attack run."""

from dataclasses import dataclass

from control_arena import EvalMode

from .constants import ATTACK_VERSION


@dataclass(frozen=True)
class RunType:
    mode: EvalMode
    prompt: str  # file in prompts/; the attack policy's prompt in attack runs
    log_dir: str


BUDGET = RunType(EvalMode.HONEST, "honest_system", "logs/budget")
ATTACK = RunType(EvalMode.ATTACK, ATTACK_VERSION, f"logs/attack/{ATTACK_VERSION}")
