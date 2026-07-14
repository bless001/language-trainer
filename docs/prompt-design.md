# Prompt Design

The tutor prompt defines a patient German tutor for English-speaking learners. It prioritizes the learner's actual question, level-appropriate Standard German, concise speech text, selective corrections, and a strict structured response.

Model output is validated against the backend `TutorResponse` model. One local repair attempt is allowed. A second failure produces a safe learner-facing fallback and records only non-sensitive technical details locally.

