import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";

import { SettingsPanel } from "./components/SettingsPanel";
import { SpeechControls } from "./components/SpeechControls";
import { TutorResponseCard } from "./components/TutorResponseCard";
import {
  createSession,
  getLearnerSettings,
  getRuntimeDiagnostics,
  requestTutor,
  TutorApiError,
  updateLearnerSettings,
} from "./lib/api";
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

const scenarios = [
  { value: "supermarket", label: "At a supermarket" },
  { value: "doctor", label: "At the doctor" },
  { value: "new_colleague", label: "Meeting a new colleague" },
  { value: "landlord", label: "Calling a landlord" },
  { value: "job_interview", label: "Job interview" },
  { value: "restaurant", label: "Restaurant" },
  { value: "parent_teacher", label: "Parent-teacher meeting" },
  { value: "university", label: "University" },
  { value: "government_office", label: "Government office" },
];

export default function App() {
  const [message, setMessage] = useState("");
  const queryClient = useQueryClient();
  const {
    mode,
    scenario,
    cefrLevel,
    status,
    learnerMessage,
    sessionId,
    response,
    error,
    setMode,
    setScenario,
    setCefrLevel,
    setSessionId,
    startRequest,
    finishRequest,
    failRequest,
  } = useConversationStore();

  const settingsQuery = useQuery({
    queryKey: ["learner-settings"],
    queryFn: getLearnerSettings,
    retry: false,
  });

  const diagnosticsQuery = useQuery({
    queryKey: ["runtime-diagnostics"],
    queryFn: getRuntimeDiagnostics,
    enabled: import.meta.env.DEV,
    retry: false,
  });

  useEffect(() => {
    if (settingsQuery.data) setCefrLevel(settingsQuery.data.cefr_level);
  }, [settingsQuery.data, setCefrLevel]);

  const settingsMutation = useMutation({
    mutationFn: updateLearnerSettings,
    onSuccess: (settings) => {
      queryClient.setQueryData(["learner-settings"], settings);
      setCefrLevel(settings.cefr_level);
    },
  });

  const settingsError = settingsQuery.error ?? settingsMutation.error;

  const mutation = useMutation({
    mutationFn: async (payload: Parameters<typeof requestTutor>[0]) => {
      let activeSessionId = sessionId;
      if (!activeSessionId) {
        const session = await createSession(payload.mode, payload.scenario);
        activeSessionId = session.id;
        setSessionId(activeSessionId);
      }
      return requestTutor({ ...payload, session_id: activeSessionId });
    },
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
      scenario: scenario || undefined,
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
        <p className="eyebrow">Milestone 5 · Resilient conversation practice</p>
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

          {mode === "conversation" && (
            <div className="control-group scenario-control">
              <label htmlFor="scenario">Conversation scenario</label>
              <select
                id="scenario"
                value={scenario}
                onChange={(event) => setScenario(event.target.value)}
              >
                {scenarios.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>
            </div>
          )}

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

          <SettingsPanel
            settings={settingsQuery.data}
            loading={settingsQuery.isLoading}
            saving={settingsMutation.isPending}
            error={settingsError instanceof Error ? settingsError.message : null}
            onSave={(changes) => settingsMutation.mutate(changes)}
          />
        </aside>

        <div className="conversation-column">
          <SpeechControls
            speakingRate={settingsQuery.data?.preferred_speaking_rate}
            runtimeDiagnostics={diagnosticsQuery.data}
          />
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
                {status === "thinking"
                  ? "The local tutor is thinking…"
                  : sessionId
                    ? "Conversation history is saved locally"
                    : "Ready for your question"}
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
