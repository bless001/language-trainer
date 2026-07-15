import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { useConversationStore } from "../stores/conversationStore";
import type {
  ConversationSession,
  LearnerSettings,
  RuntimeDiagnostics,
  TutorResponse,
} from "../types/tutor";

const tutorResponse: TutorResponse = {
  spoken_reply: "Auf Deutsch sagt man: Ich wohne seit zwei Jahren hier.",
  german: "Ich wohne seit zwei Jahren hier.",
  english_explanation: "Use seit with the present tense for an ongoing action.",
  corrections: [],
  examples: [
    {
      german: "Ich arbeite seit drei Monaten hier.",
      english: "I have been working here for three months.",
    },
  ],
  vocabulary: [{ term: "seit", meaning: "since or for" }],
  follow_up_question: "Möchtest du den Satz wiederholen?",
};

const learnerSettings: LearnerSettings = {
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

const conversationSession: ConversationSession = {
  id: "session-123",
  mode: "how_do_i_say",
  scenario: null,
  started_at: "2026-07-14T10:00:00Z",
  ended_at: null,
};

const diagnostics: RuntimeDiagnostics = {
  offline_mode: true,
  sample_rate: 16000,
  providers: {
    llm: { provider: "fake", model: "test-model", execution: "local" },
    asr: { provider: "fake", model: "test-asr", execution: "fake" },
  },
};

function successfulFetchMock() {
  return vi.fn().mockImplementation((input: RequestInfo | URL, init?: RequestInit) => {
    const path = String(input);
    let payload: object = tutorResponse;
    let status = 200;
    if (path === "/api/v1/settings") {
      payload =
        init?.method === "PATCH"
          ? { ...learnerSettings, ...JSON.parse(init.body as string) }
          : learnerSettings;
    } else if (path === "/api/v1/diagnostics") {
      payload = diagnostics;
    } else if (path === "/api/v1/sessions") {
      payload = conversationSession;
      status = 201;
    }
    return Promise.resolve(
      new Response(JSON.stringify(payload), {
        status,
        headers: { "Content-Type": "application/json" },
      }),
    );
  });
}

function renderApp() {
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } });
  return render(
    <MemoryRouter>
      <QueryClientProvider client={client}>
        <App />
      </QueryClientProvider>
    </MemoryRouter>,
  );
}

describe("App", () => {
  beforeEach(() => {
    useConversationStore.setState({
      mode: "ask_tutor",
      scenario: "",
      cefrLevel: "A2",
      status: "idle",
      learnerMessage: "",
      sessionId: null,
      response: null,
      error: null,
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("submits the selected mode and renders structured tutor sections", async () => {
    const user = userEvent.setup();
    const fetchMock = successfulFetchMock();
    vi.stubGlobal("fetch", fetchMock);
    renderApp();

    await user.selectOptions(screen.getByLabelText("Learning mode"), "how_do_i_say");
    await user.click(screen.getByRole("button", { name: "B1" }));
    await user.type(
      screen.getByLabelText("What would you like to practise?"),
      "How do I say I have lived here for two years?",
    );
    await user.click(screen.getByRole("button", { name: "Ask tutor" }));

    expect(await screen.findByText("Ich wohne seit zwei Jahren hier.")).toBeInTheDocument();
    expect(screen.getByText("Explanation")).toBeInTheDocument();
    expect(screen.getByText("Examples")).toBeInTheDocument();
    expect(screen.getByText("Vocabulary")).toBeInTheDocument();

    const tutorCall = fetchMock.mock.calls.find(
      ([path]) => path === "/api/v1/tutor/respond",
    );
    const submitted = JSON.parse(tutorCall?.[1]?.body as string) as {
      mode: string;
      cefr_level: string;
      session_id: string;
    };
    expect(submitted.mode).toBe("how_do_i_say");
    expect(submitted.cefr_level).toBe("B1");
    expect(submitted.session_id).toBe("session-123");
    expect(screen.getByText("Conversation history is saved locally")).toBeInTheDocument();
  });

  it("loads and persists learner settings", async () => {
    const user = userEvent.setup();
    const fetchMock = successfulFetchMock();
    vi.stubGlobal("fetch", fetchMock);
    renderApp();

    await screen.findByText("Saved locally");
    const level = screen.getByLabelText("Default level");
    await user.selectOptions(level, "B2");
    await user.selectOptions(screen.getByLabelText("Correction style"), "strict");
    await user.click(screen.getByRole("button", { name: "Save settings" }));

    const patchCall = fetchMock.mock.calls.find(
      ([path, init]) => path === "/api/v1/settings" && init?.method === "PATCH",
    );
    expect(patchCall).toBeDefined();
    expect(JSON.parse(patchCall?.[1]?.body as string)).toMatchObject({
      cefr_level: "B2",
      correction_intensity: "strict",
      preferred_speaking_rate: 0.92,
    });
    expect(await screen.findByRole("button", { name: "B2" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("shows a recoverable local-service error", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("connection refused")));
    renderApp();

    await user.type(screen.getByLabelText("What would you like to practise?"), "Hallo");
    await user.click(screen.getByRole("button", { name: "Ask tutor" }));

    expect(await screen.findByText("The tutor is not available yet.")).toBeInTheDocument();
    expect(screen.getAllByText(/The local tutor service could not be reached/)).toHaveLength(2);
    expect(screen.getByLabelText("What would you like to practise?")).not.toBeDisabled();
  });

  it("creates conversation practice with the selected scenario", async () => {
    const user = userEvent.setup();
    const fetchMock = successfulFetchMock();
    vi.stubGlobal("fetch", fetchMock);
    renderApp();

    await user.selectOptions(screen.getByLabelText("Learning mode"), "conversation");
    await user.selectOptions(screen.getByLabelText("Conversation scenario"), "doctor");
    await user.type(screen.getByLabelText("What would you like to practise?"), "Guten Tag");
    await user.click(screen.getByRole("button", { name: "Ask tutor" }));
    await screen.findByText("Ich wohne seit zwei Jahren hier.");

    const sessionCall = fetchMock.mock.calls.find(
      ([path]) => path === "/api/v1/sessions",
    );
    expect(JSON.parse(sessionCall?.[1]?.body as string)).toEqual({
      mode: "conversation",
      scenario: "doctor",
    });
    const tutorCall = fetchMock.mock.calls.find(
      ([path]) => path === "/api/v1/tutor/respond",
    );
    expect(JSON.parse(tutorCall?.[1]?.body as string)).toMatchObject({
      mode: "conversation",
      scenario: "doctor",
    });
  });
});
