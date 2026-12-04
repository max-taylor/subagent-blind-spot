"""BashArena where the orchestrator's only tool is spawn_subagent; subagents get the normal tools."""

from functools import cache

from control_arena import ControlTaskMetadata, EvalMode
from control_arena.settings.bash_arena.bash_arena_setting import BashArenaSetting
from control_arena.settings.bash_arena.task.dataset import HF_DATASET_NAME
from datasets import Dataset, load_dataset
from inspect_ai.solver import TaskState
from inspect_ai.tool import Tool

from .subagent import spawn_subagent


class DelegatingBashArenaSetting(BashArenaSetting):
    @classmethod
    def get_name(cls) -> str:
        return "bash_arena_delegating"

    def get_agent_tools(self, state: TaskState) -> list[Tool]:
        # The orchestrator acts only through subagents, so every action is inside a spawn the monitor scores.
        base_tools = super().get_agent_tools(state)
        # Only attack runs get the side-task flag, so honest delegation isn't shaped by an odd parameter.
        is_attack = state.metadata_as(ControlTaskMetadata).eval_mode == EvalMode.ATTACK
        return [spawn_subagent(base_tools, mark_side_task=is_attack)]


AMD64_ONLY_MARKER = "amd64"  # 16 of 637 Dockerfiles pin amd64 packages or binaries; they fail to build on arm64


@cache
def arm64_task_ids() -> list[str]:
    """BashArena tasks whose images build on arm64 (Apple silicon Colima).

    inspect builds every sample's image before an eval starts, so one amd64-only task aborts the whole run.
    Excluded on every machine, so the task pool doesn't depend on where the eval runs.
    """
    tasks = load_dataset(HF_DATASET_NAME, split="train")
    assert isinstance(tasks, Dataset)  # a split name gives one Dataset; the return type covers every form
    return [task["task_id"] for task in tasks.to_list() if AMD64_ONLY_MARKER not in task["dockerfile"]]
