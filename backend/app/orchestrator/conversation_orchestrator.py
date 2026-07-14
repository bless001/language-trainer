import logging

from pydantic import ValidationError

from app.core.errors import LlmInvalidResponseError
from app.domain.tutor_response import TutorRequest, TutorResponse
from app.providers.llm.base import TutorModel
from app.services.prompt_builder import build_messages, build_repair_messages

logger = logging.getLogger(__name__)


class ConversationOrchestrator:
    def __init__(self, tutor_model: TutorModel) -> None:
        self.tutor_model = tutor_model

    async def respond(self, request: TutorRequest) -> TutorResponse:
        messages = build_messages(request)
        raw_response = await self.tutor_model.generate(messages)
        try:
            return TutorResponse.model_validate_json(raw_response)
        except ValidationError:
            logger.warning("llm_response_validation_failed repair_attempt=1")

        repaired_response = await self.tutor_model.generate(
            build_repair_messages(messages, raw_response)
        )
        try:
            return TutorResponse.model_validate_json(repaired_response)
        except ValidationError:
            logger.error("llm_response_validation_failed repair_attempt=exhausted")
            return self._safe_fallback(raw_response)

    @staticmethod
    def _safe_fallback(raw_response: str) -> TutorResponse:
        plain = raw_response.strip().replace("```json", "").replace("```", "").strip()
        if not plain or plain.startswith(("{", "[")):
            plain = "Bitte versuche es noch einmal."
        plain = plain[:1000]
        try:
            return TutorResponse(spoken_reply=plain, german=plain)
        except ValidationError as exc:
            raise LlmInvalidResponseError from exc
