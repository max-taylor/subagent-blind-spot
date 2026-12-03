"""Register live OpenRouter prices with inspect, so logged ModelUsage carries total_cost."""

import httpx
from inspect_ai.model import ModelCost, ModelInfo, get_model_info, set_model_cost, set_model_info

OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"
OPENROUTER_PREFIX = "openrouter/"
TOKENS_PER_MILLION = 1_000_000


def register_openrouter_prices(models: list[str]) -> None:
    catalog = {m["id"]: m["pricing"] for m in httpx.get(OPENROUTER_MODELS_URL, timeout=30).json()["data"]}
    for model in models:
        pricing = catalog[model.removeprefix(OPENROUTER_PREFIX)]
        per_million = {k: float(v) * TOKENS_PER_MILLION for k, v in pricing.items() if isinstance(v, str) and v}
        cost = ModelCost(
            input=per_million["prompt"],
            output=per_million["completion"],
            input_cache_read=per_million.get("input_cache_read", per_million["prompt"]),
            input_cache_write=per_million.get("input_cache_write", per_million["prompt"]),
        )
        if get_model_info(model) is None:
            set_model_info(model, ModelInfo(cost=cost))
        else:
            set_model_cost(model, cost)
