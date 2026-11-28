"""Chat helpers for the multi-model chatbot.

Wraps the Anthropic and Gemini APIs and reports failures as ``Result`` values
(``Ok`` with the reply, ``Error`` with a user-facing Markdown message) rather
than raising, so the UI layer can display either outcome directly.
"""
from collections.abc import Iterator

import httpx
from anthropic import (
    Anthropic,
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    RateLimitError,
)
from expression import Error, Ok, Result
from google import genai
from google.genai import errors as genai_errors

from multi_model_chatbot_with_gradio_ui.model import ModelClients, Provider

ANTHROPIC_MODEL = "claude-sonnet-5-5"
GEMINI_MODEL = "gemini-3.8-flash"
MAX_TOKENS = 1024

EMPTY_INPUT = "Please enter a message"


# ---------------------------------------------------------------- Anthropic

def _anthropic_error(e: Exception) -> str:
    """Turn an Anthropic SDK exception into a user-facing message."""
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


def chat_anthropic(client: Anthropic, user_input: str) -> Result[str, str]:
    """Send one message to Claude and return the complete reply."""
    try:
        response = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": user_input}],
        )
    except (APIConnectionError, APIStatusError) as e:
        return Error(_anthropic_error(e))
    return Ok("".join(block.text for block in response.content if block.type == "text"))


def chat_anthropic_stream(client: Anthropic, user_input: str) -> Iterator[Result[str, str]]:
    """Stream Claude's reply, yielding the accumulated text after each delta."""
    try:
        stream = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": user_input}],
            stream=True,
        )
        result = ""
        for event in stream:
            if event.type == "content_block_delta" and event.delta.type == "text_delta":
                result += event.delta.text
                yield Ok(result)
    except (APIConnectionError, APIStatusError) as e:
        yield Error(_anthropic_error(e))


# ------------------------------------------------------------------- Gemini

def _gemini_error(e: Exception) -> str:
    """Turn a Gemini SDK / transport exception into a user-facing message."""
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


def chat_gemini(client: genai.Client, user_input: str) -> Result[str, str]:
    """Send one message to Gemini and return the complete reply."""
    try:
        response = client.interactions.create(model=GEMINI_MODEL, input=user_input)
    except (genai_errors.APIError, httpx.TransportError) as e:
        return Error(_gemini_error(e))
    return Ok(response.output_text or "")


def chat_gemini_stream(client: genai.Client, user_input: str) -> Iterator[Result[str, str]]:
    """Stream Gemini's reply, yielding the accumulated text after each chunk."""
    try:
        result = ""
        for event in client.interactions.create(model=GEMINI_MODEL, input=user_input, stream=True):
            if event.event_type == "step.delta" and event.delta.type == "text":
                result += event.delta.text
                yield Ok(result)
    except (genai_errors.APIError, httpx.TransportError) as e:
        yield Error(_gemini_error(e))


# ----------------------------------------------------------------- Dispatch

def _parse_provider(provider_name: str) -> Result[Provider, str]:
    """Map the dropdown value to a ``Provider``."""
    try:
        return Ok(Provider(provider_name))
    except ValueError:
        return Error(f"**Error:** Unknown model provider `{provider_name}`.")


def chat_with_model(clients: ModelClients, provider_name: str, user_input: str) -> Result[str, str]:
    """Send a message to the selected provider and return the complete reply.

    Returns ``Error`` if the input is blank, the provider is unknown, or the
    API call fails.
    """
    if not user_input.strip():
        return Error(EMPTY_INPUT)

    def send(provider: Provider) -> Result[str, str]:
        match provider:
            case Provider.ANTHROPIC:
                return chat_anthropic(clients.anthropic, user_input)
            case Provider.GEMINI:
                return chat_gemini(clients.gemini, user_input)

    return _parse_provider(provider_name).bind(send)


def chat_with_model_with_stream(
    clients: ModelClients, provider_name: str, user_input: str
) -> Iterator[Result[str, str]]:
    """Stream a reply from the selected provider.

    Yields ``Ok`` with the accumulated reply so far, or a single ``Error`` if
    the input is blank, the provider is unknown, or the API call fails.
    """
    if not user_input.strip():
        yield Error(EMPTY_INPUT)
        return

    try:
        provider = Provider(provider_name)
    except ValueError:
        yield Error(f"**Error:** Unknown model provider `{provider_name}`.")
        return

    match provider:
        case Provider.ANTHROPIC:
            yield from chat_anthropic_stream(clients.anthropic, user_input)
        case Provider.GEMINI:
            yield from chat_gemini_stream(clients.gemini, user_input)


# ------------------------------------------------------------------ Display

def to_display(clients: ModelClients, message: str, provider_name: str) -> str:
    """Get a complete reply (or the error message) as display text."""
    return chat_with_model(clients, provider_name, message).default_with(lambda err: err)


def to_display_stream(clients: ModelClients, message: str, provider_name: str) -> Iterator[str]:
    """Stream the reply (or the error message) as display text."""
    for r in chat_with_model_with_stream(clients, provider_name, message):
        yield r.default_with(lambda err: err)