# Model Setup

## Language model

DeutschFlow connects to a separately managed OpenAI-compatible `llama-server`. For direct local development, the configured URL is `http://localhost:8080`. Set `LLM_BASE_URL` to override the component URL, or clear it and use `LLM_SCHEME`, `LLM_HOST`, and `LLM_PORT`.

The application does not download, convert, quantize, start, or stop the language model.

## Speech dependencies

Install the optional local speech runtime explicitly:

```text
make setup-speech
```

This installs Faster-Whisper 1.x, Silero VAD 6.x, and Piper 1.x from the locked Python environment. Ordinary `make setup` remains lightweight and does not install speech inference packages.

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

The CUDA runtime and driver must be compatible with the installed CTranslate2 build. On Windows, CUDA ASR readiness checks for the CUDA 12 cuBLAS and cuDNN 9 runtime libraries before claiming that the provider is ready. CPU mode is the documented fallback and can also be selected with `docker compose -f docker-compose.yml -f docker-compose.cpu.yml up --build`.

## Silero VAD

`VAD_PROVIDER=silero` uses the model distributed with the installed `silero-vad` package and performs no network request. The fake energy-based provider is available for development and tests:

```env
VAD_PROVIDER=fake
ASR_PROVIDER=fake
```

## Piper German voice

Piper requires a matching `.onnx` model and `.onnx.json` voice configuration. Normal application startup never downloads either file. First review the selected voice model card and its voice-specific license. Then run the explicit helper from the repository root:

```text
make models-download
```

The helper requires explicit confirmation flags, delegates to Piper's official voice downloader, and prints SHA-256 values for both downloaded files. Copy those values into the local environment and verify the configuration:

```env
TTS_PROVIDER=piper
TTS_MODEL_PATH=./models/piper/de_DE-thorsten-high.onnx
TTS_CONFIG_PATH=./models/piper/de_DE-thorsten-high.onnx.json
TTS_MODEL_SHA256=<64 hexadecimal characters>
TTS_CONFIG_SHA256=<64 hexadecimal characters>
TTS_USE_CUDA=false
```

Run `make models-check` before startup. Piper remains unavailable in `/api/v1/readiness` when its package, model, valid JSON configuration, configured checksum, or requested CUDA execution provider is missing. Set `TTS_USE_CUDA=true` only when `onnxruntime.get_available_providers()` includes `CUDAExecutionProvider`; CPU remains the default.

To exercise the downloaded voice outside the normal fake-provider suite:

```text
cd backend
$env:RUN_PIPER_INTEGRATION="1"
uv run --extra speech pytest -m real_model tests/integration/test_piper_real_model.py
```

Generated WAV data is held in memory. The backend discards each sentence buffer after WebSocket delivery, and the browser retains only the latest reply for Replay until a new reply or page teardown. No generated speech file is placed in the database or filesystem.

## Local development port overrides

The Vite development proxy targets `http://127.0.0.1:8000` by default. If another local service owns that port, start the frontend with an explicit target:

```powershell
$env:BACKEND_PROXY_TARGET="http://127.0.0.1:8010"
npm --prefix frontend run dev
```

This setting changes only the local development proxy. Production deployment continues to use same-origin `/api` and WebSocket paths.

## Licenses and integrity

- Faster-Whisper and Silero VAD are MIT-licensed; preserve their notices when distributing them.
- Whisper model weights may have their own model-card terms. Record the exact source, revision, license, and checksum for the selected model.
- Keep model files out of Git. Verify downloaded files against checksums from the selected trusted source before use.
- Piper's engine and each selected voice can have different licenses. Preserve the engine notice and the selected voice model-card terms when distributing them.
