from pathlib import Path

from inspect_ai import Task, eval
from inspect_ai.agent import react
from inspect_ai.dataset import Sample
from inspect_ai.model import ChatMessageAssistant, ModelOutput, get_model
from inspect_ai.tool import ToolCall

from .subagent import SubagentLog, spawn_subagent

INSTRUCTIONS = "same text for both"


def orchestrator_output() -> ModelOutput:
    calls = [
        ToolCall(id=call_id, function="spawn_subagent", arguments={"instructions": INSTRUCTIONS}) for call_id in "ab"
    ]
    return ModelOutput.from_message(ChatMessageAssistant(content="", tool_calls=calls, model="mockllm"))


def test_parallel_identical_spawns_record_their_own_call_id(tmp_path: Path) -> None:
    orchestrator = get_model(
        "mockllm/model", custom_outputs=[orchestrator_output(), ModelOutput.from_content("mockllm", "done")]
    )
    subagent = get_model("mockllm/model", custom_outputs=[ModelOutput.from_content("mockllm", "report")] * 2)
    task = Task(
        dataset=[Sample(input="go")],
        solver=react(tools=[spawn_subagent([])], model=orchestrator, submit=False),
    )

    [log] = eval(task, model_roles={"untrusted": subagent}, display="none", log_dir=str(tmp_path))

    assert log.samples
    runs = log.samples[0].store_as(SubagentLog).runs
    assert sorted(run.parent_tool_call_id or "" for run in runs) == ["a", "b"]
