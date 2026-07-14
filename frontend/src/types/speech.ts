import type { TutorResponse } from "./tutor";

export type SpeechState =
  | "idle"
  | "listening"
  | "transcribing"
  | "thinking"
  | "synthesizing"
  | "speaking"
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
  | {
      type: "audio_start";
      content_type: "audio/wav";
      sample_rate: number;
      chunk_index: number;
      is_last: boolean;
    }
  | { type: "audio_end"; chunk_index: number }
  | { type: "error"; code: string; message: string; recoverable: boolean };
