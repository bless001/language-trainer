# Model Setup

## Language model

DeutschFlow connects to a separately managed OpenAI-compatible `llama-server`. For direct local development, the configured URL is `http://localhost:8080`. Set `LLM_BASE_URL` to override the component URL, or clear it and use `LLM_SCHEME`, `LLM_HOST`, and `LLM_PORT`.

The application does not download, convert, quantize, start, or stop the language model.

## Speech dependencies

Install the optional local speech runtime explicitly:

```text
make setup-speech
```

This installs Faster-Whisper 1.x and Silero VAD 6.x from the locked Python environment. Ordinary `make setup` remains lightweight and does not install speech inference packages.

## Faster-Whisper model

Download or convert a CTranslate2-compatible Faster-Whisper model outside normal application startup. Place it below `models/`, for example:

```text
models/whisper/turbo/
  config.json
  model.bin
  tokenizer.json
  vocabulary.json
```

Then configure its local directory:

```env
OFFLINE_MODE=true
ASR_PROVIDER=faster_whisper
ASR_MODEL=../models/whisper/turbo
ASR_ALLOWED_LANGUAGES=en,de
```

With offline mode enabled, a model name such as `turbo` is not downloaded automatically. Readiness stays unavailable until `ASR_MODEL` points to a local directory. Run `make models-check` to inspect configuration without downloading anything.

GPU example:

```env
ASR_DEVICE=cuda
ASR_COMPUTE_TYPE=float16
```

CPU example:

```env
ASR_DEVICE=cpu
ASR_COMPUTE_TYPE=int8
```

The CUDA runtime and driver must be compatible with the installed CTranslate2 build. CPU mode is the documented fallback and can also be selected with `docker compose -f docker-compose.yml -f docker-compose.cpu.yml up --build`.

## Silero VAD

`VAD_PROVIDER=silero` uses the model distributed with the installed `silero-vad` package and performs no network request. The fake energy-based provider is available for development and tests:

```env
VAD_PROVIDER=fake
ASR_PROVIDER=fake
```

## Licenses and integrity

- Faster-Whisper and Silero VAD are MIT-licensed; preserve their notices when distributing them.
- Whisper model weights may have their own model-card terms. Record the exact source, revision, license, and checksum for the selected model.
- Keep model files out of Git. Verify downloaded files against checksums from the selected trusted source before use.
- Piper and voice-specific license setup remains part of Milestone 4.
