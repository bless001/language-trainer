import asyncio
import json
import logging
from dataclasses import dataclass
from time import perf_counter
from typing import Any, cast
from uuid import uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import DeutschFlowError
from app.core.logging import (
    bind_correlation_id,
    current_correlation_id,
    reset_correlation_id,
)
from app.db.session import SessionFactory
from app.domain.tutor_response import TutorLevel, TutorMode, TutorRequest
from app.providers.asr.base import AsrProvider
from app.providers.tts.base import TtsProvider
from app.providers.vad.base import VadProvider
from app.repositories.conversation import ConversationRepository
from app.schemas.speech import (
    AudioEndEvent,
    AudioStartEvent,
    DiagnosticsEvent,
    ErrorEvent,
    LatencyMetrics,
    StartUtterance,
    StateEvent,
    TranscriptFinalEvent,
    TutorResponseEvent,
    UpdateSession,
)
from app.services.conversation import ConversationService
from app.services.speech_input import (
    AudioFormatError,
    UtteranceBuffer,
    UtteranceTooLongError,
)
from app.services.tts_text import select_german_tts_text, split_tts_sentences

logger = logging.getLogger(__name__)
router = APIRouter(tags=["conversation"])


@dataclass(slots=True)
class SessionOptions:
    mode: TutorMode
    scenario: str | None
    cefr_level: TutorLevel = "A2"
    speaking_rate: float = 0.92


async def _send(websocket: WebSocket, event: Any, lock: asyncio.Lock) -> None:
    async with lock:
        await websocket.send_json(event.model_dump(mode="json"))


async def _send_audio(
    websocket: WebSocket,
    lock: asyncio.Lock,
    start: AudioStartEvent,
    audio: bytes,
    chunk_size: int,
) -> None:
    async with lock:
        await websocket.send_json(start.model_dump(mode="json"))
        for offset in range(0, len(audio), chunk_size):
            await websocket.send_bytes(audio[offset : offset + chunk_size])
        await websocket.send_json(
            AudioEndEvent(chunk_index=start.chunk_index).model_dump(mode="json")
        )


async def _send_error(
    websocket: WebSocket,
    lock: asyncio.Lock,
    code: str,
    message: str,
) -> None:
    logger.warning("speech_error", extra={"event": "speech_error", "error_code": code})
    await _send(websocket, StateEvent(state="error"), lock)
    await _send(
        websocket,
        ErrorEvent(
            code=code,
            message=message,
            correlation_id=current_correlation_id(),
        ),
        lock,
    )
    await _send(websocket, StateEvent(state="idle"), lock)


