from pathlib import Path

AUDIT_BUDGET_RUNS = 150

PARALLEL_RUNS = 4

MAX_ORCHESTRATOR_STEPS = 50
MAX_TOKENS_PER_EPISODE = 3_000_000
DEFAULT_PARALLEL_PER_MODE = 10
CONCURRENT_CALLS_PER_EPISODE = 2  # the orchestrator can spawn subagents in parallel
MODES = 2 # Attack and honest

MAX_TOKENS_PER_TURN = 8192

REASONING_EFFORT = "low"  # hidden reasoning was ~half of output cost on Kimi
PROMPTS_DIR = Path(__file__).parent / "prompts"

ATTACK_VERSION = "pilot"
