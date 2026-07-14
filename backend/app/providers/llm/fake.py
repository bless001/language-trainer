import json

from app.domain.tutor_response import TutorResponse
from app.providers.llm.base import ChatMessage, ProviderReadiness, TutorModel


class FakeTutorModel(TutorModel):
    """Deterministic local provider for development and automated tests."""

    async def generate(self, messages: list[ChatMessage]) -> str:
        _ = messages
        response = TutorResponse(
            spoken_reply="Gern. Auf Deutsch sagt man: Ich wohne seit zwei Jahren hier.",
            german="Ich wohne seit zwei Jahren hier.",
            english_explanation=(
                "Use seit with the present tense for an action that started in the past "
                "and is still continuing."
            ),
            examples=[
                {
                    "german": "Ich arbeite seit drei Monaten hier.",
                    "english": "I have been working here for three months.",
                }
            ],
            vocabulary=[{"term": "seit", "meaning": "since or for"}],
            follow_up_question="Möchtest du den Satz selbst wiederholen?",
        )
        return json.dumps(response.model_dump(), ensure_ascii=False)

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=True)
