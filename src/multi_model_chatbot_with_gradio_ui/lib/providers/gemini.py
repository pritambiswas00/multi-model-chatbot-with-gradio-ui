"""Google Gemini chat calls and error mapping."""
import json
from dataclasses import dataclass, field
from typing import Iterator

import httpx
from expression import Error, Ok, Result
from google import genai
from google.genai import errors as genai_errors
from google.genai.interactions import FunctionCallStep, FunctionResultStepParam, InteractionSSEEvent, StepParam

from multi_model_chatbot_with_gradio_ui.lib.constants import (
    GEMINI_MODEL,
    MAX_TOOL_ROUNDS,
    TOOL_LOOP_EXCEEDED,
)
from multi_model_chatbot_with_gradio_ui.lib.providers.tool_calls import tool_output
from multi_model_chatbot_with_gradio_ui.lib.tools import registry


def _gemini_error(e: Exception) -> str:
    """Turn a Gemini SDK or transport exception into a user-facing Markdown message.

    Args:
        e: A ``genai_errors.APIError`` or ``httpx.TransportError``.

    Returns:
        A message for rate limits (429), invalid API keys (400/401/403 that
        mention the key), other API errors, and connection failures.

    Raises:
        Exception: Re-raises ``e`` if it is not one of the handled types.
    """
    match e:
        case genai_errors.APIError() if e.code == 429:
            return "**Error:** Gemini rate limit hit. Wait a moment and try again."
        case genai_errors.APIError() if e.code in (400, 401, 403) and "API key" in str(e.message):
            return "**Error:** Invalid Gemini API key. Check `GEMINI_API_KEY` in your `.env`."
        case genai_errors.APIError():
            return f"**Error {e.code}:** {e.message}"
        case httpx.TransportError():
            return "**Error:** Couldn't reach the Gemini API. Check your internet connection."
        case _:
            raise e


@dataclass
class _PendingCall:
    """A function call being assembled from stream events."""

    id: str
    name: str
    arguments: dict[str, object]
    argument_chunks: list[str] = field(default_factory=list)

    def parsed_arguments(self) -> object:
        """Arguments streamed as JSON text if there were any, else those from the start event."""
        if self.argument_chunks:
            return json.loads("".join(self.argument_chunks))
        return self.arguments


def _function_result(call_id: str, name: str, arguments: object) -> FunctionResultStepParam:
    """Run the requested tool and wrap its output as a ``function_result`` step."""
    text, is_error = tool_output(registry.call(name, arguments))
    return {"type": "function_result", "call_id": call_id, "name": name, "result": text, "is_error": is_error}


def _open_stream(
    client: genai.Client, next_input: str | list[StepParam], previous_id: str | None
) -> Iterator[InteractionSSEEvent]:
    """Start a streamed interaction, continuing ``previous_id`` when there is one."""
    if previous_id is None:
        return client.interactions.create(
            model=GEMINI_MODEL, input=next_input, tools=registry.gemini_tools(), stream=True
        )
    return client.interactions.create(
        model=GEMINI_MODEL,
        input=next_input,
        previous_interaction_id=previous_id,
        tools=registry.gemini_tools(),
        stream=True,
    )


def chat_gemini(client: genai.Client, user_input: str) -> Result[str, str]:
    """Send one message to Gemini and return the complete reply.

    Only ``user_input`` is sent; Gemini does not receive chat history. Tools
    requested by the model are run and their results sent back until it
    answers with text, up to ``MAX_TOOL_ROUNDS`` round trips.

    Args:
        client: Configured Gemini client.
        user_input: The user message.

    Returns:
        ``Ok`` with the reply text (empty string if none), or ``Error`` with a
        user-facing message on API or transport failures, or if the tool loop
        does not finish.
    """
    try:
        interaction = client.interactions.create(
            model=GEMINI_MODEL, input=user_input, tools=registry.gemini_tools()
        )
        for _ in range(MAX_TOOL_ROUNDS):
            calls = [step for step in interaction.steps or [] if isinstance(step, FunctionCallStep)]
            if not calls:
                return Ok(interaction.output_text or "")
            interaction = client.interactions.create(
                model=GEMINI_MODEL,
                input=[_function_result(c.id, c.name, c.arguments) for c in calls],
                previous_interaction_id=interaction.id,
                tools=registry.gemini_tools(),
            )
        if not any(isinstance(step, FunctionCallStep) for step in interaction.steps or []):
            return Ok(interaction.output_text or "")
    except (genai_errors.APIError, httpx.TransportError) as e:
        return Error(_gemini_error(e))
    return Error(TOOL_LOOP_EXCEEDED)


def chat_gemini_stream(client: genai.Client, user_input: str) -> Iterator[Result[str, str]]:
    """Stream Gemini's reply.

    Only ``user_input`` is sent; Gemini does not receive chat history. Tools
    requested by the model are run between streamed segments; the text keeps
    accumulating across them.

    Args:
        client: Configured Gemini client.
        user_input: The user message.

    Yields:
        ``Ok`` with the accumulated reply text after each text delta, or a
        single final ``Error`` if the request fails (including mid-stream) or
        the tool loop does not finish.
    """
    result = ""
    interaction_id: str | None = None
    next_input: str | list[StepParam] = user_input
    try:
        for _ in range(MAX_TOOL_ROUNDS + 1):
            calls: dict[int, _PendingCall] = {}
            for event in _open_stream(client, next_input, interaction_id):
                match event.event_type:
                    case "interaction.created" | "interaction.completed":
                        interaction_id = event.interaction.id
                    case "step.start" if isinstance(event.step, FunctionCallStep):
                        calls[event.index] = _PendingCall(
                            event.step.id, event.step.name, event.step.arguments
                        )
                    case "step.delta" if event.delta.type == "text":
                        result += event.delta.text
                        yield Ok(result)
                    case "step.delta" if event.delta.type == "arguments_delta" and event.index in calls:
                        calls[event.index].argument_chunks.append(event.delta.arguments or "")
            if not calls:
                return
            next_input = [
                _function_result(c.id, c.name, c.parsed_arguments()) for c in calls.values()
            ]
            result += "\n\n" if result else ""
    except (genai_errors.APIError, httpx.TransportError) as e:
        yield Error(_gemini_error(e))
        return
    yield Error(TOOL_LOOP_EXCEEDED)
