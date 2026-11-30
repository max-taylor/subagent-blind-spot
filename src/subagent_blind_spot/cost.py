"""Read spend from eval logs. Needs prices registered first (see openrouter.pricing)."""

from statistics import mean

from inspect_ai.log import EvalSample, read_eval_log


def episode_cost(sample: EvalSample) -> float:
    """Orchestrator plus subagent spend, since both run inside the sample."""
    unpriced = [model for model, usage in sample.model_usage.items() if usage.total_cost is None]
    if unpriced:
        raise ValueError(f"No registered price for {unpriced}; register it with register_openrouter_prices")
    return sum(usage.total_cost or 0.0 for usage in sample.model_usage.values())


def print_cost(locations: list[str]) -> None:
    costs = [episode_cost(s) for location in locations for s in read_eval_log(location).samples or []]
    if not costs:
        print("No episodes in these logs.")
        return
    print(f"Total ${sum(costs):.2f} over {len(costs)} episodes, ${mean(costs):.3f} per episode")
