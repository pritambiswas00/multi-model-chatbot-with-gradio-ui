"""Builders for reusable Gradio UI components."""
from gradio import Component, Dropdown, Textbox

from multi_model_chatbot_with_gradio_ui.model import Provider


def provider_dropdown() -> Dropdown:
    """Build a fresh provider dropdown component."""
    return Dropdown(
        choices=[provider.value for provider in Provider],
        value=Provider.ANTHROPIC.value,
        label="Select Model",
    )


def message_inputs() -> list[Component]:
    """Build fresh inputs for a single-turn interface."""
    return [
        Textbox(label="Enter your message", lines=3),
        provider_dropdown(),
    ]
