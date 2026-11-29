"""Validate user input, pick the selected provider and delegate to it."""
from typing import Iterator

from expression import Error, Ok, Option, Result

from multi_model_chatbot_with_gradio_ui.lib.constants import EMPTY_INPUT
from multi_model_chatbot_with_gradio_ui.lib.history import ChatHistory
from multi_model_chatbot_with_gradio_ui.lib.providers import (
    chat_anthropic,
    chat_anthropic_stream,
    chat_gemini,
    chat_gemini_stream,
)
from multi_model_chatbot_with_gradio_ui.model import ModelClients, Provider


def _parse_provider(provider_name: str) -> Result[Provider, str]:
    """Map the dropdown value to a ``Provider``.

    Returns:
        ``Ok(Provider)``, or ``Error`` naming the unknown provider.
    """
    try:
        return Ok(Provider(provider_name))
    except ValueError:
        return Error(f"**Error:** Unknown model provider `{provider_name}`.")


def chat_with_model(clients: ModelClients, provider_name: str, user_input: str, history: Option[list[ChatHistory]]) -> Result[str, str]:
    """Send a message to the selected provider and return the complete reply.

    Args:
        clients: Configured clients for all providers.
        provider_name: The dropdown value, e.g. ``"anthropic"`` or ``"gemini"``.
        user_input: The new user message.
        history: Previous turns; used by Anthropic only.

    Returns:
        ``Ok`` with the reply, or ``Error`` if the input is blank, the
        provider is unknown, or the API call fails.
    """
    if not user_input.strip():
        return Error(EMPTY_INPUT)
    past: list[ChatHistory] = []
    if history.is_some():
        past = history.value

    def send(provider: Provider) -> Result[str, str]:
        """Call the chat function for the resolved provider."""
        match provider:
            case Provider.ANTHROPIC:
                return chat_anthropic(clients.anthropic, user_input, past)
            case Provider.GEMINI:
                return chat_gemini(clients.gemini, user_input)

    return _parse_provider(provider_name).bind(send)


def chat_with_model_with_stream(
    clients: ModelClients, provider_name: str, user_input: str, history: Option[list[ChatHistory]]
) -> Iterator[Result[str, str]]:
    """Stream a reply from the selected provider.

    Args:
        clients: Configured clients for all providers.
        provider_name: The dropdown value, e.g. ``"anthropic"`` or ``"gemini"``.
        user_input: The new user message.
        history: Previous turns; used by Anthropic only.

    Yields:
        ``Ok`` with the accumulated reply so far, or a single ``Error`` if the
        input is blank, the provider is unknown, or the API call fails.
    """
    if not user_input.strip():
        yield Error(EMPTY_INPUT)
        return
    past: list[ChatHistory] = []
    if history.is_some():
        past = history.value

    try:
        provider = Provider(provider_name)
    except ValueError:
        yield Error(f"**Error:** Unknown model provider `{provider_name}`.")
        return

    match provider:
        case Provider.ANTHROPIC:
            yield from chat_anthropic_stream(clients.anthropic, user_input, past)
        case Provider.GEMINI:
            yield from chat_gemini_stream(clients.gemini, user_input)
