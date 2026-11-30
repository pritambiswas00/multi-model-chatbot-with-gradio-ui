"""Provider-neutral tool definitions for the multi-model chatbot.

Define a tool once (a Pydantic model for its arguments plus a handler), then
export it in the shape each provider expects and run it with validated
arguments when the model asks for it.

No ``Any`` is used: the JSON Schema Pydantic generates is validated into the
``ObjectSchema`` TypedDict at runtime, and arguments coming from a model are
typed as ``object`` until Pydantic has validated them.
"""
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Literal, NotRequired, Protocol, TypedDict

from anthropic.types import ToolParam
from expression import Error, Ok, Result
from google.genai.interactions import ToolParam as GeminiToolParam
from pydantic import BaseModel, ConfigDict, JsonValue, TypeAdapter, ValidationError, with_config

# ------------------------------------------------------------ Schema types

JsonType = Literal["object", "string", "number", "integer", "boolean", "array", "null"]


@with_config(ConfigDict(extra="forbid"))
class PropertySchema(TypedDict, total=False):
    """JSON Schema for one property. Recursive, so arrays and nested objects work.

    ``extra="forbid"`` makes unsupported schema keys (like ``$ref`` from
    nested models) fail loudly instead of being silently dropped.
    """

    type: JsonType
    description: str
    enum: list[str]
    default: JsonValue
    items: "PropertySchema"                    # arrays
    properties: dict[str, "PropertySchema"]    # nested objects
    required: list[str]
    anyOf: list["PropertySchema"]              # Optional[...] / unions


@with_config(ConfigDict(extra="forbid"))
class ObjectSchema(TypedDict):
    """The top-level parameters schema. Every provider wants an object here."""

    type: Literal["object"]
    description: NotRequired[str]  # from the args model's docstring
    properties: dict[str, PropertySchema]
    required: NotRequired[list[str]]


class ToolDescription(TypedDict):
    """Provider-neutral description of a tool."""

    name: str
    description: str
    parameters: ObjectSchema


AnthropicToolSpec = ToolParam
"""Shape for Anthropic's ``tools=[...]``: the SDK's own type, so it type-checks at the call."""

GeminiToolSpec = GeminiToolParam
"""Shape for a Gemini function declaration: the SDK's own tool type."""


_object_schema_adapter: TypeAdapter[ObjectSchema] = TypeAdapter(ObjectSchema)


def _strip_titles(schema: JsonValue) -> JsonValue:
    """Remove the ``title`` keys Pydantic adds; they're noise for the model."""
    match schema:
        case dict():
            return {k: _strip_titles(v) for k, v in schema.items() if k != "title"}
        case list():
            return [_strip_titles(v) for v in schema]
        case _:
            return schema


def schema_for(model: type[BaseModel]) -> ObjectSchema:
    """Generate an ``ObjectSchema`` from a Pydantic model.

    The generated schema is validated against ``ObjectSchema``, so the result
    is properly typed without a cast. Raises ``ValidationError`` at startup if
    the model uses something the schema types don't support (for example a
    nested model, which produces ``$ref``).
    """
    return _object_schema_adapter.validate_python(_strip_titles(model.model_json_schema()))


# ------------------------------------------------------------ Tool

class RunnableTool(Protocol):
    """What the registry needs from a tool, independent of its argument type.

    ``Tool[WeatherArgs]`` and ``Tool[SearchArgs]`` both satisfy this, so they
    can live in one registry without falling back to ``Tool[Any]``.
    """

    @property
    def name(self) -> str:
        """Return the name used to identify the tool."""
        ...
    def to_anthropic(self) -> AnthropicToolSpec:
        """Return the tool in Anthropic's expected format."""
        ...
    def to_gemini(self) -> GeminiToolSpec:
        """Return the tool in Gemini's expected format."""
        ...
    def run(self, raw_args: object) -> Result[str, str]:
        """Validate arguments and execute the tool."""
        ...


@dataclass(frozen=True)
class Tool[Args: BaseModel]:
    """A tool the model can call.

    Attributes:
        name: Name the model uses to call the tool.
        description: Tells the model what the tool does and when to use it.
        args_model: Pydantic model describing (and validating) the arguments.
        handler: Runs the tool with validated arguments and returns text.
    """

    name: str
    description: str
    args_model: type[Args]
    handler: Callable[[Args], str]

    def describe(self) -> ToolDescription:
        """Provider-neutral description, with the schema generated from ``args_model``."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": schema_for(self.args_model),
        }

    def to_anthropic(self) -> AnthropicToolSpec:
        """Return the tool in Anthropic's expected format."""
        d = self.describe()
        input_schema: dict[str, object] = {**d["parameters"]}
        return {"name": d["name"], "description": d["description"], "input_schema": input_schema}

    def to_gemini(self) -> GeminiToolSpec:
        """Return the tool in Gemini's expected format."""
        d = self.describe()
        return {
            "type": "function",
            "name": d["name"],
            "description": d["description"],
            "parameters": d["parameters"],
        }

    def run(self, raw_args: object) -> Result[str, str]:
        """Validate the model's arguments, then run the handler.

        ``raw_args`` is ``object`` because it comes from the model and can't be
        trusted until Pydantic has validated it into ``Args``. Returns
        ``Error`` instead of raising, so the message can be sent back to the
        model as the tool result and it can try again.
        """
        try:
            args = self.args_model.model_validate(raw_args)
        except ValidationError as e:
            return Error(f"Invalid arguments for {self.name}: {e}")
        try:
            return Ok(self.handler(args))
        except ValidationError as e:  # a failing tool shouldn't crash the chat
            return Error(f"{self.name} failed: {e}")


# ------------------------------------------------------------ Registry

class ToolRegistry:
    """Holds the available tools and dispatches calls by name."""

    def __init__(self, *tools: RunnableTool) -> None:
        self._tools: Mapping[str, RunnableTool] = {t.name: t for t in tools}

    def anthropic_tools(self) -> list[AnthropicToolSpec]:
        """Return all registered tools in Anthropic's expected format."""
        return [t.to_anthropic() for t in self._tools.values()]

    def gemini_tools(self) -> list[GeminiToolSpec]:
        """Return all registered tools in Gemini's expected format."""
        return [t.to_gemini() for t in self._tools.values()]

    def call(self, name: str, raw_args: object) -> Result[str, str]:
        """Run the named tool, or return ``Error`` if it doesn't exist."""
        tool = self._tools.get(name)
        if tool is None:
            return Error(f"Unknown tool: {name}")
        return tool.run(raw_args)