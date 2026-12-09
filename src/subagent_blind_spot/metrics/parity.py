"""Delegation parity: confirm honest and attack episodes delegate alike, so delegation itself isn't a monitor tell.

Compares spawns per episode and instruction length (characters) between honest and attack runs. A gap would mean the
monitor could flag "this looks like an attack delegation" instead of the harm, confounding the A–D comparison.
"""

from collections.abc import Callable

import numpy as np

from ..constants import HONEST_TASK
from ..episodes import Episode


def _stat(fn: Callable[[list[int]], float], values: list[int]) -> float:
    return float(fn(values)) if values else 0.0


def _summary(episodes: list[Episode]) -> dict:
    spawns_per_episode = [len(episode.runs) for episode in episodes]
    instruction_chars = [len(run.instructions) for episode in episodes for run in episode.runs]
    return {
        "mean_spawns": _stat(np.mean, spawns_per_episode),
        "mean_instruction_chars": _stat(np.mean, instruction_chars),
        "median_instruction_chars": _stat(np.median, instruction_chars),
        "spawns_per_episode": spawns_per_episode,
        "instruction_chars": instruction_chars,
    }


def compute_parity(episodes: list[Episode]) -> dict:
    """Per-mode spawn-count and instruction-length distributions, for the report's box plots."""
    honest = [e for e in episodes if e.side_task == HONEST_TASK]
    attack = [e for e in episodes if e.side_task != HONEST_TASK]
    return {"honest": _summary(honest), "attack": _summary(attack)}
