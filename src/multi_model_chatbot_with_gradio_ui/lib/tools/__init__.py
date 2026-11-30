"""Tools for the multi-model chatbot.

Attributes:
    registry: Every tool the models may call, shared by all providers.
"""

from multi_model_chatbot_with_gradio_ui.lib.tools.get_todos import get_todos, todos_tool
from multi_model_chatbot_with_gradio_ui.lib.tools.tool_registry import ToolRegistry

registry = ToolRegistry(todos_tool)

__all__ = [
    "get_todos",
    "registry",
    "todos_tool",
]