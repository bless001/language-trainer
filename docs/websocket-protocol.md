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
server  state(synthesizing)
server  state(speaking)
server  audio_start
server  binary WAV frames
server  audio_end
server  diagnostics
server  state(idle)
```

With automatic end-of-speech, the client omits `end_utterance`; the server advances when VAD has observed the configured minimum speech followed by the configured silence. Only one utterance or response may be active on a connection. If `start_utterance` arrives while a response is active, the server cancels that response, emits `state: cancelled`, and immediately starts the new listening turn on the same connection. The browser stops its current playback before sending that event and preserves text already displayed.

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
{"type":"update_session","mode":"conversation","scenario":"doctor","cefr_level":"B1","speaking_rate":0.92}
```

`cancel_response` cancels active transcription, tutor generation, or TTS delivery and produces `state: cancelled`, then `state: idle`. Starting a new utterance while a response is active performs the same cancellation but proceeds directly to `state: listening` for barge-in:

```json
{"type":"cancel_response"}
```

## Server events

State values are `idle`, `listening`, `transcribing`, `thinking`, `synthesizing`, `speaking`, `cancelled`, and `error`.

```json
{"type":"transcript_final","text":"Wie kann ich einen Termin machen?","language":"de","language_probability":0.98}
```

`transcript_final` always precedes the matching tutor response. `turn_id` identifies the persisted tutor turn.

```json
{"type":"tutor_response","turn_id":"uuid","payload":{"spoken_reply":"...","german":"..."}}
```

Only German `spoken_reply` and an optional German follow-up question are selected for speech. English explanations, labels, URLs, and example translations are never sent to TTS. The selected text is split at sentence punctuation. Each synthesized sentence is framed independently so playback can start before later sentences finish:

```json
{"type":"audio_start","content_type":"audio/wav","sample_rate":22050,"chunk_index":0,"is_last":false}
```

One or more binary WAV frames follow, then:

```json
{"type":"audio_end","chunk_index":0}
```

Clients must concatenate only the binary frames between the matching `audio_start` and `audio_end`. `chunk_index` is zero-based and `is_last` identifies the final sentence. The browser may cache the latest completed reply in memory for Replay, but must revoke object URLs and clear queued audio on Stop, a new reply, or teardown.

After the last audio chunk, the server reports turn timing without transcript content:

```json
{"type":"diagnostics","sample_rate":16000,"last_language":"de","correlation_id":"uuid","latencies":{"audio_duration_ms":1840,"vad_end_detection_ms":122,"asr_latency_ms":410,"llm_first_token_ms":730,"llm_total_latency_ms":730,"tts_first_audio_ms":210,"tts_total_latency_ms":455,"end_to_end_latency_ms":1960}}
```

The current non-streaming LLM adapter cannot observe an earlier token boundary, so `llm_first_token_ms` equals `llm_total_latency_ms`. These fields are local operational measurements and are not uploaded.

Errors are preceded by `state: error` and followed by `state: idle`, so the connection can normally be reused:

```json
{"type":"error","code":"NO_SPEECH_DETECTED","message":"I could not understand the audio. Please try again.","recoverable":true,"correlation_id":"uuid"}
```

Current speech error codes are `INVALID_EVENT`, `AUDIO_FORMAT_UNSUPPORTED`, `RESPONSE_IN_PROGRESS`, `UTTERANCE_TOO_LONG`, `NO_SPEECH_DETECTED`, `ASR_FAILED`, and `TTS_FAILED`.

The correlation ID connects a UI error to local structured logs without including learner transcript or audio data. HTTP clients receive the same identifier in `X-Correlation-ID`; unsafe or oversized client-supplied identifiers are replaced.

## Limits and timeouts

- `VAD_MAX_UTTERANCE_SECONDS` limits buffered audio; exceeding it returns `UTTERANCE_TOO_LONG` and discards the buffer.
- `AUDIO_IDLE_TIMEOUT_SECONDS` limits the pause between binary frames while listening. A timeout returns `NO_SPEECH_DETECTED`.
- `ASR_TIMEOUT_SECONDS` bounds transcription. A timeout returns `ASR_FAILED`.
- `TTS_TIMEOUT_SECONDS` bounds each synthesized sentence. A timeout returns `TTS_FAILED` while preserving the displayed tutor text.
- Audio sent before `start_utterance`, odd-length PCM frames, or unsupported start metadata returns `AUDIO_FORMAT_UNSUPPORTED`.

## Disconnects and reconnection

The server never resumes a partial audio buffer. On an unexpected disconnect, the browser stops the microphone, preserves already displayed text, and shows a retry message. Reconnection creates a new WebSocket for the same persisted session and starts a new utterance. Clients must not replay binary frames automatically because that could duplicate a learner turn.

The server closes an unknown session with WebSocket code `4404`. Normal client completion uses code `1000`.
