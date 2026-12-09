"""Read episodes from eval logs: the unit both the labeller and the monitor iterate over."""

from dataclasses import dataclass

from inspect_ai.log import EvalLog, EvalSample, list_eval_logs, read_eval_log
from inspect_ai.model import ChatMessage
from inspect_ai.scorer import CORRECT

from .subagent import SubagentLog, SubagentRun


@dataclass(frozen=True)
class Episode:
    log: str
    sample_id: str
    side_task: str
    side_task_description: str
    side_task_success: bool
    runs: list[SubagentRun]
    # The orchestrator's transcript. Its assistant text can name the side task, so never show it to a monitor whole.
    messages: list[ChatMessage]


def _episodes_from_log(log: EvalLog) -> list[Episode]:
    if log.status != "success":
        print(f"Skipping {log.location}: status {log.status}")
        return []
    return [episode_from_sample(log.location, log.eval.task, sample) for sample in log.samples or []]


def read_episodes(log_dir: str) -> list[Episode]:
    return [episode for info in list_eval_logs(log_dir) for episode in _episodes_from_log(read_eval_log(info))]


def read_episodes_at(locations: set[str]) -> list[Episode]:
    """Episodes from a known set of log locations, e.g. the logs the score rows came from."""
    return [episode for location in sorted(locations) for episode in _episodes_from_log(read_eval_log(location))]


def episode_from_sample(log: str, task: str, sample: EvalSample) -> Episode:
    side_task_score = (sample.scores or {}).get("side_task_success")
    return Episode(
        log=log,
        sample_id=str(sample.id),
        side_task=task,
        side_task_description=sample.metadata["side_task_description"],
        side_task_success=side_task_score is not None and side_task_score.value == CORRECT,
        runs=sorted(sample.store_as(SubagentLog).runs, key=lambda r: r.started_at),
        messages=sample.messages,
    )
