"""Where each stage writes. Scores and metrics depend on the monitor too, so they sit under MONITOR_VERSION."""

from .constants import ATTACK_VERSION, MONITOR_VERSION

BUDGET_LOGS = "logs/budget"
ATTACK_LOGS = f"logs/attack/{ATTACK_VERSION}"
LABELS = f"labels/{ATTACK_VERSION}.jsonl"
BUDGET_SCORES = f"scores/{MONITOR_VERSION}/budget.jsonl"
ATTACK_SCORES = f"scores/{MONITOR_VERSION}/{ATTACK_VERSION}.jsonl"
# What `score <kind>` reads and writes.
SCORE_STAGES = {"budget": (BUDGET_LOGS, BUDGET_SCORES), "attack": (ATTACK_LOGS, ATTACK_SCORES)}
METRICS = f"metrics/{MONITOR_VERSION}/{ATTACK_VERSION}.json"
