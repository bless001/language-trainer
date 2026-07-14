class DeutschFlowError(Exception):
    """Base class for stable, learner-safe application errors."""

    code = "INTERNAL_ERROR"
    user_message = "Something went wrong. Please try again."


class LlmUnavailableError(DeutschFlowError):
    code = "LLM_UNAVAILABLE"
    user_message = (
        "The local tutor model is unavailable. Check the local model server and try again."
    )


class LlmInvalidResponseError(DeutschFlowError):
    code = "LLM_INVALID_RESPONSE"
    user_message = "The tutor response could not be understood. Please try again."


class DatabaseFailedError(DeutschFlowError):
    code = "DATABASE_FAILED"
    user_message = "The local learning history could not be saved. Please try again."
