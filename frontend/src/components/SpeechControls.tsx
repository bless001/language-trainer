import { useCallback, useEffect, useRef, useState } from "react";

import audioWorkletUrl from "../audio/audioCapture.worklet.ts?worker&url";
import { createSession } from "../lib/api";
import { useConversationStore } from "../stores/conversationStore";
import type { SpeechServerEvent } from "../types/speech";
import type { RuntimeDiagnostics } from "../types/tutor";

type LanguageHint = "" | "en" | "de";

interface SpeechControlsProps {
  speakingRate?: number;
  runtimeDiagnostics?: RuntimeDiagnostics;
}

type TurnDiagnostics = Extract<SpeechServerEvent, { type: "diagnostics" }>;

function websocketUrl(sessionId: string): string {
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return `${scheme}://${window.location.host}/api/v1/conversation/${sessionId}`;
}

function microphoneMessage(error: unknown): string {
  if (error instanceof DOMException && error.name === "NotAllowedError") {
    return "Microphone access was denied. Allow it in your browser settings or use text input.";
  }
  if (error instanceof DOMException && error.name === "NotFoundError") {
    return "No microphone was found. Connect one or use text input.";
  }
  return "The microphone could not start. Check the selected input device and try again.";
}

export function SpeechControls({
  speakingRate = 0.92,
  runtimeDiagnostics,
}: SpeechControlsProps) {
  const {
    mode,
    scenario,
    cefrLevel,
    status,
    sessionId,
    setSessionId,
    setStatus,
    startSpeech,
    setTranscript,
    finishRequest,
    failRequest,
  } = useConversationStore();
  const [level, setLevel] = useState(0);
  const [languageHint, setLanguageHint] = useState<LanguageHint>("");
  const [audioError, setAudioError] = useState<string | null>(null);
  const [connectionState, setConnectionState] = useState<"disconnected" | "connecting" | "connected">(
    "disconnected",
  );
  const [turnDiagnostics, setTurnDiagnostics] = useState<TurnDiagnostics | null>(null);
  const [lastErrorCode, setLastErrorCode] = useState<string | null>(null);
  const socketRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const contextRef = useRef<AudioContext | null>(null);
  const pendingStopRef = useRef(false);
  const serverErrorRef = useRef(false);
  const incomingAudioRef = useRef<ArrayBuffer[]>([]);
  const incomingTypeRef = useRef("audio/wav");
  const playbackQueueRef = useRef<Blob[]>([]);
  const replayAudioRef = useRef<Blob[]>([]);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const serverFinishedRef = useRef(false);

  const stopCapture = useCallback(async () => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (contextRef.current && contextRef.current.state !== "closed") {
      await contextRef.current.close();
    }
    contextRef.current = null;
    setLevel(0);
  }, []);

  const closeSocket = useCallback(() => {
    const socket = socketRef.current;
    if (socket && socket.readyState < WebSocket.CLOSING) socket.close(1000, "client finished");
    socketRef.current = null;
    setConnectionState("disconnected");
  }, []);

  const releaseCurrentAudio = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.onended = null;
      audioRef.current.onerror = null;
      audioRef.current = null;
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
  }, []);

  const playNext = useCallback(
    function playNextQueuedAudio() {
      if (audioRef.current) return;
      const next = playbackQueueRef.current.shift();
      if (!next) {
        if (serverFinishedRef.current) {
          setStatus("idle");
          closeSocket();
        }
        return;
      }
      const url = URL.createObjectURL(next);
      const audio = new Audio(url);
      audioUrlRef.current = url;
      audioRef.current = audio;
      setStatus("speaking");
      audio.onended = () => {
        audioRef.current = null;
        URL.revokeObjectURL(url);
        if (audioUrlRef.current === url) audioUrlRef.current = null;
        playNextQueuedAudio();
      };
      audio.onerror = () => {
        releaseCurrentAudio();
        playbackQueueRef.current = [];
        setAudioError("The German audio could not be played. You can still read the reply.");
        setStatus("error");
        closeSocket();
      };
      void audio.play().catch(() => audio.onerror?.(new Event("error")));
    },
    [closeSocket, releaseCurrentAudio, setStatus],
  );

  const stopPlayback = useCallback(
    (cancelServer: boolean) => {
      releaseCurrentAudio();
      playbackQueueRef.current = [];
      incomingAudioRef.current = [];
      if (cancelServer && socketRef.current?.readyState === WebSocket.OPEN) {
        socketRef.current.send(JSON.stringify({ type: "cancel_response" }));
      }
      setStatus("idle");
    },
    [releaseCurrentAudio, setStatus],
  );

  useEffect(
    () => () => {
      void stopCapture();
      releaseCurrentAudio();
      closeSocket();
    },
    [closeSocket, releaseCurrentAudio, stopCapture],
  );

  useEffect(() => {
    const devices = navigator.mediaDevices;
    if (!devices?.addEventListener) return;
    const handleDeviceChange = () => {
      if (streamRef.current) {
        void stopCapture();
        closeSocket();
        setLastErrorCode("MICROPHONE_DEVICE_CHANGED");
        failRequest(
          "The microphone changed or disconnected. Select an input and try again.",
          useConversationStore.getState().response !== null,
        );
      } else if (audioRef.current) {
        stopPlayback(true);
        setLastErrorCode("AUDIO_OUTPUT_CHANGED");
        setAudioError(
          "Audio output changed. Reconnect your headphones, then use Replay or start a new turn.",
        );
      }
    };
    devices.addEventListener("devicechange", handleDeviceChange);
    return () => devices.removeEventListener("devicechange", handleDeviceChange);
  }, [closeSocket, failRequest, stopCapture, stopPlayback]);

  const handleServerEvent = useCallback(
    (event: SpeechServerEvent) => {
      if (event.type === "state") {
        if (event.state === "transcribing") void stopCapture();
        if (event.state === "idle" && replayAudioRef.current.length > 0) {
          serverFinishedRef.current = true;
          if (!audioRef.current && playbackQueueRef.current.length === 0) {
            setStatus("idle");
            closeSocket();
          }
          return;
        }
        if (event.state !== "idle" || !serverErrorRef.current) setStatus(event.state);
        return;
      }
      if (event.type === "transcript_final") {
        setTranscript(event.text);
        return;
      }
      if (event.type === "diagnostics") {
        setTurnDiagnostics(event);
        return;
      }
      if (event.type === "tutor_response") {
        serverErrorRef.current = false;
        finishRequest(event.payload);
        return;
      }
      if (event.type === "audio_start") {
        incomingAudioRef.current = [];
        incomingTypeRef.current = event.content_type;
        return;
      }
      if (event.type === "audio_end") {
        const audio = new Blob(incomingAudioRef.current, { type: incomingTypeRef.current });
        incomingAudioRef.current = [];
        replayAudioRef.current.push(audio);
        playbackQueueRef.current.push(audio);
        playNext();
        return;
      }
      serverErrorRef.current = true;
      setLastErrorCode(event.code);
      void stopCapture();
      if (event.code === "TTS_FAILED") {
        setAudioError(event.message);
        setStatus("error");
        closeSocket();
      } else {
        failRequest(event.message, useConversationStore.getState().response !== null);
      }
    },
    [
      closeSocket,
      failRequest,
      finishRequest,
      playNext,
      setStatus,
      setTranscript,
      stopCapture,
    ],
  );

  const begin = useCallback(async () => {
    if (
      !navigator.mediaDevices?.getUserMedia ||
      !("AudioContext" in window) ||
      !("AudioWorkletNode" in window)
    ) {
      setLastErrorCode("AUDIO_FORMAT_UNSUPPORTED");
      failRequest(
        "This browser cannot capture local speech safely. Use a current browser or the text box.",
        useConversationStore.getState().response !== null,
      );
      return;
    }
    const bargeIn = ["thinking", "synthesizing", "speaking"].includes(status);
    stopPlayback(bargeIn);
    replayAudioRef.current = [];
    serverFinishedRef.current = false;
    setAudioError(null);
    setLastErrorCode(null);
    startSpeech(bargeIn);
    serverErrorRef.current = false;
    pendingStopRef.current = false;
    try {
      let activeSessionId = sessionId;
      if (!activeSessionId) {
        const session = await createSession(mode, scenario);
        activeSessionId = session.id;
        setSessionId(activeSessionId);
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      streamRef.current = stream;
      const context = new AudioContext({ latencyHint: "interactive" });
      contextRef.current = context;
      await context.audioWorklet.addModule(audioWorkletUrl);
      const worklet = new AudioWorkletNode(context, "deutschflow-capture");
      const source = context.createMediaStreamSource(stream);
      const mute = context.createGain();
      mute.gain.value = 0;
      source.connect(worklet).connect(mute).connect(context.destination);

      let socket = socketRef.current;
      if (!socket || socket.readyState !== WebSocket.OPEN) {
        setConnectionState("connecting");
        const createdSocket = new WebSocket(websocketUrl(activeSessionId));
        socket = createdSocket;
        createdSocket.binaryType = "arraybuffer";
        socketRef.current = createdSocket;
        createdSocket.onmessage = (message) => {
          if (typeof message.data === "string") {
            handleServerEvent(JSON.parse(message.data) as SpeechServerEvent);
          } else if (message.data instanceof ArrayBuffer) {
            incomingAudioRef.current.push(message.data);
          }
        };
        createdSocket.onerror = () => {
          setConnectionState("disconnected");
          setLastErrorCode("WEBSOCKET_DISCONNECTED");
          void stopCapture();
          failRequest(
            "The speech connection was interrupted. Please try again.",
            useConversationStore.getState().response !== null,
          );
        };
        createdSocket.onclose = (closeEvent) => {
          setConnectionState("disconnected");
          if (closeEvent.code !== 1000 && !serverErrorRef.current) {
            setLastErrorCode("WEBSOCKET_DISCONNECTED");
            void stopCapture();
            failRequest(
              "The speech connection closed. Press the microphone to reconnect.",
              useConversationStore.getState().response !== null,
            );
          }
        };
        await new Promise<void>((resolve, reject) => {
          createdSocket.onopen = () => {
            setConnectionState("connected");
            resolve();
          };
          const timer = window.setTimeout(() => reject(new Error("WebSocket timeout")), 5000);
          createdSocket.addEventListener("open", () => window.clearTimeout(timer), { once: true });
          createdSocket.addEventListener("error", () => reject(new Error("WebSocket failed")), {
            once: true,
          });
        });
      }
      if (!socket) throw new Error("WebSocket failed");
      const activeSocket = socket;
      worklet.port.onmessage = (
        message: MessageEvent<{ type: string; value?: number; buffer?: ArrayBuffer }>,
      ) => {
        if (message.data.type === "level") setLevel(message.data.value ?? 0);
        if (
          message.data.type === "audio" &&
          message.data.buffer &&
          activeSocket.readyState === WebSocket.OPEN
        ) {
          activeSocket.send(message.data.buffer);
        }
      };
      activeSocket.send(
        JSON.stringify({
          type: "update_session",
          mode,
          scenario: scenario || null,
          cefr_level: cefrLevel,
          speaking_rate: speakingRate,
        }),
      );
      activeSocket.send(
        JSON.stringify({
          type: "start_utterance",
          sample_rate: 16000,
          channels: 1,
          format: "pcm_s16le",
          language_hint: languageHint || null,
        }),
      );
      if (pendingStopRef.current) {
        activeSocket.send(JSON.stringify({ type: "end_utterance" }));
        await stopCapture();
      }
    } catch (error) {
      await stopCapture();
      closeSocket();
      const connectionFailure = error instanceof Error && error.message.startsWith("WebSocket");
      setLastErrorCode(
        connectionFailure
          ? "WEBSOCKET_DISCONNECTED"
          : error instanceof DOMException && error.name === "NotAllowedError"
            ? "MICROPHONE_PERMISSION_DENIED"
            : "MICROPHONE_UNAVAILABLE",
      );
      failRequest(
        connectionFailure
          ? "The local speech service could not be reached. Start it and try again."
          : microphoneMessage(error),
        bargeIn,
      );
    }
  }, [
    cefrLevel,
    closeSocket,
    failRequest,
    handleServerEvent,
    languageHint,
    mode,
    scenario,
    sessionId,
    setSessionId,
    speakingRate,
    startSpeech,
    status,
    stopCapture,
    stopPlayback,
  ]);

  const end = useCallback(() => {
    pendingStopRef.current = true;
    const socket = socketRef.current;
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: "end_utterance" }));
      void stopCapture();
    }
  }, [stopCapture]);

  const replay = useCallback(() => {
    if (replayAudioRef.current.length === 0) return;
    releaseCurrentAudio();
    playbackQueueRef.current = [...replayAudioRef.current];
    serverFinishedRef.current = true;
    setAudioError(null);
    playNext();
  }, [playNext, releaseCurrentAudio]);

  const busy = [
    "connecting",
    "listening",
    "transcribing",
    "thinking",
    "synthesizing",
    "speaking",
  ].includes(status);
  const interruptible = ["thinking", "synthesizing", "speaking"].includes(status);

  return (
    <section className="speech-controls" aria-label="Speech conversation">
      <div className="speech-heading">
        <div>
          <p className="eyebrow">Speak locally</p>
          <h2>Hold, speak, listen.</h2>
        </div>
        <label>
          Language hint
          <select
            value={languageHint}
            onChange={(event) => setLanguageHint(event.target.value as LanguageHint)}
            disabled={busy}
          >
            <option value="">Auto</option>
            <option value="en">English</option>
            <option value="de">German</option>
          </select>
        </label>
      </div>
      <div className="speech-action-row">
        <button
          type="button"
          className={`microphone-button ${status === "listening" ? "active" : ""}`}
          aria-label={interruptible ? "Interrupt and speak" : "Hold to speak"}
          disabled={status === "connecting" || status === "transcribing"}
          onPointerDown={(event) => {
            event.currentTarget.setPointerCapture(event.pointerId);
            void begin();
          }}
          onPointerUp={end}
          onPointerCancel={end}
          onKeyDown={(event) => {
            if (!event.repeat && (event.key === " " || event.key === "Enter")) void begin();
          }}
          onKeyUp={(event) => {
            if (event.key === " " || event.key === "Enter") end();
          }}
        >
          <span aria-hidden="true">●</span>
          {status === "listening"
            ? "Listening…"
            : interruptible
              ? "Interrupt and speak"
              : "Hold to speak"}
        </button>
        <div className="level-meter" aria-label={`Microphone level ${Math.round(level * 100)}%`}>
          <span style={{ transform: `scaleX(${level})` }} />
        </div>
        {replayAudioRef.current.length > 0 && (
          <button type="button" className="audio-button" onClick={replay}>
            Replay
          </button>
        )}
        {busy && status !== "listening" && (
          <button type="button" className="cancel-button" onClick={() => stopPlayback(true)}>
            Stop
          </button>
        )}
      </div>
      <p className="speech-help" role="status" aria-live="polite">
        {status === "connecting" && "Connecting to the local speech service…"}
        {status === "listening" &&
          "Speak now. Release the button, or pause naturally to finish automatically."}
        {status === "transcribing" && "Turning your speech into text locally…"}
        {status === "thinking" && "The local tutor is thinking…"}
        {status === "synthesizing" && "Preparing the German voice locally…"}
        {status === "speaking" &&
          `Playing the German reply at ${speakingRate.toFixed(2)}× speed.`}
        {audioError}
        {(status === "idle" || status === "cancelled") &&
          !audioError &&
          "Speech audio is processed locally and kept only in memory."}
      </p>
      <p className="headphone-note">
        Headphones are recommended so the tutor voice is not picked up by your microphone.
      </p>
      {runtimeDiagnostics && (
        <details className="diagnostics-panel">
          <summary>Local diagnostics</summary>
          <dl>
            <div>
              <dt>Connection</dt>
              <dd>{connectionState}</dd>
            </div>
            <div>
              <dt>Runtime</dt>
              <dd>{runtimeDiagnostics.offline_mode ? "offline" : "network permitted"}</dd>
            </div>
            <div>
              <dt>Audio</dt>
              <dd>{runtimeDiagnostics.sample_rate} Hz mono PCM</dd>
            </div>
            {Object.entries(runtimeDiagnostics.providers ?? {}).map(([name, provider]) => (
              <div key={name}>
                <dt>{name.toUpperCase()}</dt>
                <dd>
                  {provider.provider} · {provider.model} · {provider.execution}
                </dd>
              </div>
            ))}
            <div>
              <dt>Language</dt>
              <dd>{turnDiagnostics?.last_language ?? "not detected"}</dd>
            </div>
            <div>
              <dt>Last error</dt>
              <dd>{lastErrorCode ?? "none"}</dd>
            </div>
            {turnDiagnostics && (
              <div>
                <dt>Last turn</dt>
                <dd>
                  ASR {turnDiagnostics.latencies.asr_latency_ms} ms · LLM{" "}
                  {turnDiagnostics.latencies.llm_total_latency_ms} ms · TTS{" "}
                  {turnDiagnostics.latencies.tts_total_latency_ms ?? 0} ms · total{" "}
                  {turnDiagnostics.latencies.end_to_end_latency_ms} ms
                </dd>
              </div>
            )}
          </dl>
        </details>
      )}
    </section>
  );
}
