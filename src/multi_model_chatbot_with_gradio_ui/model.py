"""Model client setup for the multi-model chatbot.

Defines the supported providers and creates one SDK client per provider.
"""
from dataclasses import dataclass
from enum import Enum
from anthropic import Anthropic
from google import genai
from multi_model_chatbot_with_gradio_ui.config import Config

class Provider(Enum):
    """The model providers the user can choose from in the UI.

    The enum values are what the provider dropdown displays and passes to the
    chat callbacks.
    """
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"

@dataclass(frozen=True)
class ModelClients:
    """One configured client per provider.

    Attributes:
        anthropic: Client used for Claude models.
        gemini: Client used for Gemini models.
    """
    anthropic: Anthropic
    gemini: genai.Client

def initialize_model_client(config: Config) -> ModelClients:
    """Create the Anthropic and Gemini clients.

    Args:
        config: Application configuration providing both API keys.

    Returns:
        ``ModelClients`` holding both clients. Keys are not validated here;
        an invalid key fails on the first request to that provider.
    """
    clients = ModelClients(
        anthropic=Anthropic(api_key=config.anthropic_api_key.get_secret_value()),
        gemini=genai.Client(api_key=config.gemini_api_key.get_secret_value())
    )
    print("Anthropic and Gemini clients initialized successfully.")
    return clients
