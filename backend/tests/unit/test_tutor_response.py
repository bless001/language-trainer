import pytest
from pydantic import ValidationError

from app.domain.tutor_response import TutorResponse


def test_tutor_response_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        TutorResponse.model_validate(
            {"spoken_reply": "Guten Tag.", "german": "Guten Tag.", "hidden_score": 0.9}
        )


def test_spoken_reply_rejects_urls() -> None:
    with pytest.raises(ValidationError, match="must not contain"):
        TutorResponse(
            spoken_reply="Mehr unter https://example.com",
            german="Guten Tag.",
        )


def test_empty_collections_are_supplied_by_default() -> None:
    response = TutorResponse(spoken_reply="Hallo!", german="Hallo!")

    assert response.corrections == []
    assert response.examples == []
    assert response.vocabulary == []
