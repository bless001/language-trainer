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
- [ ] Begin Milestone 3: speech input.

Current repository status on 2026-07-14: Milestones 1 and 2 are implemented and verified. The local text tutor, structured model adapter, SQLite persistence, learner settings, sessions, turns, migrations, and their automated tests are present. Speech features begin in Milestone 3.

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

- [ ] Document the WebSocket event ordering, errors, cancellation, timeout, and reconnection behavior.
- [ ] Implement `WS /api/v1/conversation/{session_id}` with JSON control frames and binary audio frames.
- [ ] Implement browser microphone permission and device error handling.
- [ ] Implement AudioWorklet capture and resampling to 16 kHz mono PCM16.
- [ ] Add input-level display and push-to-talk controls.
- [ ] Define and implement the VAD provider interface and Silero adapter.
- [ ] Define and implement the ASR provider interface and Faster-Whisper adapter.
- [ ] Preserve the learner's spoken language and support optional language hints.
- [ ] Implement utterance limits, no-speech handling, final transcript events, and state transitions.
- [ ] Add fake VAD and ASR providers for deterministic tests.
- [ ] Add licensed or synthetic audio fixtures.
- [ ] Test audio conversion, VAD transitions, ASR metadata, timeouts, and WebSocket ordering.
- [ ] Verify push-to-talk and automatic end-of-speech flows.

Milestone 3 completion gate: browser speech produces a displayed transcript and structured text tutor response.

## Milestone 4: Speech output

Goal: the complete speech-in, speech-out loop works locally.

- [ ] Define the TTS provider interface and implement the Piper adapter.
- [ ] Add explicit model download and integrity-verification utilities; do not download during normal startup.
- [ ] Validate configured Piper model and voice configuration files during readiness checks.
- [ ] Select only appropriate German tutor text for synthesis.
- [ ] Split long speech into sentence-sized chunks.
- [ ] Stream or return audio with `audio_start`, binary frames, and `audio_end` ordering.
- [ ] Implement playback as soon as audio is available.
- [ ] Add replay, stop, and speaking-rate controls.
- [ ] Keep generated audio temporary and delete it according to retention settings.
- [ ] Add fake TTS tests and opt-in real-model integration tests.
- [ ] Verify German characters, punctuation, cancellation, and temporary-file cleanup.

Milestone 4 completion gate: German tutor speech plays, stops, replays, and respects the learner's speaking rate.

## Milestone 5: Conversational polish

Goal: the application feels like a usable, resilient, private local language trainer.

- [ ] Implement the five specified learning modes and conversation scenarios.
- [ ] Add automatic turn completion.
- [ ] Implement immediate browser playback stop and backend cancellation for barge-in.
- [ ] Preserve already displayed text when a response is cancelled.
- [ ] Complete stable error-code mapping and nontechnical UI messages.
- [ ] Add correlation IDs and local structured logging with transcript redaction controls.
- [ ] Record ASR, VAD, LLM, TTS, and end-to-end latency metrics.
- [ ] Add a development-only diagnostics panel without sensitive data.
- [ ] Handle microphone, device-change, WebSocket, AudioWorklet, echo, and headphone failure cases.
- [ ] Verify all runtime assets are local and normal startup performs no model downloads.
- [ ] Add offline Playwright coverage and an offline smoke-test command.
- [ ] Test barge-in, recovery, mode behavior, and all major state transitions.

Milestone 5 completion gate: core conversations remain usable through cancellation, recoverable failures, and offline operation.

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
