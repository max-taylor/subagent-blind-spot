"""Smoke test: load BashArena datasets, and build eval tasks if Docker is available."""

import shutil

from control_arena import EvalMode, __version__
from control_arena.eval import get_control_task
from control_arena.micro_protocol import trusted_monitoring_builder
from control_arena.settings.bash_arena.bash_arena_setting import BashArenaSetting

MAX_TASKS = 2


def main() -> None:
    print(f"control-arena {__version__}")

    setting = BashArenaSetting()
    setting.dataset_spec.max_tasks = MAX_TASKS
    has_docker = shutil.which("docker") is not None

    for mode in (EvalMode.HONEST, EvalMode.ATTACK):
        dataset = setting.get_dataset(mode)
        print(f"{mode.value}: {len(dataset)} samples, first: {dataset[0].id}")
        if has_docker:
            task = get_control_task(setting, trusted_monitoring_builder(), mode, dataset=dataset)
            print(f"  built task '{task.name}'")

    if not has_docker:
        print("Docker not found: skipped task build. Install Docker to run evals.")
    print("OK")