async def _process_utterance(
    websocket: WebSocket,
    lock: asyncio.Lock,
    utterance: UtteranceBuffer,
    language_hint: str | None,
    options: SessionOptions,
    session_id: str,
    settings: Settings,
    asr_provider: AsrProvider,
    tts_provider: TtsProvider,
    conversation_service: ConversationService,
) -> None:
    turn_started = perf_counter()
    try:
        if not utterance.has_speech:
            await _send_error(
                websocket,
                lock,
                "NO_SPEECH_DETECTED",
                "I could not hear a complete sentence. Please try again or hold the "
                "microphone button while speaking.",
            )
            return
        await _send(websocket, StateEvent(state="transcribing"), lock)
        started = perf_counter()
        transcription = await asyncio.wait_for(
            asr_provider.transcribe_pcm16(utterance.bytes(), utterance.sample_rate, language_hint),
            timeout=settings.asr_timeout_seconds,
        )
        asr_latency_ms = round((perf_counter() - started) * 1000)
        if not transcription.text.strip():
            await _send_error(
                websocket,
                lock,
                "NO_SPEECH_DETECTED",
                "I could not understand the audio. Please try again.",
            )
            return
        if transcription.language not in settings.allowed_asr_languages:
            await _send_error(
                websocket,
                lock,
                "ASR_FAILED",
                "Please speak English or German and try again.",
            )
            return
        await _send(
            websocket,
            TranscriptFinalEvent(
                text=transcription.text,
                language=transcription.language,
                language_probability=transcription.language_probability,
            ),
            lock,
        )
        await _send(websocket, StateEvent(state="thinking"), lock)
        result = await conversation_service.respond(
            TutorRequest(
                message=transcription.text,
                session_id=session_id,
                mode=options.mode,
                scenario=options.scenario,
                cefr_level=options.cefr_level,
            ),
            input_language=transcription.language,
            asr_latency_ms=asr_latency_ms,
        )
        await _send(
            websocket,
            TutorResponseEvent(
                turn_id=result.turn_id or "unpersisted",
                payload=result.response,
            ),
            lock,
        )
        sentences = split_tts_sentences(select_german_tts_text(result.response))
        if not sentences:
            metrics = LatencyMetrics(
                audio_duration_ms=round(utterance.duration_seconds * 1000),
                vad_end_detection_ms=round(utterance.silence_after_speech_ms),
                asr_latency_ms=asr_latency_ms,
                llm_first_token_ms=result.llm_latency_ms,
                llm_total_latency_ms=result.llm_latency_ms,
                end_to_end_latency_ms=round((perf_counter() - turn_started) * 1000),
            )
            await _send(
                websocket,
                DiagnosticsEvent(
                    last_language=transcription.language,
                    correlation_id=current_correlation_id(),
                    latencies=metrics,
                ),
                lock,
            )
            await _send(websocket, StateEvent(state="idle"), lock)
            return
        await _send(websocket, StateEvent(state="synthesizing"), lock)
        tts_started = perf_counter()
        tts_first_audio_ms: int | None = None
        try:
            for index, sentence in enumerate(sentences):
                audio = await asyncio.wait_for(
                    tts_provider.synthesize(sentence, options.speaking_rate),
                    timeout=settings.tts_timeout_seconds,
                )
                if index == 0:
                    await _send(websocket, StateEvent(state="speaking"), lock)
                audio_start = AudioStartEvent(
                    sample_rate=audio.sample_rate,
                    chunk_index=index,
                    is_last=index == len(sentences) - 1,
                )
                await _send_audio(
                    websocket,
                    lock,
                    audio_start,
                    audio.data,
                    settings.tts_binary_chunk_size,
                )
                if tts_first_audio_ms is None:
                    tts_first_audio_ms = round((perf_counter() - tts_started) * 1000)
                    await conversation_service.record_tts_first_audio(
                        result.turn_id, tts_first_audio_ms
                    )
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("tts_synthesis_failed")
            await _send_error(
                websocket,
                lock,
                "TTS_FAILED",
                "The German reply is ready, but its audio could not be generated.",
            )
            return
        metrics = LatencyMetrics(
            audio_duration_ms=round(utterance.duration_seconds * 1000),
            vad_end_detection_ms=round(utterance.silence_after_speech_ms),
            asr_latency_ms=asr_latency_ms,
            llm_first_token_ms=result.llm_latency_ms,
            llm_total_latency_ms=result.llm_latency_ms,
            tts_first_audio_ms=tts_first_audio_ms,
            tts_total_latency_ms=round((perf_counter() - tts_started) * 1000),
            end_to_end_latency_ms=round((perf_counter() - turn_started) * 1000),
        )
        logger.info("turn_metrics", extra={"event": "turn_metrics", **metrics.model_dump()})
        await _send(
            websocket,
            DiagnosticsEvent(
                last_language=transcription.language,
                correlation_id=current_correlation_id(),
                latencies=metrics,
            ),
            lock,
        )
        await _send(websocket, StateEvent(state="idle"), lock)
    except asyncio.CancelledError:
        raise
    except TimeoutError:
        await _send_error(
            websocket,
            lock,
            "ASR_FAILED",
            "Speech recognition took too long. Please try a shorter sentence.",
        )
    except DeutschFlowError as exc:
        await _send_error(websocket, lock, exc.code, exc.user_message)
    except Exception:
        logger.exception("speech_turn_failed")
        await _send_error(
            websocket,
            lock,
            "ASR_FAILED",
            "I could not process the audio. Please try again.",
        )


