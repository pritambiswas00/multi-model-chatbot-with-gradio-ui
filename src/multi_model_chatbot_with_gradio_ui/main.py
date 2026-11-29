"""Main entry point for the multi-model chatbot with Gradio UI.

``main`` loads the configuration and launches the interface selected by
``UI_MODE``. Run it with ``uv run multi-model-chatbot-with-gradio-ui`` or
``python -m multi_model_chatbot_with_gradio_ui.main``.
"""
import sys
from collections.abc import Iterator
from enum import Enum, auto
from expression import NOTHING, Error, Ok, Option, Result, Some
from gradio import ChatInterface, Interface

from multi_model_chatbot_with_gradio_ui.config import Config, load_config
from multi_model_chatbot_with_gradio_ui.lib import (
    ChatHistory,
    to_display,
    to_display_stream,
)
from multi_model_chatbot_with_gradio_ui.model import initialize_model_client
from multi_model_chatbot_with_gradio_ui.ui import (
    create_chat_interface_stream,
    create_input,
    create_input_stream,
)


class UIMode(Enum):
    """Which interface to launch.

    Selected through the module-level ``UI_MODE`` constant.
    """

    SINGLE = auto()         # one question, full reply at once
    SINGLE_STREAM = auto()  # one question, reply streams in
    CHAT_STREAM = auto()    # multi-turn chat with history, reply streams in


UI_MODE: UIMode = UIMode.CHAT_STREAM


def run_app(config: Config) -> Result[None, str]:
    """Create the model clients and launch the Gradio UI (blocks while serving).

    The interface is chosen by ``UI_MODE``; each mode wraps the matching
    ``to_display*`` helper from ``lib`` in a Gradio callback.

    Args:
        config: Validated application configuration with both API keys.

    Returns:
        ``Ok(None)`` once the server stops, or ``Error`` if it couldn't start
        (for example the port is already in use).
    """
    clients = initialize_model_client(config)
    print("Configuration loaded successfully.")
    interface: Option[ChatInterface|Interface] = NOTHING
    match UI_MODE:
        case UIMode.SINGLE:
            def respond(message: str, provider_name: str) -> str:
                """Return the complete reply for a single question."""
                return to_display(clients, message, provider_name, )

            interface = Some(create_input(respond))

        case UIMode.SINGLE_STREAM:
            def respond_stream(message: str, provider_name: str) -> Iterator[str]:
                """Stream the reply for a single question."""
                yield from to_display_stream(clients, message, provider_name)

            interface = Some(create_input_stream(respond_stream))

        case UIMode.CHAT_STREAM:
            def respond_chat(message: str,history: list[ChatHistory], provider_name: str ) -> Iterator[str]:
                """Stream the reply for a chat turn, given the conversation so far."""
                yield from to_display_stream(clients, message, provider_name, Some(history))

            interface = Some(create_chat_interface_stream(respond_chat))

    try:
        if interface.is_some():
            interface.value.launch()
    except OSError as e:
        return Error(f"Failed to start the server: {e}")
    return Ok(None)


def main() -> Result[None, str]:
    """Load configuration, then launch the app, stopping at the first error.

    Returns:
        ``Ok(None)`` after a clean shutdown, or the first ``Error`` from
        ``load_config`` or ``run_app``.
    """
    return load_config().bind(run_app)


if __name__ == "__main__":
    main().default_with(lambda err: sys.exit(f"Error: {err}"))