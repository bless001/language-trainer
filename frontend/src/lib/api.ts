import type {
  ApiErrorPayload,
  ConversationSession,
  LearnerSettings,
  LearnerSettingsPatch,
  RuntimeDiagnostics,
  TutorMode,
  TutorRequest,
  TutorResponse,
} from "../types/tutor";

export class TutorApiError extends Error {
  constructor(
    message: string,
    public readonly code: string = "REQUEST_FAILED",
  ) {
    super(message);
    this.name = "TutorApiError";
  }
}

async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    throw new TutorApiError(
      "The local tutor service could not be reached. Start the backend and try again.",
      "BACKEND_UNAVAILABLE",
    );
  }

  if (!response.ok) {
    const error = (await response.json().catch(() => ({}))) as ApiErrorPayload;
    throw new TutorApiError(
      error.message ?? "The local tutor could not answer. Please try again.",
      error.code,
    );
  }
  return (await response.json()) as T;
}

export function requestTutor(payload: TutorRequest): Promise<TutorResponse> {
  return apiRequest<TutorResponse>("/api/v1/tutor/respond", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function createSession(
  mode: TutorMode,
  scenario?: string | null,
): Promise<ConversationSession> {
  return apiRequest<ConversationSession>("/api/v1/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mode, scenario: scenario || null }),
  });
}

export function getRuntimeDiagnostics(): Promise<RuntimeDiagnostics> {
  return apiRequest<RuntimeDiagnostics>("/api/v1/diagnostics");
}

export function getLearnerSettings(): Promise<LearnerSettings> {
  return apiRequest<LearnerSettings>("/api/v1/settings");
}

export function updateLearnerSettings(
  changes: LearnerSettingsPatch,
): Promise<LearnerSettings> {
  return apiRequest<LearnerSettings>("/api/v1/settings", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(changes),
  });
}
