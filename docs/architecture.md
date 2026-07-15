# Architecture

DeutschFlow Local uses a modular monolith: a React browser client communicates with a FastAPI backend. Provider interfaces isolate local LLM, ASR, VAD, and TTS implementations from the conversation orchestrator.

The text path is:

```text
React text input -> FastAPI /api/v1/tutor/respond
                 -> ConversationOrchestrator
                 -> TutorModel provider
                 -> configured llama-server
                 -> validated TutorResponse
```

The `llama-server` is an external, user-managed local-network dependency. DeutschFlow never starts, downloads, or manages it and never falls back to a cloud provider.

Milestone 2 adds an async SQLAlchemy repository layer backed by SQLite. Alembic owns schema migrations. The application seeds one local learner profile, persists session exchanges transactionally, and sends only the ten most recent relevant turns to the tutor model.

Milestone 3 adds a binary speech path while reusing the same conversation service and persistence boundary:

```text
Microphone -> AudioWorklet -> 16 kHz mono PCM16 -> WebSocket
           -> VadProvider (Silero or fake) -> AsrProvider (Faster-Whisper or fake)
           -> final transcript -> ConversationService -> tutor response
```

Faster-Whisper loads lazily on the first utterance and uses `local_files_only` in offline mode. Silero loads from its installed local package. Provider readiness reports missing dependencies or model files; it never triggers a download. CPU and CUDA ASR execution use the same provider interface and are selected through environment settings.

Milestone 4 extends that path with sentence-framed local speech output:

```text
validated TutorResponse -> German TTS text selection -> sentence chunks
                        -> TtsProvider (Piper or fake) -> in-memory WAV
                        -> WebSocket audio frames -> browser playback queue
```

Piper loads a configured local voice lazily and supports CPU or CUDA through `TTS_USE_CUDA`. Its model and JSON configuration are checked during readiness; optional SHA-256 values make integrity checks reproducible. The backend writes no generated audio files. The browser plays each sentence as soon as it arrives and keeps only the latest reply in memory for replay.

Milestone 5 makes the shared speech connection resilient. A new utterance can interrupt tutor generation or playback, cancel the backend task, and begin listening without reconnecting. Displayed text is preserved through cancellation and recoverable microphone, audio-worklet, device, WebSocket, ASR, and TTS failures. Automatic VAD completion and the same state machine serve all five learning modes; conversation mode adds nine bounded everyday scenarios to the persisted prompt context.

## Local observability and offline operation

HTTP requests and WebSocket connections receive correlation IDs. Backend logs are JSON when `STRUCTURED_LOGGING=true` and include severity, component, correlation ID, event, and numeric latency fields. Transcript and raw-audio content is not logged; `LOG_TRANSCRIPTS` remains disabled by default so any future transcript logging must be an explicit local choice.

Each speech turn records audio duration, VAD detection, ASR, LLM completion, first TTS audio, total TTS, and end-to-end latency. The development-only `/api/v1/diagnostics` endpoint reports configured providers, models, execution targets, sample rate, and offline mode without credentials. The production environment returns 404 for that endpoint, and the frontend diagnostics panel is included only in development builds.

Normal startup performs no model downloads. All browser assets are built locally, provider readiness checks only local files and configured local endpoints, and offline mode prevents model fetches. The offline smoke test blocks non-loopback sockets while exercising readiness, sessions, tutor responses, and built-asset checks. Playwright separately verifies that the built user interface remains usable without external requests and preserves its text fallback when the local backend is unavailable.
