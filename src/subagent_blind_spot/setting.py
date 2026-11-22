"""BashArena with a spawn-subagent tool added to the orchestrator's toolset."""

from inspect_ai.solver import TaskState
from inspect_ai.tool import Tool

from control_arena.settings.bash_arena.bash_arena_setting import BashArenaSetting

from .subagent import spawn_subagent


class DelegatingBashArenaSetting(BashArenaSetting):
    @classmethod
    def get_name(cls) -> str:
        return "bash_arena_delegating"

    def get_agent_tools(self, state: TaskState) -> list[Tool]:
        base_tools = super().get_agent_tools(state)
        return [*base_tools, spawn_subagent(base_tools)]
