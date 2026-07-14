import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { useConversationStore } from "../stores/conversationStore";
import type { SpeechServerEvent } from "../types/speech";
import type { LearnerSettings, TutorResponse } from "../types/tutor";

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
    useConversationStore.setState({
      mode: "conversation",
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
    Object.defineProperty(navigator, "mediaDevices", {
      configurable: true,
      value: {
        getUserMedia: vi.fn().mockResolvedValue({
          getTracks: () => [{ stop: vi.fn() }],
        }),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      },
    });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const payload = String(input).endsWith("/sessions")
          ? {
              id: "speech-session",
              mode: "conversation",
              scenario: null,
              started_at: "2026-07-14T10:00:00Z",
              ended_at: null,
            }
          : settings;
        return Promise.resolve(
          new Response(JSON.stringify(payload), {
            status: String(input).endsWith("/sessions") ? 201 : 200,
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
});
