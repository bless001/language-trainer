import json
from functools import lru_cache
from pathlib import Path

from app.domain.tutor_response import TutorMode, TutorRequest, TutorResponse
from app.providers.llm.base import ChatMessage

PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"

MODE_INSTRUCTIONS: dict[TutorMode, str] = {
    "ask_tutor": (
        "Answer the learner's German-language question directly, then add only the most useful "
        "example or clarification."
    ),
    "how_do_i_say": (
        "Give the most natural German expression first, mention register or a useful alternative "
        "when relevant, and invite the learner to say it."
    ),
    "correct_german": (
        "Acknowledge the intended meaning, show the corrected German, explain only the "
        "highest-value errors, and ask for a retry when appropriate."
    ),
    "conversation": (
        "Stay in character for the configured scenario. Briefly switch to coaching only after a "
        "meaningful learner error, then continue the role-play."
    ),
    "vocabulary": (
        "Explain the term simply, including register or nuance, one common collocation, "
        "and a natural German example."
    ),
}


@lru_cache
def load_system_prompt() -> str:
    return (PROMPTS_DIR / "system_prompt.md").read_text(encoding="utf-8").strip()


def build_messages(request: TutorRequest) -> list[ChatMessage]:
    context = {
        "mode": request.mode,
        "mode_instruction": MODE_INSTRUCTIONS[request.mode],
        "cefr_level": request.cefr_level,
        "scenario": request.scenario,
        "preferred_explanation_language": request.preferred_explanation_language,
        "correction_intensity": request.correction_intensity,
        "learner_message": request.message,
    }
    schema = TutorResponse.model_json_schema()
    user_content = (
        "Tutor turn context:\n"
        f"{json.dumps(context, ensure_ascii=False)}\n\n"
        "Return one JSON object matching this JSON Schema exactly:\n"
        f"{json.dumps(schema, ensure_ascii=False)}"
    )
    recent_messages: list[ChatMessage] = [
        {"role": turn.role, "content": turn.content} for turn in request.recent_turns[-10:]
    ]
    return [
        {"role": "system", "content": load_system_prompt()},
        *recent_messages,
        {"role": "user", "content": user_content},
    ]


def build_repair_messages(
    original_messages: list[ChatMessage], invalid_response: str
) -> list[ChatMessage]:
    clipped_response = invalid_response[:12_000]
    return [
        *original_messages,
        {"role": "assistant", "content": clipped_response},
        {
            "role": "user",
            "content": (
                "The previous response did not match the required schema. Repair it once. "
                "Return only the corrected JSON object, with no markdown or commentary."
            ),
        },
    ]
