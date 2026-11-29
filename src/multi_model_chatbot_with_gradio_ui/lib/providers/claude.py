"""Anthropic (Claude) chat calls and error mapping."""
from typing import Iterable, Iterator

from anthropic import (
    Anthropic,
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    RateLimitError,
)
from anthropic.types import MessageParam
from expression import Error, Ok, Result

from multi_model_chatbot_with_gradio_ui.lib.history import ChatHistory
from multi_model_chatbot_with_gradio_ui.lib.constants import ANTHROPIC_MODEL, MAX_TOKENS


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
        match turn["role"]:
            case "user":
                updated_history.append({"role": "user", "content": turn["content"].get("text", "")})
            case "assistant":
                updated_history.append({"role": "assistant", "content": turn["content"].get("text", "")})
            case _:
                pass
        
    return [*updated_history, {"role": "user", "content": user_input}]


def chat_anthropic(client: Anthropic, user_input: str, history: list[ChatHistory]) -> Result[str, str]:
    """Send one message to Claude and return the complete reply.

    Args:
        client: Configured Anthropic client.
        user_input: The new user message.
        history: Previous turns to send before ``user_input``.

    Returns:
        ``Ok`` with the concatenated text blocks of the reply, or ``Error``
        with a user-facing message on connection or API status failures.
    """
    try:
        response = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=MAX_TOKENS,
            messages=_anthropic_messages(history, user_input),
        )
    except (APIConnectionError, APIStatusError) as e:
        return Error(_anthropic_error(e))
    return Ok("".join(block.text for block in response.content if block.type == "text"))


def chat_anthropic_stream(client: Anthropic, user_input: str, history: list[ChatHistory]) -> Iterator[Result[str, str]]:
    """Stream Claude's reply.

    Args:
        client: Configured Anthropic client.
        user_input: The new user message.
        history: Previous turns to send before ``user_input``.

    Yields:
        ``Ok`` with the accumulated reply text after each text delta, or a
        single final ``Error`` if the request fails (including mid-stream).
    """
    try:
        print("History:", history)
        stream = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=MAX_TOKENS,
            messages=_anthropic_messages(history, user_input),
            stream=True,
            system="You are a helpful assistant."
        )
        result = ""
        for event in stream:
            if event.type == "content_block_delta" and event.delta.type == "text_delta":
                result += event.delta.text
                yield Ok(result)
    except (APIConnectionError, APIStatusError) as e:
        yield Error(_anthropic_error(e))
