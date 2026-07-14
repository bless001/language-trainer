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

