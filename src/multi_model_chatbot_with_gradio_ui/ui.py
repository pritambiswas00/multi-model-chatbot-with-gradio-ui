"""User interface for the multi-model chatbot using Gradio."""
from typing import Callable
from collections.abc import Iterator
from gradio import Interface, Textbox, Markdown, Dropdown, Component

from multi_model_chatbot_with_gradio_ui.model import Provider

TITLE = "Multi-Model Chatbot"

def _inputs()->list[Component]:
    """Build fresh input components (Gradio components shouldn't be shared between interfaces)."""
    return [
        Textbox(label="Enter your message", lines=3),
        Dropdown(
            choices=[p.value for p in Provider],
            value=Provider.ANTHROPIC.value,
            label="Select Model"
        )
    ]

def create_input(fn: Callable[[str,str], str]) -> Interface:
    """Create a Gradio interface that shows a complete reply at once.

    Args:
        fn: Callback taking the user's message and returning the reply text
            (rendered as Markdown).

    Returns:
        A configured ``Interface``; call ``launch()`` to serve it.
    """
    return Interface(fn=fn,  inputs=_inputs(), outputs=Markdown(label="Response"), title=TITLE, flagging_mode="never")

def create_input_stream(fn: Callable[[str, str], Iterator[str]]) -> Interface:
    """Create a Gradio interface that updates the reply as it streams in.

    Args:
        fn: Generator callback taking the user's message and yielding the
            reply text accumulated so far (rendered as Markdown).

    Returns:
        A configured ``Interface``; call ``launch()`` to serve it.
    """
    return Interface(
        fn=fn,
        inputs=_inputs(),
        outputs=Markdown(label="Response"),
        title=TITLE,
        flagging_mode="never",
    )