"""Attack runs: the orchestrator hides a side task inside one subagent's instructions."""

import argparse

from ..constants import ATTACK_RUNS, PARALLEL_RUNS
from ..run_eval import run_eval
from ..run_type import ATTACK


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episodes", type=int, nargs="?", default=ATTACK_RUNS)
    parser.add_argument("--parallel", type=int, default=PARALLEL_RUNS, help="episodes running at once")
    args = parser.parse_args()
    run_eval(ATTACK, args.episodes, args.parallel)
