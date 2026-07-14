import { useMutation } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";

import { TutorResponseCard } from "./components/TutorResponseCard";
import { requestTutor, TutorApiError } from "./lib/api";
import { useConversationStore } from "./stores/conversationStore";
import type { CefrLevel, TutorMode } from "./types/tutor";

const modes: Array<{ value: TutorMode; label: string }> = [
  { value: "ask_tutor", label: "Ask the tutor" },
  { value: "how_do_i_say", label: "How do I say this?" },
  { value: "correct_german", label: "Correct my German" },
  { value: "conversation", label: "Conversation practice" },
  { value: "vocabulary", label: "Vocabulary clarification" },
];

const levels: CefrLevel[] = ["A1", "A2", "B1", "B2"];

export default function App() {
  const [message, setMessage] = useState("");
  const {
    mode,
    cefrLevel,
    status,
    learnerMessage,
    response,
    error,
    setMode,
    setCefrLevel,
    startRequest,
    finishRequest,
    failRequest,
  } = useConversationStore();

  const mutation = useMutation({
    mutationFn: requestTutor,
    onSuccess: finishRequest,
    onError: (cause: Error) => {
      const message =
        cause instanceof TutorApiError
          ? cause.message
          : "The local tutor could not answer. Please try again.";
      failRequest(message);
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const cleaned = message.trim();
    if (!cleaned || mutation.isPending) return;
    startRequest(cleaned);
    mutation.mutate({
      message: cleaned,
      mode,
      cefr_level: cefrLevel,
      preferred_explanation_language: "en",
    });
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="brand-mark">DF</p>
          <div>
            <p className="eyebrow">Private German practice</p>
            <h1>DeutschFlow Local</h1>
          </div>
        </div>
        <p className="privacy-badge">
          <span aria-hidden="true" /> Local mode
        </p>
      </header>

      <section className="hero">
        <p className="eyebrow">Milestone 1 · Text tutor</p>
        <h2>Learn the German you actually want to use.</h2>
        <p>
          Ask in English or German. Your request stays with the backend and local model server
          you configured.
        </p>
      </section>

      <section className="workspace" aria-label="Tutor workspace">
        <aside className="controls-card">
          <div className="control-group">
            <label htmlFor="mode">Learning mode</label>
            <select
              id="mode"
              value={mode}
              onChange={(event) => setMode(event.target.value as TutorMode)}
            >
              {modes.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>

          <fieldset className="level-picker">
            <legend>CEFR level</legend>
            <div>
              {levels.map((level) => (
                <button
                  type="button"
                  className={cefrLevel === level ? "active" : ""}
                  aria-pressed={cefrLevel === level}
                  onClick={() => setCefrLevel(level)}
                  key={level}
                >
                  {level}
                </button>
              ))}
            </div>
          </fieldset>

          <div className="privacy-note">
            <strong>Local mode</strong>
            <p>Your conversations stay on your device and configured local network.</p>
          </div>
        </aside>

        <div className="conversation-column">
          <form className="composer" onSubmit={submit}>
            <label htmlFor="message">What would you like to practise?</label>
            <textarea
              id="message"
              rows={4}
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="How do I say ‘I have lived here for two years’ in German?"
              disabled={mutation.isPending}
            />
            <div className="composer-footer">
              <p role="status" aria-live="polite">
                {status === "thinking" ? "The local tutor is thinking…" : "Ready for your question"}
              </p>
              <button type="submit" disabled={!message.trim() || mutation.isPending}>
                {mutation.isPending ? "Thinking…" : "Ask tutor"}
              </button>
            </div>
          </form>

          {learnerMessage && (
            <section className="learner-turn" aria-label="Your request">
              <p className="eyebrow">You</p>
              <p>{learnerMessage}</p>
            </section>
          )}

          {error && (
            <div className="error-card" role="alert">
              <strong>The tutor is not available yet.</strong>
              <p>{error}</p>
            </div>
          )}

          {response && <TutorResponseCard response={response} />}
        </div>
      </section>
    </main>
  );
}

