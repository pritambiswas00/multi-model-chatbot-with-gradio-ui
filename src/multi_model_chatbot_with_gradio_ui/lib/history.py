"""Gradio chat history types and their conversion to Anthropic messages."""
from typing import Iterable, Literal, TypedDict

from anthropic.types import MessageParam


class ChatContent(TypedDict):
    """Content of one Gradio chat message.

    Attributes:
        text: The message text.
        type: Kind of content; only ``"text"`` is used, ``"file"`` and
            ``"component"`` content is ignored.
    """
    text: str
    type: Literal["text"]
class ChatHistory(TypedDict):
    """One entry of the history Gradio passes to a chat callback ("messages" format).

    Attributes:
        role: Who wrote the message.
        content: The message content.
        metadata: Gradio metadata; unused.
        options: Gradio options; unused.
    """
    role: Literal["user", "assistant"]
    content: ChatContent
    metadata: None
    options: None  

def _content_to_text(content: ChatContent) -> str:
    """Extract plain text from a Gradio message's content.

    Args:
        content: The content of one history entry.

    Returns:
        The text if ``content`` is of type ``"text"``, otherwise an empty
        string (files and components are dropped).
    """
    print(content, "Content")
    match content:
        case { "type": "text" }:
            print(content, "Content")
            return content.get("text", "")
        case _:
            return ""
def normalize_history(raw_history: list[ChatHistory]) -> Iterable[MessageParam]:
    """Convert Gradio chat history into Anthropic ``MessageParam`` items.

    Only entries in the "messages" format (``role`` of ``user``/``assistant``
    plus ``content``) are kept. Extra keys such as ``metadata`` are dropped and
    turns with blank text are skipped, because the Anthropic API rejects both.

    Args:
        raw_history: History as provided by Gradio's ``ChatInterface``.

    Returns:
        The cleaned messages, in their original order. Every kept turn is
        currently emitted with role ``user``, regardless of the original role.
    """
    print(raw_history, "Raw History")
    messages: Iterable[MessageParam] = []
    for item in raw_history:
        match item:
            case { "role": "user" | "assistant", "content": content }:
                text = _content_to_text(content)
                if text.strip():
                    messages.append({"role": "user", "content": [{"type": "text", "text": text}]})
            case _:
                pass
    return messages  
