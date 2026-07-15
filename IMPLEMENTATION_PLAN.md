# DeutschFlow Local Implementation Plan

This tracker is derived from `README_DEUTSCHFLOW_LOCAL.md`. Update task markers as work is completed, and do not mark a milestone complete until its verification gate passes.

Status key:

- `[x]` Completed
- `[ ]` Pending
- `[-]` In progress
- `[!]` Blocked or awaiting a decision

## Current status

- [x] Read and review the product specification.
- [x] Audit the current repository state.
- [x] Convert the specification into an ordered implementation plan.
- [x] Confirm the repository layout, package managers, LLM development URL, and speech-inference targets.
- [x] Implement Milestone 1: repository and text vertical slice.
- [x] Implement Milestone 2: persistence and learner settings.
- [x] Implement Milestone 3: speech input.
- [x] Implement Milestone 4: speech output.
- [x] Implement Milestone 5: conversational polish.

Current repository status on 2026-07-14: Milestones 1 through 5 are implemented and verified. Milestone 6 learning memory is next.

## Decisions before implementation

- [x] Use this repository root as the `deutschflow-local` root; do not create a nested project directory.
- [x] Use `uv` with `uv.lock` for Python and `npm` with `package-lock.json` for the frontend.
- [x] Use `http://localhost:8080` as the direct local-development `llama-server` URL when integration testing starts. Keep it environment-configurable and use an appropriate host address such as `host.docker.internal` from Docker.
- [x] Support both GPU and CPU speech inference from the first implementation, selected through configuration.

## Milestone 1: Repository and text vertical slice

Goal: a learner can type a request and receive a validated, structured German-learning response from the configured local `llama-server`.

### Foundation

- [x] Create the repository structure for `backend/`, `frontend/`, `docs/`, `models/`, and `scripts/`.
- [x] Add `.gitignore`, `.env.example`, `Makefile`, Docker Compose files, and top-level project documentation.
- [x] Scaffold the Python 3.12 FastAPI backend with strict linting and type checking.
- [x] Scaffold the React, TypeScript, and Vite frontend with strict TypeScript settings.
- [x] Ensure the backend and frontend can each start independently.

### Backend vertical slice

- [x] Implement typed Pydantic settings and actionable configuration validation.
- [x] Implement `/api/v1/health` and `/api/v1/readiness`.
- [x] Define stable provider interfaces, beginning with the tutor/LLM interface.
- [x] Implement the configurable OpenAI-compatible `llama-server` adapter.
- [x] Apply base-URL precedence, optional authentication, HTTP/HTTPS, timeouts, and SSL verification rules.
- [x] Map connectivity failures to `LLM_UNAVAILABLE` without cloud fallback.
- [x] Add the German tutor system prompt and strict structured-response schema.
- [x] Validate every model response, attempt one local repair, then use a safe fallback.
- [x] Implement the shared conversation orchestrator.
- [x] Implement `POST /api/v1/tutor/respond` through that orchestrator.

### Frontend vertical slice

- [x] Build the main page shell and local/privacy status.
- [x] Add text input, conversation state, transcript, and structured tutor-response rendering.
- [x] Display clear loading, unavailable, validation, and recoverable error states.
- [x] Keep all frontend assets local with no CDN dependency.

### Tests and gate

- [x] Add unit tests for settings, URL construction, prompt construction, response validation/repair, context trimming, and error mapping.
- [x] Add backend integration tests using a fake tutor provider.
- [x] Add frontend tests for the text-only interaction and response sections.
- [x] Run formatting, linting, type checking, and tests successfully.
- [x] Verify the text-only flow against a configured local `llama-server`.
- [x] Keep fake-provider development usable when the real server is unavailable.

Milestone 1 completion gate: **Passed on 2026-07-14.** The typed text flow works end to end and all planned Milestone 1 checks pass.

### Milestone 1 execution record

Completed and verified:

- Python and frontend dependency lockfiles were generated with `uv` and `npm`.
- Backend formatting, Ruff linting, and strict mypy checks pass.
- All 18 backend unit/integration tests pass.
- Frontend ESLint, strict TypeScript checks, production build, and both UI tests pass.
- Backend and frontend start independently.
- The frontend development proxy successfully completed a structured fake-provider tutor request.
- `http://localhost:8080` passed readiness and returned a validated structured response through the real backend adapter.
- Base and CPU Docker Compose configurations parse successfully.

Incomplete or deferred:

