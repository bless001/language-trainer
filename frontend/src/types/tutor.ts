export type TutorMode =
  | "ask_tutor"
  | "how_do_i_say"
  | "correct_german"
  | "conversation"
  | "vocabulary";

export type CefrLevel = "A1" | "A2" | "B1" | "B2";

export interface TutorRequest {
  message: string;
  session_id?: string;
  mode: TutorMode;
  cefr_level: CefrLevel;
  scenario?: string;
  preferred_explanation_language: "en" | "de";
}

export interface Correction {
  original: string;
  corrected: string;
  explanation: string;
}

export interface TutorExample {
  german: string;
  english: string;
}

export interface VocabularyItem {
  term: string;
  meaning: string;
}

export interface TutorResponse {
  spoken_reply: string;
  german: string;
  english_explanation: string | null;
  corrections: Correction[];
  examples: TutorExample[];
  vocabulary: VocabularyItem[];
  follow_up_question: string | null;
}

export interface ApiErrorPayload {
  code?: string;
  message?: string;
}

export type CorrectionIntensity = "gentle" | "balanced" | "strict";

export interface LearnerSettings {
  id: string;
  native_language: string;
  target_language: string;
  cefr_level: CefrLevel;
  preferred_explanation_language: "en" | "de";
  preferred_speaking_rate: number;
  correction_intensity: CorrectionIntensity;
  interests: string[];
  created_at: string;
  updated_at: string;
}

export interface LearnerSettingsPatch {
  cefr_level?: CefrLevel;
  preferred_explanation_language?: "en" | "de";
  preferred_speaking_rate?: number;
  correction_intensity?: CorrectionIntensity;
  interests?: string[];
}

export interface ConversationSession {
  id: string;
  mode: TutorMode;
  scenario: string | null;
  started_at: string;
  ended_at: string | null;
}

export interface ProviderDiagnostic {
  provider: string;
  model: string;
  execution: string;
}

export interface RuntimeDiagnostics {
  offline_mode: boolean;
  sample_rate: number;
  providers: Record<string, ProviderDiagnostic>;
}
