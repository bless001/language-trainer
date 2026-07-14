import json

from app.domain.tutor_response import TutorRequest
from app.orchestrator.conversation_orchestrator import ConversationOrchestrator
from app.providers.llm.base import ChatMessage, ProviderReadiness, TutorModel


class QueueTutorModel(TutorModel):
    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.calls: list[list[ChatMessage]] = []

    async def generate(self, messages: list[ChatMessage]) -> str:
        self.calls.append(messages)
        return self.responses.pop(0)

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=True)


async def test_valid_response_does_not_request_repair() -> None:
    raw = json.dumps({"spoken_reply": "Hallo!", "german": "Hallo!"})
    provider = QueueTutorModel([raw])
    orchestrator = ConversationOrchestrator(provider)

    response = await orchestrator.respond(TutorRequest(message="Hello"))

    assert response.german == "Hallo!"
    assert len(provider.calls) == 1


async def test_invalid_response_is_repaired_once() -> None:
    repaired = json.dumps({"spoken_reply": "Guten Morgen.", "german": "Guten Morgen."})
    provider = QueueTutorModel(["not json", repaired])
    orchestrator = ConversationOrchestrator(provider)

    response = await orchestrator.respond(TutorRequest(message="Good morning"))

    assert response.german == "Guten Morgen."
    assert len(provider.calls) == 2
    assert "Repair it once" in provider.calls[1][-1]["content"]


async def test_second_invalid_response_uses_safe_plain_text_fallback() -> None:
    provider = QueueTutorModel(["Versuche: Guten Abend.", "still not json"])
    orchestrator = ConversationOrchestrator(provider)

    response = await orchestrator.respond(TutorRequest(message="Good evening"))

    assert response.german == "Versuche: Guten Abend."
    assert len(provider.calls) == 2


async def test_json_shaped_invalid_response_is_not_exposed() -> None:
    provider = QueueTutorModel(['{"secret":"raw model data"}', "also invalid"])
    orchestrator = ConversationOrchestrator(provider)

    response = await orchestrator.respond(TutorRequest(message="Hello"))

    assert response.german == "Bitte versuche es noch einmal."
    assert "secret" not in response.german
