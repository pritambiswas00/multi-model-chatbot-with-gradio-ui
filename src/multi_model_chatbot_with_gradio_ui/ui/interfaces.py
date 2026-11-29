"""Factories for single-turn Gradio interfaces."""
from collections.abc import Callable, Iterator

from gradio import Interface, Markdown

from multi_model_chatbot_with_gradio_ui.ui.components import message_inputs

TITLE = "Multi-Model Chatbot"


def create_input(fn: Callable[[str, str], str]) -> Interface:
    """Create an interface that shows a complete reply at once.

    Args:
        fn: Callback taking the user's message and returning the reply text
            (rendered as Markdown).

    Returns:
        A configured ``Interface``; call ``launch()`` to serve it.
    """
    return Interface(
        fn=fn,
        inputs=message_inputs(),
        outputs=Markdown(label="Response"),
        title=TITLE,
        flagging_mode="never",
    )


def create_input_stream(fn: Callable[[str, str], Iterator[str]]) -> Interface:
    """Create an interface that streams the reply as it is generated.

    Args:
        fn: Generator callback taking the user's message and yielding the
            reply text accumulated so far (rendered as Markdown).

    Returns:
        A configured ``Interface``; call ``launch()`` to serve it.
    """
    return Interface(
        fn=fn,
        inputs=message_inputs(),
        outputs=Markdown(label="Response"),
        title=TITLE,
        flagging_mode="never",
    )