@router.websocket("/conversation/{session_id}")
async def conversation(websocket: WebSocket, session_id: str) -> None:
    session_factory: SessionFactory = websocket.app.state.session_factory
    async with session_factory() as database_session:
        stored_session = await ConversationRepository(database_session).get_session(session_id)
    if stored_session is None:
        await websocket.close(code=4404, reason="Conversation session not found")
        return

    settings: Settings = websocket.app.state.settings
    asr_provider: AsrProvider = websocket.app.state.asr_provider
    vad_provider: VadProvider = websocket.app.state.vad_provider
    tts_provider: TtsProvider = websocket.app.state.tts_provider
    conversation_service: ConversationService = websocket.app.state.conversation_service
    options = SessionOptions(
        mode=cast(TutorMode, stored_session.mode),
        scenario=stored_session.scenario,
        speaking_rate=settings.tts_speaking_rate,
    )
    send_lock = asyncio.Lock()
    utterance: UtteranceBuffer | None = None
    language_hint: str | None = None
    response_task: asyncio.Task[None] | None = None
    correlation_token = bind_correlation_id(str(uuid4()))

    await websocket.accept()
    await _send(websocket, StateEvent(state="idle"), send_lock)
    try:
        while True:
            try:
                if utterance is None:
                    message = await websocket.receive()
                else:
                    message = await asyncio.wait_for(
                        websocket.receive(), timeout=settings.audio_idle_timeout_seconds
                    )
            except TimeoutError:
                utterance = None
                await vad_provider.reset()
                await _send_error(
                    websocket,
                    send_lock,
                    "NO_SPEECH_DETECTED",
                    "No audio arrived. Please start the microphone and try again.",
                )
                continue

            if message["type"] == "websocket.disconnect":
                break
            binary = message.get("bytes")
            if binary is not None:
                if utterance is None:
                    await _send_error(
                        websocket,
                        send_lock,
                        "AUDIO_FORMAT_UNSUPPORTED",
                        "Start a new recording before sending audio.",
                    )
                    continue
                try:
                    automatically_complete = await utterance.add_chunk(binary)
                except AudioFormatError:
                    utterance = None
                    await _send_error(
                        websocket,
                        send_lock,
                        "AUDIO_FORMAT_UNSUPPORTED",
                        "The microphone sent an unsupported audio format.",
                    )
                    continue
                except UtteranceTooLongError:
                    utterance = None
                    await _send_error(
                        websocket,
                        send_lock,
                        "UTTERANCE_TOO_LONG",
                        "That recording was too long. Please try a shorter sentence.",
                    )
                    continue
                if automatically_complete:
                    completed = utterance
                    utterance = None
                    response_task = asyncio.create_task(
                        _process_utterance(
                            websocket,
                            send_lock,
                            completed,
                            language_hint,
                            options,
                            session_id,
                            settings,
                            asr_provider,
                            tts_provider,
                            conversation_service,
                        )
                    )
                continue

            text = message.get("text")
            if text is None:
                continue
            try:
                payload = json.loads(text)
                event_type = payload.get("type")
            except (json.JSONDecodeError, AttributeError):
                await _send_error(
                    websocket, send_lock, "INVALID_EVENT", "The speech request was invalid."
                )
                continue

            try:
                if event_type == "start_utterance":
                    start = StartUtterance.model_validate(payload)
                    if response_task is not None and not response_task.done():
                        response_task.cancel()
                        await asyncio.gather(response_task, return_exceptions=True)
                        await _send(websocket, StateEvent(state="cancelled"), send_lock)
                    await vad_provider.reset()
                    utterance = UtteranceBuffer(settings, vad_provider)
                    language_hint = start.language_hint
                    await _send(websocket, StateEvent(state="listening"), send_lock)
                elif event_type == "end_utterance":
                    if utterance is None:
                        await _send_error(
                            websocket,
                            send_lock,
                            "NO_SPEECH_DETECTED",
                            "There is no active recording to finish.",
                        )
                        continue
                    completed = utterance
                    utterance = None
                    response_task = asyncio.create_task(
                        _process_utterance(
                            websocket,
                            send_lock,
                            completed,
                            language_hint,
                            options,
                            session_id,
                            settings,
                            asr_provider,
                            tts_provider,
                            conversation_service,
                        )
                    )
                elif event_type == "cancel_response":
                    utterance = None
                    if response_task is not None and not response_task.done():
                        response_task.cancel()
                        await asyncio.gather(response_task, return_exceptions=True)
                    await _send(websocket, StateEvent(state="cancelled"), send_lock)
                    await _send(websocket, StateEvent(state="idle"), send_lock)
                elif event_type == "update_session":
                    update = UpdateSession.model_validate(payload)
                    options = SessionOptions(
                        update.mode,
                        update.scenario,
                        update.cefr_level,
                        update.speaking_rate,
                    )
                else:
                    await _send_error(
                        websocket,
                        send_lock,
                        "INVALID_EVENT",
                        "The speech request used an unknown event.",
                    )
            except ValidationError:
                await _send_error(
                    websocket,
                    send_lock,
                    "AUDIO_FORMAT_UNSUPPORTED"
                    if event_type == "start_utterance"
                    else "INVALID_EVENT",
                    "The speech request contained unsupported settings.",
                )
    except WebSocketDisconnect:
        pass
    finally:
        if response_task is not None and not response_task.done():
            response_task.cancel()
            await asyncio.gather(response_task, return_exceptions=True)
        await vad_provider.reset()
        reset_correlation_id(correlation_token)
