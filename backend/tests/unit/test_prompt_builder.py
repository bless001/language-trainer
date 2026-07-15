import pytest

from app.domain.tutor_response import TutorMode, TutorRequest
from app.services.prompt_builder import build_messages


def test_prompt_includes_level_mode_and_learner_message() -> None:
    messages = build_messages(
        TutorRequest(
            message="Why is it mit meinem Freund?",
            mode="ask_tutor",
            cefr_level="B1",
        )
    )

    assert messages[0]["role"] == "system"
    assert "patient German language tutor" in messages[0]["content"]
    assert '"cefr_level": "B1"' in messages[1]["content"]
    assert '"correction_intensity": "balanced"' in messages[1]["content"]
    assert "Why is it mit meinem Freund?" in messages[1]["content"]
    assert "spoken_reply" in messages[1]["content"]


def test_prompt_keeps_only_ten_most_recent_turns() -> None:
    messages = build_messages(
        TutorRequest(
            message="Continue",
            recent_turns=[
                {"role": "user" if index % 2 == 0 else "assistant", "content": f"turn-{index}"}
                for index in range(12)
            ],
        )
    )

    assert len(messages) == 12  # system + 10 recent turns + current request
    recent_contents = [message["content"] for message in messages[1:-1]]
    assert "turn-0" not in recent_contents
    assert "turn-1" not in recent_contents
    assert messages[1]["content"] == "turn-2"
    assert messages[-2]["content"] == "turn-11"


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("ask_tutor", "Answer the learner's German-language question directly"),
        ("how_do_i_say", "most natural German expression first"),
        ("correct_german", "show the corrected German"),
        ("conversation", "Stay in character"),
        ("vocabulary", "one common collocation"),
    ],
)
def test_each_mode_adds_specific_tutor_behavior(mode: TutorMode, expected: str) -> None:
    messages = build_messages(TutorRequest(message="Bitte hilf mir.", mode=mode, scenario="doctor"))
    assert expected in messages[-1]["content"]
    assert '"scenario": "doctor"' in messages[-1]["content"]