- No Milestone 1 feature remains incomplete.
- A manual in-app visual browser pass was not completed because the browser blocked retrying its local connection-error page; automated UI tests, the production build, and direct HTTP/proxy checks passed.
- The currently hosted server reports a Qwen3 Coder GGUF rather than the product specification's default Qwen3 Instruct model. Protocol integration is verified, but the external server should host the intended tutor model before product-quality evaluation.
- Persistence, speech input/output, conversational polish, and learning memory remain pending in Milestones 2-6.

## Milestone 2: Persistence and learner settings

Goal: text conversations and preferences survive an application restart.

- [x] Add async SQLite, SQLAlchemy 2, and Alembic.
- [x] Create learner-profile, conversation-session, conversation-turn, mistake-pattern, and vocabulary models.
- [x] Add an initial migration and migration tests.
- [x] Implement repositories and transaction boundaries.
- [x] Seed one local learner profile with the specified defaults.
- [x] Implement session and turn REST endpoints.
- [x] Implement settings read/update endpoints with validation.
- [x] Add settings UI for CEFR level, correction intensity, speaking rate, and related preferences.
- [x] Persist text turns and structured tutor payloads without raw audio.
- [x] Add repository, API, and UI persistence tests.
- [x] Verify settings and conversations survive a restart.

Milestone 2 completion gate: **Passed on 2026-07-14.** Persistence and learner settings work end to end and migrations are reproducible.

### Milestone 2 execution record

Completed and verified:

- Added async SQLite access with SQLAlchemy 2 repositories and transaction boundaries.
- Added Alembic startup migration handling plus reproducible upgrade/downgrade coverage.
- Added all five specified persistence models and a seeded single-user learner profile.
- Added validated settings, session, and turn endpoints.
- Added persistent CEFR level, correction intensity, speaking rate, and learner-profile UI controls.
- Text requests now create sessions, persist learner/tutor turns, and store validated display payloads without raw audio.
- Saved correction preferences and up to ten recent database turns are included in tutor prompts.
- Docker now persists the SQLite data directory across container restarts.
- Backend formatting, linting, strict typing, and all 22 tests pass.
- Frontend linting, strict typing, all 3 UI tests, and the production build pass.
- Base and CPU Docker Compose configurations parse successfully.
- A process-level restart retained settings, the session, and both conversation turns.

Incomplete or deferred:

- No Milestone 2 feature remains incomplete.
- Speech input, speech output, conversational polish, and learning memory remain pending in Milestones 3-6.
- The upstream FastAPI test client emits a deprecation warning about its current HTTP test transport; it does not affect runtime or test results.

## Milestone 3: Speech input

Goal: a learner can speak English or German and receive a text tutor response.

- [x] Document the WebSocket event ordering, errors, cancellation, timeout, and reconnection behavior.
- [x] Implement `WS /api/v1/conversation/{session_id}` with JSON control frames and binary audio frames.
- [x] Implement browser microphone permission and device error handling.
- [x] Implement AudioWorklet capture and resampling to 16 kHz mono PCM16.
- [x] Add input-level display and push-to-talk controls.
- [x] Define and implement the VAD provider interface and Silero adapter.
- [x] Define and implement the ASR provider interface and Faster-Whisper adapter.
- [x] Preserve the learner's spoken language and support optional language hints.
- [x] Implement utterance limits, no-speech handling, final transcript events, and state transitions.
- [x] Add fake VAD and ASR providers for deterministic tests.
- [x] Add licensed or synthetic audio fixtures.
- [x] Test audio conversion, VAD transitions, ASR metadata, timeouts, and WebSocket ordering.
- [x] Verify push-to-talk and automatic end-of-speech flows.

Milestone 3 completion gate: **Passed on 2026-07-14.** Browser speech produces a displayed transcript and structured text tutor response through the shared persisted conversation service.

### Milestone 3 execution record

Completed and verified:

- Added the documented JSON-control/binary-PCM WebSocket protocol with explicit ordering, timeout, cancellation, error, and reconnection behavior.
- Added in-memory utterance buffering, configurable speech/silence thresholds, automatic end-of-speech, push-to-talk completion, maximum duration, and idle/ASR timeouts.
- Added stable VAD and ASR interfaces, deterministic fake providers, a package-local Silero adapter, and an offline-safe lazy Faster-Whisper adapter.
- Faster-Whisper supports `cuda`, `cpu`, or `auto` devices through configuration and never downloads a model during normal startup.
- Added 16 kHz mono PCM16 AudioWorklet capture, a chunk-safe resampler, input-level display, language hints, microphone permission/device errors, cancellation, and reconnect-on-retry behavior.
- Speech turns preserve detected input language and ASR latency in SQLite while raw audio remains unpersisted.
- Added synthetic sine/silence fixtures and coverage for PCM conversion, VAD transitions, metadata, no-speech, utterance limits, timeouts, cancellation, event ordering, push-to-talk, automatic completion, and rendered speech responses.
- Backend formatting, linting, strict typing, and all 31 tests pass.
- Frontend linting, strict typing, all 7 tests, and the production build pass; the AudioWorklet is emitted as a separate local compiled asset.
- Base and CPU Docker Compose configurations parse successfully, and the backend image installs the locked optional speech runtime.
- A local in-app browser render verified the speech controls, language selector, level meter, privacy text, responsive layout, and an error-free console.

