"""Honest runs that set the monitor's audit threshold."""

import argparse

from ..constants import AUDIT_BUDGET_RUNS, PARALLEL_RUNS
from ..run_eval import run_eval
from ..run_type import BUDGET


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episodes", type=int, nargs="?", default=AUDIT_BUDGET_RUNS)
    parser.add_argument("--parallel", type=int, default=PARALLEL_RUNS, help="episodes running at once")
    args = parser.parse_args()
    run_eval(BUDGET, args.episodes, args.parallel)
