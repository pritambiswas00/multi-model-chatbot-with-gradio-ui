"""Anthropic (Claude) chat calls and error mapping."""
from typing import Iterable, Iterator

from anthropic import (
    Anthropic,
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    RateLimitError,
)
from anthropic.types import Message, MessageParam, ToolResultBlockParam
from expression import Error, Ok, Result

from multi_model_chatbot_with_gradio_ui.lib.history import ChatHistory, content_to_text
from multi_model_chatbot_with_gradio_ui.lib.constants import (
    ANTHROPIC_MODEL,
    MAX_TOKENS,
    MAX_TOOL_ROUNDS,
    TOOL_LOOP_EXCEEDED,
)
from multi_model_chatbot_with_gradio_ui.lib.providers.tool_calls import tool_output
from multi_model_chatbot_with_gradio_ui.lib.tools import registry


def _anthropic_error(e: Exception) -> str:
    """Turn an Anthropic SDK exception into a user-facing Markdown message.

    Args:
        e: An exception raised by the Anthropic SDK.

    Returns:
        A message for authentication, rate-limit, connection and other HTTP
        status errors.

    Raises:
        Exception: Re-raises ``e`` if it is not one of the handled types.
    """
    match e:
        case AuthenticationError():
            return "**Error:** Invalid Anthropic API key. Check `ANTHROPIC_API_KEY` in your `.env`."
        case RateLimitError():
            return "**Error:** Anthropic rate limit hit. Wait a moment and try again."
        case APIConnectionError():
            return "**Error:** Couldn't reach the Anthropic API. Check your internet connection."
        case APIStatusError():
            return f"**Error {e.status_code}:** {e.message}"
        case _:
            raise e
def _anthropic_messages(history: list[ChatHistory], user_input: str) -> Iterable[MessageParam]:
    """Build the Anthropic ``messages`` list: past turns, then the new message.

    Args:
        history: Previous turns, already normalised.
        user_input: The new user message.
    """
    updated_history: Iterable[MessageParam] = []
    for turn in history:
        text = content_to_text(turn["content"])
        if not text.strip():
            continue
        match turn["role"]:
            case "user":
                updated_history.append({"role": "user", "content": text})
            case "assistant":
                updated_history.append({"role": "assistant", "content": text})
            case _:
                pass
        
    return [*updated_history, {"role": "user", "content": user_input}]


def _tool_results(message: Message) -> list[ToolResultBlockParam]:
    """Run every tool the model requested in ``message``.

    Args:
        message: A reply whose ``stop_reason`` is ``"tool_use"``.

    Returns:
        One ``tool_result`` block per ``tool_use`` block, in order.
    """
    results: list[ToolResultBlockParam] = []
    for block in message.content:
        if block.type == "tool_use":
            text, is_error = tool_output(registry.call(block.name, block.input))
            results.append(
                {"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": is_error}
            )
    return results


def _text_of(message: Message) -> str:
    """Concatenate the text blocks of ``message``."""
    return "".join(block.text for block in message.content if block.type == "text")


def chat_anthropic(client: Anthropic, user_input: str, history: list[ChatHistory]) -> Result[str, str]:
    """Send one message to Claude and return the complete reply.

    Tools requested by the model are run and their results sent back until it
    answers with text, up to ``MAX_TOOL_ROUNDS`` round trips.

    Args:
        client: Configured Anthropic client.
        user_input: The new user message.
        history: Previous turns to send before ``user_input``.

    Returns:
        ``Ok`` with the concatenated text blocks of the final reply, or
        ``Error`` with a user-facing message on connection or API status
        failures, or if the tool loop does not finish.
    """
    messages = list(_anthropic_messages(history, user_input))
    try:
        for _ in range(MAX_TOOL_ROUNDS + 1):
            response = client.messages.create(
                model=ANTHROPIC_MODEL,
                max_tokens=MAX_TOKENS,
                messages=messages,
                tools=registry.anthropic_tools(),
            )
            if response.stop_reason != "tool_use":
                return Ok(_text_of(response))
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": _tool_results(response)})
    except (APIConnectionError, APIStatusError) as e:
        return Error(_anthropic_error(e))
    return Error(TOOL_LOOP_EXCEEDED)


def chat_anthropic_stream(client: Anthropic, user_input: str, history: list[ChatHistory]) -> Iterator[Result[str, str]]:
    """Stream Claude's reply.

    Tools requested by the model are run between streamed segments; the text
    keeps accumulating across them.

    Args:
        client: Configured Anthropic client.
        user_input: The new user message.
        history: Previous turns to send before ``user_input``.

    Yields:
        ``Ok`` with the accumulated reply text after each text delta, or a
        single final ``Error`` if the request fails (including mid-stream) or
        the tool loop does not finish.
    """
    messages = list(_anthropic_messages(history, user_input))
    result = ""
    try:
        for _ in range(MAX_TOOL_ROUNDS + 1):
            with client.messages.stream(
                model=ANTHROPIC_MODEL,
                max_tokens=MAX_TOKENS,
                messages=messages,
                system="You are a helpful assistant.",
                tools=registry.anthropic_tools(),
            ) as stream:
                for text in stream.text_stream:
                    result += text
                    yield Ok(result)
                final = stream.get_final_message()
            if final.stop_reason != "tool_use":
                return
            result += "\n\n" if result else ""
            messages.append({"role": "assistant", "content": final.content})
            messages.append({"role": "user", "content": _tool_results(final)})
    except (APIConnectionError, APIStatusError) as e:
        yield Error(_anthropic_error(e))
        return
    yield Error(TOOL_LOOP_EXCEEDED)
