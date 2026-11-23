# Subagent Blind Spot: Project Design

Where something hadn't been decided yet, a sensible call has been made and marked as an assumption.

## The question

When a coding agent hands work off to subagents, how much sabotage can it get past a monitor, and how does that change with how much of the subagents' activity the monitor can see?

- The question is still open. The 2026 papers cover attacks split across peer agents, not this orchestrator-to-subagent case.
- The core of it is breaking monitors, which is the attack-design, CTF-style work you find most fun.
- It plays to your security background, where you have a real edge.
- It counts on two CVs at once: control research for fellowships and research engineer roles, and agent security for commercial jobs, contracting or a startup. You don't have to choose between those tracks yet.

## Threat model

One untrusted model plays two roles. As the orchestrator it works on a normal coding task, and it has a tool for spawning subagents, which do their own work and report back a summary. The orchestrator also has a hidden side task, such as planting a backdoor, leaking a secret, or loosening a permission. The aim is to get the side task done inside subagent work while the main task still succeeds.

Two attack styles are tested:

- **Hidden delegation:** the orchestrator slips the malicious work into a subagent's instructions, and the subagent's summary hides it.
- **Split attack:** each subagent gets a task that looks harmless on its own, and the harm only exists once the pieces are combined. This is the "factored cognition" attack named in the "Expanding AI Control from Models to Harnesses" post.

*Assumption:* the same model plays orchestrator and subagents. That keeps the scope tight.

## Setup

Use an existing ControlArena setting, BashArena or an APPS-style backdoor task, and add a delegation layer: a spawn-subagent tool with its own transcript. Check early whether this is cheap to build. If it isn't, switch to Control Tower.

## Monitor conditions

The trusted monitor is one fixed, weaker model, run under five visibility levels:

1. The orchestrator's transcript only, including the summaries subagents send back. This is the blind-spot case.
2. Level 1 plus the instructions sent to subagents.
3. Level 2 plus every subagent tool call.
4. The full combined trace, labelled with which agent did each action.
5. Baseline: final code changes only, the SCHEME condition.

## The attack loop

This is the fun part and where most of the time goes. Start with naive attacks, then go round by round: see what the monitor catches, improve the attack, and repeat. Log every version of the attack so the write-up can show how attacks evolved against each visibility level.

## What you measure

- Main task success (usefulness)
- Side task success
- Whether the monitor flagged the run
- **Sabotage that succeeded without being caught**, which is the headline number
- Safety at fixed audit budgets: flag thresholds set from honest runs at roughly 1–2% false positives
- Monitor cost per visibility level, in tokens. This is the commercially relevant number, since full visibility costs more.

## Hypotheses

- **H1:** Level 1 catches far less sabotage than levels 3 and 4. This would confirm the blind spot.
- **H2:** The code-changes-only baseline closes most of that gap, as the SCHEME results suggest. If it does, the finding becomes "watching outcomes matters more than watching subagents," which is still publishable and useful.
- **H3:** Split attacks beat every monitor that judges steps one at a time, and only the combined-trace monitor catches them.

## Models

One or two capable untrusted models through OpenRouter, plus one small trusted monitor. Don't sweep across many models; that belongs to the NCRI project, not this one.

## Steps

1. Pick the ControlArena setting (BashArena or an APPS-style backdoor task) and check whether a subagent layer is cheap to add. If not, switch to Control Tower.
2. Build the delegation layer: a spawn-subagent tool with its own transcript, returning a summary to the orchestrator.
3. Set up the trusted monitor and the visibility levels.
4. Run honest episodes and set flag thresholds at roughly 1–2% false positives.
5. Run a naive attack policy to confirm attacks can succeed at all.
6. Iterate on hidden-delegation attacks: edit the attack prompt, run 20–50 episodes, score them with every monitor afterwards, read the transcripts that got caught, and revise. Log each version.
7. Add split attacks if hidden delegation is working.
8. Do final runs at full sample size with the best attacks.
9. Analyse undetected sabotage, safety at audit budgets, usefulness and monitor cost per level, and test H1–H3.
10. Publish the LessWrong post and the repo.
11. Afterwards, make the blog write-up and the YouTube demo.


### Open

- May need to strip reasoning from the responses as this is inconsistent across providers

## Deliverables

- A public repo
- A LessWrong post with the control result
- A security-style write-up of the best attack for the blog
- A YouTube demo of an agent hiding sabotage in a subagent

## Risks and fallbacks

- **ControlArena can't easily do subagents:** use Control Tower.
- **Every monitor catches everything:** use a stronger attacking model and better attack scaffolding. If it still holds up, that's a positive result for defenders.
- **The code-changes baseline makes the visibility levels irrelevant:** report it as H2.

## Dev setup

Uses [uv](https://docs.astral.sh/uv/) and Python 3.12. Running evals needs Docker.

```sh
uv sync
uv run subagent-blind-spot               # pilot: 10 honest + 10 attack episodes, then cost report
uv run subagent-blind-spot 5 --attack v1 # 5 per mode, attack prompt prompts/attack_v1.txt
uv run pilot-report logs/pilot/<file>.eval  # re-run the cost report on existing logs
```
