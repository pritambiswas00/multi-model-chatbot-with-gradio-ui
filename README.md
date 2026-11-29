# Multi-model Chatbot with Gradio UI

A small chatbot with a [Gradio](https://www.gradio.app/) web UI that lets you
pick the model provider per message: Anthropic (Claude) or Google Gemini.

## Contents

- [Requirements](#requirements)
- [Setup](#setup)
- [Run](#run)
- [Using the UI](#using-the-ui)
- [Project layout](#project-layout)
- [Code documentation](#code-documentation)
- [Configuration reference](#configuration-reference)
- [Error handling](#error-handling)

## Requirements

- Python 3.12 or newer
- [`uv`](https://docs.astral.sh/uv/)
- An Anthropic API key and a Gemini API key (both are required at startup)

## Setup

Create a `.env` file in the project root (it is git-ignored):

```dotenv
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=AQ...
```

Keys can also be provided as regular environment variables. Both are validated
on startup: `ANTHROPIC_API_KEY` must start with `sk-ant` and `GEMINI_API_KEY`
must start with `AQ`.

Install dependencies:

```sh
uv sync
```

## Run

```sh
uv run multi-model-chatbot-with-gradio-ui
```

The app starts a local Gradio server and prints its URL (by default
<http://127.0.0.1:7860>).

## Using the UI

Choose the provider in the **Select Model** dropdown (Anthropic is the
default). Which interface is shown is controlled by `UI_MODE` in
[main.py](src/multi_model_chatbot_with_gradio_ui/main.py):

| `UIMode` | Interface | Reply |
| --- | --- | --- |
| `SINGLE` | One question, one answer | Shown all at once |
| `SINGLE_STREAM` | One question, one answer | Streams in as it is generated |
| `CHAT_STREAM` (default) | Multi-turn chat | Streams in; the provider is chosen in a "Model" accordion |

Notes:

- Conversation history is sent to Anthropic in chat mode. Gemini requests
  currently send only the latest message.
- The model names, token limit and system prompt are constants in
  [lib/constants.py](src/multi_model_chatbot_with_gradio_ui/lib/constants.py)
  (`ANTHROPIC_MODEL`, `GEMINI_MODEL`, `MAX_TOKENS`, `SYSTEM_PROMPT`).

## Project layout

All code lives in [src/multi_model_chatbot_with_gradio_ui/](src/multi_model_chatbot_with_gradio_ui):

```text
src/multi_model_chatbot_with_gradio_ui/
├── __init__.py
├── main.py              # entry point, UIMode, app startup
├── config.py            # Config and load_config()
├── model.py             # Provider enum, ModelClients, client creation
├── ui/                  # Gradio components and interface factories
│   ├── __init__.py      # public interface factories
│   ├── components.py    # provider dropdown and message inputs
│   ├── interfaces.py    # single-turn interfaces
│   └── chat.py          # multi-turn chat interface
└── lib/                 # chat logic (public API re-exported from lib/__init__.py)
    ├── __init__.py
    ├── constants.py     # model ids, MAX_TOKENS, SYSTEM_PROMPT, EMPTY_INPUT
    ├── history.py       # ChatHistory types, normalize_history()
    ├── dispatch.py      # chat_with_model*, provider selection
    ├── display.py       # to_display* helpers (Result -> text)
    └── providers/
        ├── __init__.py
        ├── claude.py    # Anthropic calls and error mapping
        └── gemini.py    # Gemini calls and error mapping
```

| Module | Responsibility |
| --- | --- |
| [main.py](src/multi_model_chatbot_with_gradio_ui/main.py) | Entry point. Defines `UIMode`, loads the config, builds the selected interface and launches it. |
| [config.py](src/multi_model_chatbot_with_gradio_ui/config.py) | `Config` (pydantic settings) and `load_config()`; reads and validates the API keys. |
| [model.py](src/multi_model_chatbot_with_gradio_ui/model.py) | `Provider` enum and `ModelClients`; creates the Anthropic and Gemini clients. |
| [ui/](src/multi_model_chatbot_with_gradio_ui/ui) | Gradio component builders and interface factories, re-exported from the package. |
| [ui/components.py](src/multi_model_chatbot_with_gradio_ui/ui/components.py) | Provider dropdown and single-turn message input builders. |
| [ui/interfaces.py](src/multi_model_chatbot_with_gradio_ui/ui/interfaces.py) | `create_input` and `create_input_stream` for single-turn interfaces. |
| [ui/chat.py](src/multi_model_chatbot_with_gradio_ui/ui/chat.py) | `create_chat_interface_stream` for multi-turn chat. |
| [lib/constants.py](src/multi_model_chatbot_with_gradio_ui/lib/constants.py) | Model ids, token limit, system prompt and the blank-input message. |
| [lib/history.py](src/multi_model_chatbot_with_gradio_ui/lib/history.py) | Gradio history types and conversion to Anthropic messages. |
| [lib/providers/claude.py](src/multi_model_chatbot_with_gradio_ui/lib/providers/claude.py) | Complete and streaming Claude calls; maps Anthropic exceptions to messages. |
| [lib/providers/gemini.py](src/multi_model_chatbot_with_gradio_ui/lib/providers/gemini.py) | Complete and streaming Gemini calls; maps Gemini and transport exceptions to messages. |
| [lib/dispatch.py](src/multi_model_chatbot_with_gradio_ui/lib/dispatch.py) | Validates input, resolves the provider and delegates to it. |
| [lib/display.py](src/multi_model_chatbot_with_gradio_ui/lib/display.py) | `to_display*` helpers that turn a `Result` into text for Gradio. |

Callers import the public API from `multi_model_chatbot_with_gradio_ui.lib`
(re-exported in [lib/\_\_init\_\_.py](src/multi_model_chatbot_with_gradio_ui/lib/__init__.py)),
so the internal split can change without touching `main.py` or the UI package.

Data flow: `main()` → `load_config()` → `run_app()` → `initialize_model_client()`
→ Gradio callback → `to_display*` → `chat_with_model*` → provider function.

### Key types and functions

| Name | Module | Description |
| --- | --- | --- |
| `Config` / `load_config()` | `config.py` | Pydantic settings holding the two API keys (as `SecretStr`); `load_config` returns `Result[Config, str]`. |
| `Provider` | `model.py` | Enum of selectable providers (`ANTHROPIC`, `GEMINI`); its values populate the dropdown. |
| `ModelClients` / `initialize_model_client()` | `model.py` | Frozen dataclass with one SDK client per provider, and the function that builds it. |
| `chat_anthropic()` / `chat_anthropic_stream()` | `lib/providers/claude.py` | Complete and streaming Claude calls; accept history. |
| `chat_gemini()` / `chat_gemini_stream()` | `lib/providers/gemini.py` | Complete and streaming Gemini calls; the latest message only. |
| `chat_with_model()` / `chat_with_model_with_stream()` | `lib/dispatch.py` | Validate input, resolve the provider and dispatch. Return `Result` / `Iterator[Result]`. |
| `normalize_history()` | `lib/history.py` | Converts Gradio chat history to Anthropic message params. |
| `to_display()`, `to_display_stream()`, `to_display_chat_stream()` | `lib/display.py` | Unwrap results into plain text for Gradio callbacks. |
| `create_input()`, `create_input_stream()`, `create_chat_interface_stream()` | `ui/` | Build the Gradio interfaces for each `UIMode`. |

### Extending

To add a provider:

1. Add a member to `Provider` and a client to `ModelClients` in `model.py`,
   and create it in `initialize_model_client()`.
2. Add its API key to `Config` in `config.py`.
3. Add a module under `lib/providers/` with `chat_<provider>` and
   `chat_<provider>_stream` functions and an error mapper, export them from
   `lib/providers/__init__.py`, and handle the new `Provider` case in
   `chat_with_model()` and `chat_with_model_with_stream()` in `lib/dispatch.py`.
4. Add the model id to `lib/constants.py`.

The dropdown in `ui/components.py` is built from `Provider`, so it needs no change.

## Code documentation

Every module, class and function has a docstring in
[Google style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings)
(`Args`, `Returns`, `Yields`, `Raises`). Module docstrings describe the role of
the file; docstrings of functions that return a `Result` state which `Ok` and
`Error` outcomes they produce. Keep docstrings in sync when changing behaviour.
You can read them with `uv run python -m pydoc multi_model_chatbot_with_gradio_ui.lib`.

## Configuration reference

| Variable | Required | Format | Purpose |
| --- | --- | --- | --- |
| `ANTHROPIC_API_KEY` | Yes | Starts with `sk-ant` | Authenticates requests to Anthropic |
| `GEMINI_API_KEY` | Yes | Starts with `AQ` | Authenticates requests to Gemini |

Unrelated variables in `.env` are ignored.

## Error handling

Expected failures are returned as values, not raised. Functions return a
`Result` from the [`expression`](https://github.com/cognitedata/Expression)
library: `Ok(value)` on success or `Error(message)` with a human-readable
message on failure.

### Startup

[main.py](src/multi_model_chatbot_with_gradio_ui/main.py) chains the startup
steps with `load_config().bind(run_app)`, so the first failure stops the chain.

| Step | Failure | Result |
| --- | --- | --- |
| `load_config` | `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` missing or malformed (pydantic `ValidationError`) | `Error("Invalid configuration: ...")` |
| `run_app` | Server cannot start, e.g. port in use (`OSError`) | `Error("Failed to start the server: ...")` |

When run as a script, an error is printed as `Error: <message>` and the process
exits with a non-zero status.

### Chat requests

[lib/providers/](src/multi_model_chatbot_with_gradio_ui/lib/providers) catches provider SDK
exceptions and converts them into `Error` messages, for both the streaming and
non-streaming paths:

| Situation | Message shown |
| --- | --- |
| Blank input | `Please enter a message` (no API call is made) |
| Unknown provider name | Unknown model provider |
| Anthropic `AuthenticationError` | Invalid API key; check `ANTHROPIC_API_KEY` in `.env` |
| Anthropic `RateLimitError` | Rate limit hit; wait a moment and try again |
| Anthropic `APIConnectionError` | Couldn't reach the Anthropic API; check your connection |
| Other Anthropic `APIStatusError` | `Error <status code>: <API message>` |
| Gemini HTTP 429 | Rate limit hit; wait a moment and try again |
| Gemini HTTP 400/401/403 mentioning the API key | Invalid API key; check `GEMINI_API_KEY` in `.env` |
| Other Gemini `APIError` | `Error <code>: <API message>` |
| Gemini transport failure (`httpx.TransportError`) | Couldn't reach the Gemini API; check your connection |

`to_display` and `to_display_stream` unwrap each `Result` into plain text, so
the UI shows either the reply or the error message in the same response box.
In streaming mode, an error that occurs mid-stream replaces the partial reply
with the error message.

Errors not listed above (programming errors, unexpected exceptions) are not
caught and surface normally.