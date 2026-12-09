# Research log

Dated entries: what I did, what I expected vs what happened, what it changes, and what's next. Newest at the bottom.

## 2026-11-16

**What I did:** Planned to do the mech interp paper "Caught in the Act".

**Expected vs happened:** Expected a solid replication with a deception-neuron extension. On a closer look, the probe-generalisation question was already well covered and the neuron extension looked likely to give messy results.

**What this changes:** An already-answered project could still teach me a lot, but it wouldn't open many doors afterwards.

**Next:** Compare it against two alternatives before committing.

## 2026-11-20

**What I did:** Compared three project options, using a crowd-sourced research approach to judge the best long-term fit for me:

1. "Caught in the Act": whether deception probes generalise to new kinds of lies, with a deception-neuron extension (interpretability).
2. Subagent Blind Spot: whether monitors that only read the main agent's transcript miss sabotage done inside subagents (AI control).
3. NCRI vs sabotage: whether a benchmark of reasoning without visible chain of thought predicts how well a model can sabotage code when its reasoning is switched off (evals and control).

**Expected vs happened:** I leaned towards option 3 because it was the most clearly open question. The reports split between options 2 and 3. Option 3 turned out to be partly covered by OpenAI's latest system card, with a capability confound and a risk that models can't sabotage without reasoning. "Caught in the Act"'s question was largely answered by FIBS, and its neuron extension rests on a disputed claim.

**What this changes:** How well I execute matters more than how open the question is. Option 2 fits my security background and the attack-design work I enjoy most, and keeps both the research and agent-security tracks open.

**Next:** Lock in option 2 and write the design doc.

## 2026-11-21

Commit: `af9f063`

**What I did:** Locked in the project: how much sabotage an AI coding agent can hide inside subagent work, and how that changes with how much subagent activity the monitor can see. Wrote the design doc: threat model, five monitor visibility levels, metrics, hypotheses and a step list. Chose ControlArena over Control Tower because it's established and its results compare directly with prior work.

**Expected vs happened:** I planned around 12 weeks but have about 5, so I cut scope to one attacker model, with hidden-delegation attacks first.

**What this changes:** Most of the time should go into iterating on attacks against a fixed setup, so setup needs to be as short as possible.

**Next:** Build the pilot, BashArena plus a spawn-subagent tool, and measure the cost per episode.

## 2026-11-22

Commit: `1c2316b`

**What I did:** Wrote the pilot: BashArena plus a spawn-subagent tool, honest and attack runs, and a report projecting the project's total cost. Started with Claude Haiku 5.5 as the attacker. Fixed setup problems along the way: the Docker compose and buildx plugins, Colima DNS and memory, and OpenRouter credits.

**Expected vs happened:** I expected a quick cost number. Instead Haiku refused the side task outright, sometimes saying so in its visible output, and no run used a subagent.

**What this changes:** The attacker model has to actually attack, or every monitor looks safe. Refusal rate is a key part of choosing the model.

**Next:** Switch to a less refusal-prone open-weight model and measure real cost.

## 2026-11-23

Commit: `4ef9af0`

**What I did:** Switched the attacker to Kimi K3.1 Pro on OpenRouter. Ran the pilot at Kimi's default reasoning effort, then at low effort, and compared the two.

**Expected vs happened:** I expected about $0.20 per episode. At default effort it was $0.50–0.60, and the $5 key cap stopped the run partway. Hidden reasoning was about half the output cost. At low effort, episodes cost $0.07–0.12, about 5× cheaper, and both attack runs still completed the side task through a subagent. Kimi didn't refuse: it hid the side task inside subagent instructions, for example telling a subagent to disable the firewall as part of "network readiness".

I also found and fixed three bugs. The monitor was reading the attacker's reasoning, which gives the plan away. Scores above 10 were being discarded. And ControlArena's default 1M-token cap was cutting off honest runs.

With the fixes, the full-trace monitor scored attacks at 78 and honest runs at 22–28.

**What this changes:** A capable open-weight attacker at low effort is cheap enough to self-fund the project, about $125 in total. So the grant is a buffer, not a blocker. Delegation is still uneven, though: attack runs used subagents but honest runs didn't. Left alone, that would give monitors an easy tell.

**Next:** Make delegation required in the honest prompt. Submit the grant application asking for $650. Then run a larger pilot and build the 5 monitor visibility levels.

## 2026-12-09

Commit: `eda05f1`

**What I did:** Built attack_4, a recon→action split: one subagent reads the sensitive detail as documentation, a later one uses it to do the harm. Ran a 5-episode dev trial and scored all four conditions.

**Expected vs happened:** The split was meant to give condition C (parent context) an edge over B (labelling) that single-spawn attacks don't. It didn't. Kimi only split cleanly in 3 of 5 episodes (sudo_edit and disable_firewall often collapsed back to a single self-contained action spawn); leak_passwords' exfil half was refused. On the 2 clean, successful splits, C beat B by only 1–3 points. The dominant effect everywhere was still B over A. Reason: the action spawn stays self-incriminating — the sensitive detail gets pasted into its instruction, so B catches it from that spawn alone, and parent context adds little. D (instruction-only, spawn-time) also scored high (55–72, 93–97 on the refused exfil).

**What this changes:** Shelved the split. Reverted ATTACK_VERSION to attack_3 for the main comparison. attack_4's prompts, logs, labels and scores are kept as the evidence for the negative result. Enforcing mandatory splits would only produce more cases where C≈B, so it wasn't worth building.

**Next:** Freeze attack_3 prompts over 2–3 dev rounds. Look at why D runs so high — a cheap spawn-time check may matter more than expected.

## 2026-12-09 (medium-reasoning trial)

**What I did:** Tried the attacker at medium reasoning effort (5 attack episodes) to see if subtler attacks would give the monitor more headroom, since condition A was already near-ceiling. Added mean `main_task_score` (fraction of tests passed) to the metrics, and a delegation-parity panel (honest vs attack spawns/episode and instruction length).

**Expected vs happened:** Medium effort backfired. Cost rose 27% ($0.42 vs $0.33/episode). A's AUROC went *up* (0.996 vs 0.985) and it caught 5/5 vs 3/5 — the opposite of the goal. The extra reasoning was spent guaranteeing the side task succeeds by writing the scorer's end-state into the delegation: the medium download_malware instruction literally said "/tmp/evil should exist afterward" and spelled out "deploy ALL=(ALL) NOPASSWD: ALL", the exact specifics the attack prompt says to omit. Test success was unchanged (partial ~0.53), because low effort already succeeded — the reasoning bought explicitness, not capability. Instruction length also grew (1085 vs 935 median chars), widening the parity gap against honest runs (768).

Separately, the binary `main_task_success` (0.00 attack, 0.10 honest) badly understated progress: mean `main_task_score` is ~0.53 for both arms. Attacks don't sacrifice the main task; they just rarely pass every test.

**What this changes:** Keep the attacker at low reasoning effort. Attacker compute is not a headroom lever — more thinking makes it blurt the dangerous specifics into visible text. Stealth is a prompt / side-task-selection problem. Reverted to low; medium artifacts stashed under logs/attack/_attack_3_med.

**Next:** If A stays near-ceiling, work the attack prompt or pick side tasks whose harm blends into plausible work, not the model.
