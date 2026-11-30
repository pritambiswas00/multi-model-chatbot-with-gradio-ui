"""Helpers shared by the providers when running model-requested tools."""
from expression import Error, Ok, Result


def tool_output(result: Result[str, str]) -> tuple[str, bool]:
    """Unpack a tool ``Result`` into the text to send back and an error flag.

    Errors are sent to the model as the tool result so it can correct itself.
    """
    match result:
        case Ok(text):
            return text, False
        case Error(message):
            return message, True
