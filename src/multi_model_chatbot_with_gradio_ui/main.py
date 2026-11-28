"""Main entry point for the multi-model chatbot with Gradio UI."""
import sys
from collections.abc import Iterator

from expression import Error, Ok, Result

from multi_model_chatbot_with_gradio_ui.config import Config, load_config
from multi_model_chatbot_with_gradio_ui.lib import to_display, to_display_stream
from multi_model_chatbot_with_gradio_ui.model import initialize_model_client
from multi_model_chatbot_with_gradio_ui.ui import create_input, create_input_stream

STREAMING = True
"""``True`` streams the reply as it is generated, ``False`` shows it at once."""


def run_app(config: Config) -> Result[None, str]:
    """Create the model clients and launch the Gradio UI (blocks while serving).

    Returns:
        ``Ok(None)`` once the server stops, or ``Error`` if it couldn't start
        (for example the port is already in use).
    """
    clients = initialize_model_client(config)
    print("Configuration loaded successfully.")

    if STREAMING:
        def respond_stream(message: str, provider_name: str) -> Iterator[str]:
            yield from to_display_stream(clients, message, provider_name)

        interface = create_input_stream(respond_stream)
    else:
        def respond(message: str, provider_name: str) -> str:
            return to_display(clients, message, provider_name)

        interface = create_input(respond)

    try:
        interface.launch()
    except OSError as e:
        return Error(f"Failed to start the server: {e}")
    return Ok(None)


def main() -> Result[None, str]:
    """Load configuration, then launch the app, stopping at the first error."""
    return load_config().bind(run_app)


if __name__ == "__main__":
    main().default_with(lambda err: sys.exit(f"Error: {err}"))