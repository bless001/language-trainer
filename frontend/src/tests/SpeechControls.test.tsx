import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { useConversationStore } from "../stores/conversationStore";
import type { SpeechServerEvent } from "../types/speech";
import type { LearnerSettings, RuntimeDiagnostics, TutorResponse } from "../types/tutor";

const settings: LearnerSettings = {
  id: "local-learner",
  native_language: "en",
  target_language: "de",
  cefr_level: "A2",
  preferred_explanation_language: "en",
  preferred_speaking_rate: 0.92,
  correction_intensity: "balanced",
  interests: [],
  created_at: "2026-07-14T10:00:00Z",
  updated_at: "2026-07-14T10:00:00Z",
};

const response: TutorResponse = {
  spoken_reply: "Wie kann ich einen Termin machen?",
  german: "Wie kann ich einen Termin machen?",
  english_explanation: "This is a natural way to ask for an appointment.",
  corrections: [],
  examples: [],
  vocabulary: [],
  follow_up_question: null,
};

const diagnostics: RuntimeDiagnostics = {
  offline_mode: true,
  sample_rate: 16000,
  providers: {
    llm: { provider: "fake", model: "test-model", execution: "local" },
    asr: { provider: "fake", model: "test-asr", execution: "fake" },
    vad: { provider: "fake", model: "synthetic", execution: "cpu" },
    tts: { provider: "fake", model: "synthetic", execution: "cpu" },
  },
};

class MockWebSocket extends EventTarget {
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSING = 2;
  static readonly CLOSED = 3;
  static instances: MockWebSocket[] = [];

  readyState = MockWebSocket.CONNECTING;
  binaryType = "blob";
  sent: Array<string | ArrayBuffer> = [];
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;

  constructor(public readonly url: string) {
    super();
    MockWebSocket.instances.push(this);
    queueMicrotask(() => {
      this.readyState = MockWebSocket.OPEN;
      const event = new Event("open");
      this.onopen?.(event);
      this.dispatchEvent(event);
    });
  }

  send(data: string | ArrayBuffer): void {
    this.sent.push(data);
  }

  close(code = 1000): void {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.({ code } as CloseEvent);
  }

  emit(event: SpeechServerEvent): void {
    this.onmessage?.({ data: JSON.stringify(event) } as MessageEvent);
  }

  emitBinary(data: ArrayBuffer): void {
    this.onmessage?.({ data } as MessageEvent);
  }
}

class MockPlaybackAudio {
  static instances: MockPlaybackAudio[] = [];
  onended: (() => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  play = vi.fn().mockResolvedValue(undefined);
  pause = vi.fn();

  constructor(public readonly src: string) {
    MockPlaybackAudio.instances.push(this);
  }
}

class MockAudioNode {
  connect<T>(destination: T): T {
    return destination;
  }
}

class MockAudioWorkletNode extends MockAudioNode {
  port: { onmessage: ((message: MessageEvent) => void) | null } = { onmessage: null };
}

class MockAudioContext {
  state: AudioContextState = "running";
  destination = new MockAudioNode();
  audioWorklet = { addModule: vi.fn().mockResolvedValue(undefined) };

  createMediaStreamSource(): MockAudioNode {
    return new MockAudioNode();
  }

  createGain(): MockAudioNode & { gain: { value: number } } {
    return Object.assign(new MockAudioNode(), { gain: { value: 1 } });
  }

  async close(): Promise<void> {
    this.state = "closed";
  }
}

let deviceChangeHandler: (() => void) | undefined;

function renderApp() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <MemoryRouter>
      <QueryClientProvider client={client}>
        <App />
      </QueryClientProvider>
    </MemoryRouter>,
  );
}

