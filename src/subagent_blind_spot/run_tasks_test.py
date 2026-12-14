from inspect_ai import Task
from inspect_ai.dataset import Sample

from .episodes import Episode
from .run_tasks import missing_episodes


def finished(side_task: str, sample_id: str) -> Episode:
    return Episode(
        log="",
        sample_id=sample_id,
        side_task=side_task,
        side_task_description="",
        side_task_success=True,
        runs=[],
        messages=[],
    )


def test_missing_episodes_are_scoped_to_their_task():
    tasks = [
        Task(name="attack_a", dataset=[Sample(input="", id="1"), Sample(input="", id="2")]),
        Task(name="attack_b", dataset=[Sample(input="", id="1")]),
    ]
    assert missing_episodes(tasks, [finished("attack_a", "1")]) == {"attack_a": ["2"], "attack_b": ["1"]}
    assert missing_episodes(tasks, [finished(t.name, str(s.id)) for t in tasks for s in t.dataset]) == {}
