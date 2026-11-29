"""Unwrap chat ``Result`` values into plain text for Gradio callbacks."""
from typing import Iterator

from expression import NOTHING, Option, Some
from multi_model_chatbot_with_gradio_ui.lib.dispatch import (
    chat_with_model,
    chat_with_model_with_stream,
)
from multi_model_chatbot_with_gradio_ui.lib.history import ChatHistory, normalize_history
from multi_model_chatbot_with_gradio_ui.model import ModelClients


def to_display(clients: ModelClients, message: str, provider_name: str, history: Option[list[ChatHistory]] = NOTHING) -> str:
    """Get a complete reply (or the error message) as display text.

    Args:
        clients: Configured clients for all providers.
        message: The user's message.
        provider_name: The dropdown value selecting the provider.
        history: Optional previous turns.

    Returns:
        The reply text, or the error message if the request failed.
    """
    return chat_with_model(clients, provider_name, message, history).default_with(lambda err: err)


def to_display_stream(clients: ModelClients, message: str, provider_name: str, history: Option[list[ChatHistory]] = NOTHING) -> Iterator[str]:
    """Stream the reply (or the error message) as display text.

    Args:
        clients: Configured clients for all providers.
        message: The user's message.
        provider_name: The dropdown value selecting the provider.
        history: Optional previous turns.

    Yields:
        The reply accumulated so far; on failure, the error message, which
        replaces any partial reply.
    """
    for r in chat_with_model_with_stream(clients, provider_name, message, history):
        yield r.default_with(lambda err: err)

def to_display_chat_stream(clients: ModelClients, message: str, raw_history: list[ChatHistory], provider_name: str)-> Iterator[str]:
    """Stream a reply for ``ChatInterface``, including the conversation history.

    Args:
        clients: Configured clients for all providers.
        message: The user's new message.
        raw_history: History as provided by Gradio; normalised before use.
        provider_name: The dropdown value selecting the provider.

    Yields:
        The reply accumulated so far, or the error message on failure.
    """
    history = normalize_history(raw_history)
    for r in chat_with_model_with_stream(clients, provider_name, message, Some(history)):
        yield r.default_with(lambda err: err)
