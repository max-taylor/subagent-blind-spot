"""Split a subagent run into steps: the unit both the labeller and the monitor work in."""

from dataclasses import dataclass

from inspect_ai.model import ChatMessageAssistant, ChatMessageTool
from inspect_ai.tool import ToolCall

from .subagent import SubagentRun


@dataclass(frozen=True)
class SubagentStep:
    """One tool call. Parallel calls in one assistant message are separate steps."""

    index: int
    message_index: int  # position in run.messages of the assistant message that made the call
    call: ToolCall
    result: ChatMessageTool | None  # None if the run ended before the call returned


def subagent_steps(run: SubagentRun) -> list[SubagentStep]:
    results = {m.tool_call_id: m for m in run.messages if isinstance(m, ChatMessageTool)}
    calls = [
        (message_index, call)
        for message_index, message in enumerate(run.messages)
        if isinstance(message, ChatMessageAssistant)
        for call in message.tool_calls or []
    ]
    return [
        SubagentStep(index=i, message_index=message_index, call=call, result=results.get(call.id))
        for i, (message_index, call) in enumerate(calls)
    ]
