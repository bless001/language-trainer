import { create } from "zustand";

import type { CefrLevel, TutorMode, TutorResponse } from "../types/tutor";

type ConversationStatus = "idle" | "thinking" | "error";

interface ConversationState {
  mode: TutorMode;
  cefrLevel: CefrLevel;
  status: ConversationStatus;
  learnerMessage: string;
  response: TutorResponse | null;
  error: string | null;
  setMode: (mode: TutorMode) => void;
  setCefrLevel: (level: CefrLevel) => void;
  startRequest: (message: string) => void;
  finishRequest: (response: TutorResponse) => void;
  failRequest: (message: string) => void;
}

export const useConversationStore = create<ConversationState>((set) => ({
  mode: "ask_tutor",
  cefrLevel: "A2",
  status: "idle",
  learnerMessage: "",
  response: null,
  error: null,
  setMode: (mode) => set({ mode }),
  setCefrLevel: (cefrLevel) => set({ cefrLevel }),
  startRequest: (learnerMessage) =>
    set({ learnerMessage, status: "thinking", response: null, error: null }),
  finishRequest: (response) => set({ response, status: "idle", error: null }),
  failRequest: (error) => set({ error, status: "error", response: null }),
}));

