"""Chat helpers for the multi-model chatbot.

Wraps the Anthropic and Gemini APIs and reports failures as ``Result`` values
(``Ok`` with the reply, ``Error`` with a user-facing Markdown message) rather
than raising, so the UI layer can display either outcome directly.

The package is organised in layers, from lowest to highest:

1. ``constants`` and ``history``: shared settings, and conversion of Gradio
   history to Anthropic messages.
2. ``providers``: one module per provider (``claude``, ``gemini``) with
   complete and streaming chat functions and an error mapper that turns SDK
   exceptions into messages.
3. ``dispatch``: validates the input, picks the provider and delegates.
4. ``display``: unwraps each ``Result`` into plain text for Gradio.

The public API is re-exported here, so callers can import it from
``multi_model_chatbot_with_gradio_ui.lib`` directly.
"""
from multi_model_chatbot_with_gradio_ui.lib.constants import (
    ANTHROPIC_MODEL,
    EMPTY_INPUT,
    GEMINI_MODEL,
    MAX_TOKENS,
    SYSTEM_PROMPT,
)
from multi_model_chatbot_with_gradio_ui.lib.dispatch import (
    chat_with_model,
    chat_with_model_with_stream,
)
from multi_model_chatbot_with_gradio_ui.lib.display import (
    to_display,
    to_display_chat_stream,
    to_display_stream,
)
from multi_model_chatbot_with_gradio_ui.lib.history import (
    ChatContent,
    ChatHistory,
    normalize_history,
)
from multi_model_chatbot_with_gradio_ui.lib.providers import (
    chat_anthropic,
    chat_anthropic_stream,
    chat_gemini,
    chat_gemini_stream,
)

__all__ = [
    "ANTHROPIC_MODEL",
    "EMPTY_INPUT",
    "GEMINI_MODEL",
    "MAX_TOKENS",
    "SYSTEM_PROMPT",
    "ChatContent",
    "ChatHistory",
    "chat_anthropic",
    "chat_anthropic_stream",
    "chat_gemini",
    "chat_gemini_stream",
    "chat_with_model",
    "chat_with_model_with_stream",
    "normalize_history",
    "to_display",
    "to_display_chat_stream",
    "to_display_stream",
]
