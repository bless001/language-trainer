import type { ApiErrorPayload, TutorRequest, TutorResponse } from "../types/tutor";

export class TutorApiError extends Error {
  constructor(
    message: string,
    public readonly code: string = "REQUEST_FAILED",
  ) {
    super(message);
    this.name = "TutorApiError";
  }
}

export async function requestTutor(payload: TutorRequest): Promise<TutorResponse> {
  let response: Response;
  try {
    response = await fetch("/api/v1/tutor/respond", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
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
  return (await response.json()) as TutorResponse;
}

