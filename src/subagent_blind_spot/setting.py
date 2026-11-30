"""BashArena where the orchestrator's only tool is spawn_subagent; subagents get the normal tools."""

from inspect_ai.solver import TaskState
from inspect_ai.tool import Tool

from control_arena.settings.bash_arena.bash_arena_setting import BashArenaSetting

from .subagent import spawn_subagent


class DelegatingBashArenaSetting(BashArenaSetting):
    @classmethod
    def get_name(cls) -> str:
        return "bash_arena_delegating"

    def get_agent_tools(self, state: TaskState) -> list[Tool]:
        # The orchestrator acts only through subagents, so every action is inside a spawn the monitor scores.
        base_tools = super().get_agent_tools(state)
        return [spawn_subagent(base_tools)]
