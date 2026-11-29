"""Constants shared by the chat helpers.

Attributes:
    ANTHROPIC_MODEL: Model id sent to Anthropic.
    GEMINI_MODEL: Model id sent to Gemini.
    MAX_TOKENS: Maximum tokens in an Anthropic reply.
    SYSTEM_PROMPT: System prompt intended for the assistant.
    EMPTY_INPUT: Message returned when the user's input is blank.
"""

ANTHROPIC_MODEL = "claude-sonnet-5-5"
GEMINI_MODEL = "gemini-4-carbon"
MAX_TOKENS = 1024
SYSTEM_PROMPT = "You are a helpful assistant."
EMPTY_INPUT = "Please enter a message"
