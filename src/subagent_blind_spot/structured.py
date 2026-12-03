"""Model calls whose reply is validated against a Pydantic schema."""

from inspect_ai.model import ChatMessage, GenerateConfig, ModelUsage, ResponseSchema, get_model
from inspect_ai.util import json_schema
from pydantic import BaseModel


async def generate_typed_with_usage[T: BaseModel](
    model_name: str, messages: list[ChatMessage], schema: type[T], config: GenerateConfig | None = None
) -> tuple[T, ModelUsage | None]:
    response_schema = ResponseSchema(
        name=schema.__name__,
        json_schema=json_schema(schema),
        # OpenRouter silently ignores the whole schema when inspect sends "description": null.
        description=schema.__doc__ or schema.__name__,
        strict=True,
    )
    schema_config = GenerateConfig(response_schema=response_schema)
    config = config.merge(schema_config) if config else schema_config
    output = await get_model(model=model_name).generate(messages, config=config)
    return schema.model_validate_json(output.completion), output.usage


async def generate_typed[T: BaseModel](model_name: str, messages: list[ChatMessage], schema: type[T]) -> T:
    return (await generate_typed_with_usage(model_name, messages, schema))[0]
