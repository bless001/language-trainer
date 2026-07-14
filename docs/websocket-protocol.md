# Speech WebSocket Protocol

DeutschFlow streams microphone input over `WS /api/v1/conversation/{session_id}`. The session must first be created with `POST /api/v1/sessions`. Control messages are JSON text frames; microphone data is little-endian signed 16-bit mono PCM in binary frames. Raw audio remains in memory and is discarded after transcription.

## Connection and event ordering

After accepting a valid session, the server sends `state: idle`. A normal push-to-talk turn is:

```text
server  state(idle)
client  update_session (optional)
client  start_utterance
server  state(listening)
client  binary PCM frames
client  end_utterance
server  state(transcribing)
server  transcript_final
server  state(thinking)
server  tutor_response
server  state(idle)
```

With automatic end-of-speech, the client omits `end_utterance`; the server advances when VAD has observed the configured minimum speech followed by the configured silence. Only one utterance or response may be active on a connection.

## Client events

`start_utterance` must declare exactly 16 kHz, one channel, and `pcm_s16le`. `language_hint` may be `en`, `de`, or `null`; it constrains recognition but never requests translation.

```json
{"type":"start_utterance","sample_rate":16000,"channels":1,"format":"pcm_s16le","language_hint":null}
```

Binary PCM frames follow. `end_utterance` explicitly finishes push-to-talk:

```json
{"type":"end_utterance"}
```

Session options apply to subsequent tutor generation:

```json
{"type":"update_session","mode":"conversation","scenario":"doctor","cefr_level":"B1"}
```

`cancel_response` cancels active transcription or tutor generation and produces `state: cancelled`, then `state: idle`:

```json
{"type":"cancel_response"}
```

## Server events

State values implemented in Milestone 3 are `idle`, `listening`, `transcribing`, `thinking`, `cancelled`, and `error`. The protocol reserves `synthesizing` and `speaking` for Milestone 4.

```json
{"type":"transcript_final","text":"Wie kann ich einen Termin machen?","language":"de","language_probability":0.98}
```

`transcript_final` always precedes the matching tutor response. `turn_id` identifies the persisted tutor turn.

```json
{"type":"tutor_response","turn_id":"uuid","payload":{"spoken_reply":"...","german":"..."}}
```

Errors are preceded by `state: error` and followed by `state: idle`, so the connection can normally be reused:

```json
{"type":"error","code":"NO_SPEECH_DETECTED","message":"I could not understand the audio. Please try again.","recoverable":true}
```

Current speech error codes are `INVALID_EVENT`, `AUDIO_FORMAT_UNSUPPORTED`, `RESPONSE_IN_PROGRESS`, `UTTERANCE_TOO_LONG`, `NO_SPEECH_DETECTED`, and `ASR_FAILED`.

## Limits and timeouts

- `VAD_MAX_UTTERANCE_SECONDS` limits buffered audio; exceeding it returns `UTTERANCE_TOO_LONG` and discards the buffer.
- `AUDIO_IDLE_TIMEOUT_SECONDS` limits the pause between binary frames while listening. A timeout returns `NO_SPEECH_DETECTED`.
- `ASR_TIMEOUT_SECONDS` bounds transcription. A timeout returns `ASR_FAILED`.
- Audio sent before `start_utterance`, odd-length PCM frames, or unsupported start metadata returns `AUDIO_FORMAT_UNSUPPORTED`.

## Disconnects and reconnection

The server never resumes a partial audio buffer. On an unexpected disconnect, the browser stops the microphone, preserves already displayed text, and shows a retry message. Reconnection creates a new WebSocket for the same persisted session and starts a new utterance. Clients must not replay binary frames automatically because that could duplicate a learner turn.

The server closes an unknown session with WebSocket code `4404`. Normal client completion uses code `1000`.