Incomplete or deferred:

- No Milestone 3 implementation item remains incomplete.
- A live microphone plus real Faster-Whisper quality/latency trial remains environment validation: it requires a downloaded local model directory and browser microphone permission. Deterministic browser and server integration flows passed without storing or transmitting real audio.
- Barge-in polish and learning memory remain pending in Milestones 5-6.
- The upstream FastAPI test client still emits its non-failing HTTP transport deprecation warning.

## Milestone 4: Speech output

Goal: the complete speech-in, speech-out loop works locally.

- [x] Define the TTS provider interface and implement the Piper adapter.
- [x] Add explicit model download and integrity-verification utilities; do not download during normal startup.
- [x] Validate configured Piper model and voice configuration files during readiness checks.
- [x] Select only appropriate German tutor text for synthesis.
- [x] Split long speech into sentence-sized chunks.
- [x] Stream or return audio with `audio_start`, binary frames, and `audio_end` ordering.
- [x] Implement playback as soon as audio is available.
- [x] Add replay, stop, and speaking-rate controls.
- [x] Keep generated audio temporary and delete it according to retention settings.
- [x] Add fake TTS tests and opt-in real-model integration tests.
- [x] Verify German characters, punctuation, cancellation, and temporary-file cleanup.

Milestone 4 completion gate: **Passed on 2026-07-14.** German tutor audio plays sentence by sentence, stops, replays from memory, and uses the learner's configured speaking rate.

### Milestone 4 execution record

Completed and verified:

- Added a stable TTS interface, deterministic in-memory fake provider, and lazy local Piper adapter with configurable CPU/CUDA execution.
- Added an explicit Piper voice downloader that requires voice-license confirmation, plus model/config JSON and optional SHA-256 integrity checks. Normal startup never downloads a voice.
- Readiness now reports missing Piper dependencies, voice files, invalid JSON, and checksum mismatches.
- Only the German spoken reply and optional follow-up are selected; English explanations and translations are excluded. German punctuation and characters such as `ä`, `ö`, `ü`, and `ß` remain intact.
- Tutor speech is split into sentence-sized WAV chunks and sent in atomic `audio_start` → binary frame(s) → `audio_end` groups.
- The browser starts each available sentence immediately, queues later sentences, retains only the latest reply in memory for Replay, and revokes playback object URLs on Stop, replacement, or teardown.
- Stop cancels pending backend synthesis. The learner's persisted 0.6×–1.4× speaking rate is sent with every speech turn.
- Added fake TTS unit/integration coverage and an opt-in real-Piper test gated by `RUN_PIPER_INTEGRATION=1`.
- Backend formatting, linting, strict typing, and all 38 default tests pass; the opt-in real-model test is skipped when no downloaded voice is configured.
- Frontend linting, strict typing, all 9 tests, and the production build pass.
- Base and CPU Docker Compose configurations parse successfully.
- A local in-app browser render verified the speech-output controls, saved rate, privacy text, layout, and an error-free console.

Incomplete or deferred:

- No Milestone 4 implementation item remains incomplete.
- A real Piper voice quality/latency trial remains environment validation because the licensed voice model has not been downloaded into this workspace. The explicit download/check command and opt-in integration test are documented.
- A live microphone-to-real-ASR-to-real-Piper hardware loop remains a manual environment check requiring local model files and browser microphone permission.
- Immediate barge-in while the learner begins a new utterance is scheduled for Milestone 5; Milestone 4 Stop cancellation is implemented.
- The upstream FastAPI test client still emits its non-failing HTTP transport deprecation warning.

## Milestone 5: Conversational polish

Goal: the application feels like a usable, resilient, private local language trainer.

