"""Google Gemini chat calls and error mapping."""
from typing import Iterator

import httpx
from expression import Error, Ok, Result
from google import genai
from google.genai import errors as genai_errors

from multi_model_chatbot_with_gradio_ui.lib.constants import GEMINI_MODEL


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


def chat_gemini(client: genai.Client, user_input: str) -> Result[str, str]:
    """Send one message to Gemini and return the complete reply.

    Only ``user_input`` is sent; Gemini does not receive chat history.

    Args:
        client: Configured Gemini client.
        user_input: The user message.

    Returns:
        ``Ok`` with the reply text (empty string if none), or ``Error`` with a
        user-facing message on API or transport failures.
    """
    try:
        response = client.interactions.create(model=GEMINI_MODEL, input=user_input)
    except (genai_errors.APIError, httpx.TransportError) as e:
        return Error(_gemini_error(e))
    return Ok(response.output_text or "")


def chat_gemini_stream(client: genai.Client, user_input: str) -> Iterator[Result[str, str]]:
    """Stream Gemini's reply.

    Only ``user_input`` is sent; Gemini does not receive chat history.

    Args:
        client: Configured Gemini client.
        user_input: The user message.

    Yields:
        ``Ok`` with the accumulated reply text after each text delta, or a
        single final ``Error`` if the request fails (including mid-stream).
    """
    try:
        result = ""
        for event in client.interactions.create(model=GEMINI_MODEL, input=user_input, stream=True):
            if event.event_type == "step.delta" and event.delta.type == "text":
                result += event.delta.text
                yield Ok(result)
    except (genai_errors.APIError, httpx.TransportError) as e:
        yield Error(_gemini_error(e))