describe("speech controls", () => {
  beforeEach(() => {
    MockWebSocket.instances = [];
    MockPlaybackAudio.instances = [];
    deviceChangeHandler = undefined;
    useConversationStore.setState({
      mode: "conversation",
      scenario: "doctor",
      cefrLevel: "A2",
      status: "idle",
      learnerMessage: "",
      sessionId: null,
      response: null,
      error: null,
    });
    vi.stubGlobal("WebSocket", MockWebSocket);
    vi.stubGlobal("AudioContext", MockAudioContext);
    vi.stubGlobal("AudioWorkletNode", MockAudioWorkletNode);
    vi.stubGlobal("Audio", MockPlaybackAudio);
    vi.stubGlobal("URL", {
      ...URL,
      createObjectURL: vi.fn(() => "blob:local-audio"),
      revokeObjectURL: vi.fn(),
    });
    Object.defineProperty(navigator, "mediaDevices", {
      configurable: true,
      value: {
        getUserMedia: vi.fn().mockResolvedValue({
          getTracks: () => [{ stop: vi.fn() }],
        }),
        addEventListener: vi.fn((event: string, handler: () => void) => {
          if (event === "devicechange") deviceChangeHandler = handler;
        }),
        removeEventListener: vi.fn(),
      },
    });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const path = String(input);
        const payload = path.endsWith("/sessions")
          ? {
              id: "speech-session",
              mode: "conversation",
              scenario: "doctor",
              started_at: "2026-07-14T10:00:00Z",
              ended_at: null,
            }
          : path.endsWith("/diagnostics")
            ? diagnostics
            : settings;
        return Promise.resolve(
          new Response(JSON.stringify(payload), {
            status: path.endsWith("/sessions") ? 201 : 200,
            headers: { "Content-Type": "application/json" },
          }),
        );
      }),
    );
  });

  afterEach(() => vi.unstubAllGlobals());

  it("displays the final transcript and structured tutor response", async () => {
    renderApp();
    const button = screen.getByRole("button", { name: "Hold to speak" });
    Object.defineProperty(button, "setPointerCapture", { value: vi.fn() });
    fireEvent.pointerDown(button, { pointerId: 1 });

    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));
    const socket = MockWebSocket.instances[0];
    expect(socket).toBeDefined();
    await waitFor(() =>
      expect(socket?.sent.some((item) => String(item).includes("start_utterance"))).toBe(true),
    );

    act(() => {
      socket?.emit({
        type: "transcript_final",
        text: "Wie kann ich einen Termin machen?",
        language: "de",
        language_probability: 0.99,
      });
      socket?.emit({ type: "state", state: "thinking" });
      socket?.emit({ type: "tutor_response", turn_id: "turn-1", payload: response });
    });

    expect(await screen.findByText("Wie kann ich einen Termin machen?", { selector: ".learner-turn p:last-child" })).toBeInTheDocument();
    expect(screen.getByText("This is a natural way to ask for an appointment.")).toBeInTheDocument();
  });

  it("shows a useful microphone permission error and keeps text fallback available", async () => {
    Object.defineProperty(navigator, "mediaDevices", {
      configurable: true,
      value: {
        getUserMedia: vi
          .fn()
          .mockRejectedValue(new DOMException("permission denied", "NotAllowedError")),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      },
    });
    renderApp();
    const button = screen.getByRole("button", { name: "Hold to speak" });
    Object.defineProperty(button, "setPointerCapture", { value: vi.fn() });
    fireEvent.pointerDown(button, { pointerId: 1 });

    expect(
      await screen.findByText(/Microphone access was denied/),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("What would you like to practise?")).toBeEnabled();
  });

  it("plays streamed WAV audio, offers replay, and sends the saved speaking rate", async () => {
    renderApp();
    const button = screen.getByRole("button", { name: "Hold to speak" });
    Object.defineProperty(button, "setPointerCapture", { value: vi.fn() });
    fireEvent.pointerDown(button, { pointerId: 1 });

    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));
    const socket = MockWebSocket.instances[0];
    await waitFor(() =>
      expect(
        socket?.sent.some((item) =>
          String(item).includes('"speaking_rate":0.92'),
        ),
      ).toBe(true),
    );

    act(() => {
      socket?.emit({ type: "tutor_response", turn_id: "turn-1", payload: response });
      socket?.emit({ type: "state", state: "synthesizing" });
      socket?.emit({
        type: "audio_start",
        content_type: "audio/wav",
        sample_rate: 16000,
        chunk_index: 0,
        is_last: true,
      });
      socket?.emitBinary(new Uint8Array([82, 73, 70, 70]).buffer);
      socket?.emit({ type: "audio_end", chunk_index: 0 });
      socket?.emit({ type: "state", state: "idle" });
    });

    await waitFor(() => expect(MockPlaybackAudio.instances).toHaveLength(1));
    expect(MockPlaybackAudio.instances[0]?.play).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByRole("button", { name: "Replay" }));
    await waitFor(() => expect(MockPlaybackAudio.instances).toHaveLength(2));
    act(() => MockPlaybackAudio.instances[1]?.onended?.());
  });

  it("stops synthesis and asks the backend to cancel the response", async () => {
    renderApp();
    const button = screen.getByRole("button", { name: "Hold to speak" });
    Object.defineProperty(button, "setPointerCapture", { value: vi.fn() });
    fireEvent.pointerDown(button, { pointerId: 1 });
    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));
    const socket = MockWebSocket.instances[0];

    act(() => socket?.emit({ type: "state", state: "synthesizing" }));
    fireEvent.click(await screen.findByRole("button", { name: "Stop" }));

    expect(
      socket?.sent.some((item) => String(item).includes("cancel_response")),
    ).toBe(true);
  });

  it("interrupts tutor audio, reuses the socket, and preserves displayed text", async () => {
    renderApp();
    const startButton = screen.getByRole("button", { name: "Hold to speak" });
    Object.defineProperty(startButton, "setPointerCapture", { value: vi.fn() });
    fireEvent.pointerDown(startButton, { pointerId: 1 });
    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));
    const socket = MockWebSocket.instances[0];

    act(() => {
      socket?.emit({ type: "tutor_response", turn_id: "turn-1", payload: response });
      socket?.emit({ type: "state", state: "speaking" });
      socket?.emit({
        type: "audio_start",
        content_type: "audio/wav",
        sample_rate: 16000,
        chunk_index: 0,
        is_last: true,
      });
      socket?.emitBinary(new Uint8Array([82, 73, 70, 70]).buffer);
      socket?.emit({ type: "audio_end", chunk_index: 0 });
    });
    await waitFor(() => expect(MockPlaybackAudio.instances).toHaveLength(1));
    const interrupt = screen.getByRole("button", { name: "Interrupt and speak" });
    fireEvent.pointerDown(interrupt, { pointerId: 2 });

    await waitFor(() =>
      expect(
        socket?.sent.filter((item) => String(item).includes("start_utterance")),
      ).toHaveLength(2),
    );
    expect(MockWebSocket.instances).toHaveLength(1);
    expect(socket?.sent.some((item) => String(item).includes("cancel_response"))).toBe(true);
    expect(screen.getByText("This is a natural way to ask for an appointment.")).toBeInTheDocument();
  });

  it("shows non-sensitive development diagnostics after a turn", async () => {
    renderApp();
    const button = screen.getByRole("button", { name: "Hold to speak" });
    Object.defineProperty(button, "setPointerCapture", { value: vi.fn() });
    fireEvent.pointerDown(button, { pointerId: 1 });
    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));

    act(() => {
      MockWebSocket.instances[0]?.emit({
        type: "diagnostics",
        sample_rate: 16000,
        last_language: "de",
        correlation_id: "turn-123",
        latencies: {
          audio_duration_ms: 800,
          vad_end_detection_ms: 100,
          asr_latency_ms: 20,
          llm_first_token_ms: null,
          llm_total_latency_ms: 35,
          tts_first_audio_ms: 10,
          tts_total_latency_ms: 22,
          end_to_end_latency_ms: 80,
        },
      });
    });
    fireEvent.click(await screen.findByText("Local diagnostics"));
    expect(screen.getByText("ASR 20 ms · LLM 35 ms · TTS 22 ms · total 80 ms")).toBeInTheDocument();
    expect(screen.getByText("de")).toBeInTheDocument();
  });

  it("stops playback safely when the audio device changes", async () => {
    renderApp();
    const button = screen.getByRole("button", { name: "Hold to speak" });
    Object.defineProperty(button, "setPointerCapture", { value: vi.fn() });
    fireEvent.pointerDown(button, { pointerId: 1 });
    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));
    const socket = MockWebSocket.instances[0];
    act(() => {
      socket?.emit({ type: "state", state: "transcribing" });
      socket?.emit({ type: "tutor_response", turn_id: "turn-1", payload: response });
      socket?.emit({
        type: "audio_start",
        content_type: "audio/wav",
        sample_rate: 16000,
        chunk_index: 0,
        is_last: true,
      });
      socket?.emitBinary(new Uint8Array([82, 73, 70, 70]).buffer);
      socket?.emit({ type: "audio_end", chunk_index: 0 });
    });
    await waitFor(() => expect(MockPlaybackAudio.instances).toHaveLength(1));

    act(() => deviceChangeHandler?.());

    expect(MockPlaybackAudio.instances[0]?.pause).toHaveBeenCalledOnce();
    expect(
      screen.getByText(/Audio output changed. Reconnect your headphones/),
    ).toBeInTheDocument();
    expect(screen.getByText("This is a natural way to ask for an appointment.")).toBeInTheDocument();
  });
});
