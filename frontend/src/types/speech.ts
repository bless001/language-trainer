import type { TutorResponse } from "./tutor";

export type SpeechState =
  | "idle"
  | "listening"
  | "transcribing"
  | "thinking"
  | "cancelled"
  | "error";

export type SpeechServerEvent =
  | { type: "state"; state: SpeechState }
  | {
      type: "transcript_final";
      text: string;
      language: string;
      language_probability: number | null;
    }
  | { type: "tutor_response"; turn_id: string; payload: TutorResponse }
  | { type: "error"; code: string; message: string; recoverable: boolean };
