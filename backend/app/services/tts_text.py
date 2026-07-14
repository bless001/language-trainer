import re

from app.domain.tutor_response import TutorResponse

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def select_german_tts_text(response: TutorResponse) -> str:
    """Select learner-facing German only; never read English explanations aloud."""
    candidates = [response.spoken_reply]
    if response.follow_up_question:
        candidates.append(response.follow_up_question)
    selected: list[str] = []
    for candidate in candidates:
        normalized = " ".join(candidate.split())
        if normalized and normalized.casefold() not in {value.casefold() for value in selected}:
            selected.append(normalized)
    return " ".join(selected)


def split_tts_sentences(text: str, max_chars: int = 300) -> tuple[str, ...]:
    """Split at German sentence punctuation, with a safe long-sentence fallback."""
    normalized = " ".join(text.split())
    if not normalized:
        return ()
    chunks: list[str] = []
    for sentence in _SENTENCE_END.split(normalized):
        remaining = sentence.strip()
        while len(remaining) > max_chars:
            split_at = remaining.rfind(" ", 0, max_chars + 1)
            if split_at <= 0:
                split_at = max_chars
            chunks.append(remaining[:split_at].strip())
            remaining = remaining[split_at:].strip()
        if remaining:
            chunks.append(remaining)
    return tuple(chunks)
