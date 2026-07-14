# DeutschFlow Local

DeutschFlow Local is a private, speech-first German tutor for English-speaking learners. The application is designed to keep audio, transcripts, learning history, and prompts on the user's own devices and local network.

Milestones 1 through 3 provide a persistent text and speech-input tutor using a React frontend, FastAPI backend, SQLite learner history, local Silero VAD, local Faster-Whisper ASR, and a configurable OpenAI-compatible `llama-server` connection. Speech output follows in Milestone 4.

## Requirements

- Python 3.12
- `uv`
- Node.js 22 or newer
- `npm`
- A local or local-network `llama-server` for real tutor responses

## Local development

1. Copy `.env.example` to `.env` and adjust the LLM connection if needed.
2. Run `make setup`, or run `uv sync --all-groups` in `backend/` and `npm install` in `frontend/`.
3. Run `make setup-speech` when using real microphone inference, then point `ASR_MODEL` to a downloaded local Faster-Whisper model directory.
4. Run `make migrate` to apply database migrations.
5. Run `make dev-backend` and `make dev-frontend` in separate terminals.
6. Open `http://localhost:5173`.

The default direct-development LLM URL is `http://localhost:8080`. From Docker, use `http://host.docker.internal:8080` or another reachable, explicitly configured address.

## Privacy

- No cloud model fallback is implemented.
- No analytics, external fonts, CDNs, or remote frontend assets are used.
- Raw audio storage is disabled by default.
- Browser audio is converted to 16 kHz mono PCM16, kept in memory only, and discarded after transcription.
- Normal runtime does not download model files.
- Learner settings and text conversations are stored only in the configured local SQLite database.

See `README_DEUTSCHFLOW_LOCAL.md` for the complete product specification and `IMPLEMENTATION_PLAN.md` for current progress.
