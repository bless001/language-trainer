# Model Setup

## Language model

DeutschFlow connects to a separately managed OpenAI-compatible `llama-server`. For direct local development, the default URL is `http://localhost:8080`. Configure `LLM_BASE_URL` to override the component URL, or clear it and use `LLM_SCHEME`, `LLM_HOST`, and `LLM_PORT`.

The application does not download, convert, quantize, start, or stop the language model.

## Speech models

Faster-Whisper, Silero VAD, and Piper setup will be completed in Milestones 3 and 4. Model verification never downloads files without explicit user action.

