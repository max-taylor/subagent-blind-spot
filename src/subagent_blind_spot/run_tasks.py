"""Run the planned episodes, or with resume only those with no finished run in the logs. Shared by `budget` and `attack`."""

from argparse import ArgumentParser

from control_arena.eval import ControlEvalConfig
from inspect_ai import Task, eval

from .cost import print_cost
from .episodes import Episode, read_episodes


def missing_episodes(tasks: list[Task], finished: list[Episode]) -> dict[str, list[str]]:
    """Task name -> sample ids with no finished run. Tasks with none left are omitted (tasks can share sample ids)."""
    done = {(episode.side_task, episode.sample_id) for episode in finished}
    missing = {task.name: [str(s.id) for s in task.dataset if (task.name, str(s.id)) not in done] for task in tasks}
    return {name: ids for name, ids in missing.items() if ids}


def add_resume_argument(parser: ArgumentParser, log_dir: str) -> None:
    parser.add_argument(
        "--resume",
        action="store_true",
        help=f"run only the episodes with no finished run in {log_dir}; pass the same episode total as before",
    )


def run_tasks(tasks: list[Task], config: ControlEvalConfig, log_dir: str, resume: bool) -> None:
    sample_ids = None
    if resume:
        missing = missing_episodes(tasks, read_episodes(log_dir))
        sample_ids = [f"{name}:{sample_id}" for name, ids in missing.items() for sample_id in ids]
        print(f"Resuming: {len(sample_ids)} of {sum(len(task.dataset) for task in tasks)} episodes left to run")
        # A task with nothing left would reach inspect with an empty dataset.
        tasks = [task for task in tasks if task.name in missing]
        if not tasks:
            return
    locations = [log.location for log in eval(tasks, sample_id=sample_ids, **config.eval_args())]
    for location in locations:
        print(location)
    print_cost(locations)
