import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { useConversationStore } from "../stores/conversationStore";
import type { TutorResponse } from "../types/tutor";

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
      cefrLevel: "A2",
      status: "idle",
      learnerMessage: "",
      response: null,
      error: null,
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("submits the selected mode and renders structured tutor sections", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(tutorResponse), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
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

    const submitted = JSON.parse(fetchMock.mock.calls[0]?.[1]?.body as string) as {
      mode: string;
      cefr_level: string;
    };
    expect(submitted.mode).toBe("how_do_i_say");
    expect(submitted.cefr_level).toBe("B1");
  });

  it("shows a recoverable local-service error", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("connection refused")));
    renderApp();

    await user.type(screen.getByLabelText("What would you like to practise?"), "Hallo");
    await user.click(screen.getByRole("button", { name: "Ask tutor" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "The local tutor service could not be reached",
    );
    expect(screen.getByLabelText("What would you like to practise?")).not.toBeDisabled();
  });
});