- [x] Implement the five specified learning modes and conversation scenarios.
- [x] Add automatic turn completion.
- [x] Implement immediate browser playback stop and backend cancellation for barge-in.
- [x] Preserve already displayed text when a response is cancelled.
- [x] Complete stable error-code mapping and nontechnical UI messages.
- [x] Add correlation IDs and local structured logging with transcript redaction controls.
- [x] Record ASR, VAD, LLM, TTS, and end-to-end latency metrics.
- [x] Add a development-only diagnostics panel without sensitive data.
- [x] Handle microphone, device-change, WebSocket, AudioWorklet, echo, and headphone failure cases.
- [x] Verify all runtime assets are local and normal startup performs no model downloads.
- [x] Add offline Playwright coverage and an offline smoke-test command.
- [x] Test barge-in, recovery, mode behavior, and all major state transitions.

Milestone 5 completion gate: **Passed on 2026-07-14.** Core conversations remain usable through cancellation, recoverable failures, and offline operation.

### Milestone 5 execution record

Completed and verified:

- Added mode-specific tutor guidance for all five learning modes and nine selectable everyday conversation scenarios.
- Added same-socket barge-in: browser playback stops immediately, the backend response is cancelled, the new utterance begins, and already displayed text remains visible.
- Completed automatic VAD turn completion, recoverable error mapping, device-change handling, WebSocket and AudioWorklet recovery, and practical echo/headphone guidance.
- Added correlation IDs, local JSON logging without transcript content, persisted latency fields, per-turn diagnostics events, and a development-only diagnostics endpoint and panel without secrets.
- Added an offline smoke command that blocks non-loopback sockets and verifies readiness, session, tutor, and local built-asset flows.
- Added Playwright coverage for fully local page loading and a recoverable text fallback when the local backend is unavailable.
- Backend formatting, Ruff linting, strict mypy checks, and all 47 default tests pass; the opt-in real-Piper test remains skipped without a local voice.
- Frontend ESLint, strict TypeScript checks, all 13 component tests, both Playwright offline tests, and the production build pass.
- Base and CPU Docker Compose configurations parse successfully.
- A local in-app browser pass verified the Milestone 5 layout, all nine scenarios, non-sensitive diagnostics, and an error-free console.

Incomplete or deferred:

- No Milestone 5 implementation item remains incomplete.
- Real microphone, Faster-Whisper, Piper, GPU/CPU timing, acoustic echo, and physical headphone behavior remain environment validation requiring the corresponding local models, devices, and browser microphone permission.
- The real `llama-server` endpoint remains configurable at `http://localhost:8080`; deterministic fake-provider and offline flows were used for the Milestone 5 completion gate.
- The upstream FastAPI test client still emits its non-failing HTTP transport deprecation warning.

## Milestone 6: Learning memory

Goal: the tutor adapts gradually using transparent, deterministic local memory.

- [ ] Extract recurring high-value mistake patterns from validated turns.
- [ ] Save useful vocabulary with source-turn traceability.
- [ ] Implement deterministic relevance selection without a vector database.
- [ ] Limit prompt context to the learner profile, current mode/scenario, 10 recent turns, 5 relevant mistakes, and the current transcript.
- [ ] Add a history page for conversations, mistakes, and vocabulary.
- [ ] Make stored memory inspectable and editable or removable by the learner.
- [ ] Add tests for extraction, deduplication, relevance, context limits, and deletion.
- [ ] Verify memory improves prompts without exposing unrelated history.

Milestone 6 completion gate: relevant learner history is stored, visible, bounded, and used deterministically.

## Final MVP verification

- [ ] Verify every item in the README Definition of Done.
- [ ] Run all unit, integration, and end-to-end tests.
- [ ] Run linting, formatting checks, and strict Python/TypeScript type checks.
- [ ] Test GPU and documented CPU fallback configurations as available.
- [ ] Verify clear guidance for missing models and unavailable `llama-server`.
- [ ] Run the application with internet access disabled.
- [ ] Confirm no cloud APIs, external analytics, CDNs, or automatic log uploads are used.
- [ ] Confirm raw audio is disabled by default and retention behavior is correct.
- [ ] Review selected model and voice licenses and preserve required notices.
- [ ] Update architecture, protocol, model setup, prompt design, and main README documentation.

## Working rules for status maintenance

1. Change a task to `[-]` when active work begins.
2. Change it to `[x]` only after its test or verification succeeds.
3. Use `[!]` for an actual blocker and record the blocker directly below the task.
4. Keep no more than one milestone active at a time unless parallel work is explicitly coordinated.
5. Update this file whenever implementation decisions or scope change.
6. Keep the application runnable at every milestone boundary.
7. Do not advance to a later milestone while the current milestone's completion gate is failing.
