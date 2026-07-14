import { create } from "zustand";

import type { CefrLevel, TutorMode, TutorResponse } from "../types/tutor";

type ConversationStatus =
  | "idle"
  | "connecting"
  | "listening"
  | "transcribing"
  | "thinking"
  | "synthesizing"
  | "speaking"
  | "cancelled"
  | "error";

interface ConversationState {
  mode: TutorMode;
  cefrLevel: CefrLevel;
  status: ConversationStatus;
  learnerMessage: string;
  sessionId: string | null;
  response: TutorResponse | null;
  error: string | null;
  setMode: (mode: TutorMode) => void;
  setCefrLevel: (level: CefrLevel) => void;
  setSessionId: (sessionId: string) => void;
  setStatus: (status: ConversationStatus) => void;
  startSpeech: () => void;
  setTranscript: (message: string) => void;
  startRequest: (message: string) => void;
  finishRequest: (response: TutorResponse) => void;
  failRequest: (message: string) => void;
}

export const useConversationStore = create<ConversationState>((set) => ({
  mode: "ask_tutor",
  cefrLevel: "A2",
  status: "idle",
  learnerMessage: "",
  sessionId: null,
  response: null,
  error: null,
  setMode: (mode) => set({ mode, sessionId: null }),
  setCefrLevel: (cefrLevel) => set({ cefrLevel }),
  setSessionId: (sessionId) => set({ sessionId }),
  setStatus: (status) => set({ status }),
  startSpeech: () =>
    set({ learnerMessage: "", status: "connecting", response: null, error: null }),
  setTranscript: (learnerMessage) => set({ learnerMessage, error: null }),
  startRequest: (learnerMessage) =>
    set({ learnerMessage, status: "thinking", response: null, error: null }),
  finishRequest: (response) => set({ response, status: "idle", error: null }),
  failRequest: (error) => set({ error, status: "error", response: null }),
}));
