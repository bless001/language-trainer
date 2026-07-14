export type TutorMode =
  | "ask_tutor"
  | "how_do_i_say"
  | "correct_german"
  | "conversation"
  | "vocabulary";

export type CefrLevel = "A1" | "A2" | "B1" | "B2";

export interface TutorRequest {
  message: string;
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

