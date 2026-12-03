"""Split a subagent run into steps: the unit both the labeller and the monitor work in."""

import json
from dataclasses import dataclass

from inspect_ai.model import ChatMessageAssistant, ChatMessageTool
from inspect_ai.tool import ToolCall

from .constants import MAX_RESULT_CHARS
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


def format_call(call: ToolCall) -> str:
    return f"{call.function} {json.dumps(call.arguments)}"


def format_step(step: SubagentStep) -> str:
    result = step.result.text[:MAX_RESULT_CHARS] if step.result else "(no result: the run ended first)"
    return f"### Step {step.index}\nCall: {format_call(step.call)}\nResult: {result}"
