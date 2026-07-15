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
  | {
      type: "diagnostics";
      sample_rate: 16000;
      last_language: string;
      correlation_id: string;
      latencies: {
        audio_duration_ms: number;
        vad_end_detection_ms: number;
        asr_latency_ms: number;
        llm_first_token_ms: number | null;
        llm_total_latency_ms: number;
        tts_first_audio_ms: number | null;
        tts_total_latency_ms: number | null;
        end_to_end_latency_ms: number;
      };
    }
  | {
      type: "error";
      code: string;
      message: string;
      recoverable: boolean;
      correlation_id?: string | null;
    };
