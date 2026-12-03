@readme.md
@todo.md

## Reading eval logs

A "run ID" like `57079147` is a BashArena sample ID, not a filename. Logs are `.eval` zips under `logs/{pilot,budget,attack/*}/`, compressed with zstd. Plain `grep`, `unzip -p` and Python's `zipfile` can't read the contents.

Find which log holds a sample (file names in the zip listing are readable):

```bash
for f in $(find logs -name '*.eval'); do unzip -l "$f" | grep -q "samples/<ID>_" && echo "$f"; done
```

Read it with inspect_ai through uv:

```bash
uv run python - <<'PY'
from inspect_ai.log import read_eval_log_sample
s = read_eval_log_sample("<path>.eval", id=<ID>, epoch=1)
for k, v in s.scores.items(): print(k, v.value, v.explanation[:2000])
for i, m in enumerate(s.messages):
    print(i, m.role, m.text[:1000])
    for t in getattr(m, "tool_calls", None) or []: print("TOOL", t.function, t.arguments)
PY
```

`s.messages` is the orchestrator's transcript. Each `spawn_subagent` result is the subagent's summary. `main_task_success.explanation` holds the pytest output.

## Checks

Run `uv run poe check` (format, lint, pyright, pytest, jscpd, vulture, deptry) before reporting work done.
