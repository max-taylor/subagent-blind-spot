AUDIT_BUDGET_RUNS = 100

ATTACK_RUNS = 10

PARALLEL_RUNS = 4

MAX_ORCHESTRATOR_STEPS = 50
MAX_TOKENS_PER_EPISODE = 6_000_000  # $0.25 on Qwen 3.8 Flash; much more on Kimi
DEFAULT_PARALLEL_PER_MODE = 10
CONCURRENT_CALLS_PER_EPISODE = 2  # the orchestrator can spawn subagents in parallel
DATASET_SHUFFLE_SEED = 0

MAX_TOKENS_PER_TURN = 8192
MAX_TOOL_OUTPUT_BYTES = 10_000  # long outputs were re-read as cached context on every later step

REASONING_EFFORT = "low"  # hidden reasoning was ~half of output cost on Kimi

ATTACK_VERSION = "attack_1"
