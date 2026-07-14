# Architecture

DeutschFlow Local uses a modular monolith: a React browser client communicates with a FastAPI backend. Provider interfaces isolate local LLM, ASR, VAD, and TTS implementations from the conversation orchestrator.

Milestone 1 implements only the text path:

```text
React text input -> FastAPI /api/v1/tutor/respond
                 -> ConversationOrchestrator
                 -> TutorModel provider
                 -> configured llama-server
                 -> validated TutorResponse
```

The `llama-server` is an external, user-managed local-network dependency. DeutschFlow never starts, downloads, or manages it and never falls back to a cloud provider.

Milestone 2 adds an async SQLAlchemy repository layer backed by SQLite. Alembic owns schema migrations. The application seeds one local learner profile, persists session exchanges transactionally, and sends only the ten most recent relevant turns to the tutor model.
