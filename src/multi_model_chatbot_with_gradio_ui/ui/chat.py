"""Factories for multi-turn Gradio chat interfaces."""
from collections.abc import Callable, Iterator

from gradio import ChatInterface

from multi_model_chatbot_with_gradio_ui.lib.history import ChatHistory
from multi_model_chatbot_with_gradio_ui.ui.components import provider_dropdown
from multi_model_chatbot_with_gradio_ui.ui.interfaces import TITLE


def create_chat_interface_stream(
    fn: Callable[[str, list[ChatHistory], str], Iterator[str]],
) -> ChatInterface:
    """Create a multi-turn chat interface that streams replies.

    Gradio calls ``fn(message, history, *additional_inputs)``, so the provider
    dropdown is passed as an additional input and arrives as the third
    argument.

    Args:
        fn: Generator taking ``(message, history, provider_name)`` and
            yielding the reply text accumulated so far.
    """
    return ChatInterface(
        fn=fn,
        additional_inputs=[provider_dropdown()],
        additional_inputs_accordion="Model",
        title=TITLE,
        flagging_mode="never",
    )
