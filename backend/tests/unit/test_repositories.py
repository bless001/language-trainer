from app.core.config import Settings
from app.db.session import create_database, initialize_database
from app.domain.tutor_response import TutorRequest, TutorResponse
from app.repositories.conversation import ConversationRepository
from app.repositories.learner_profile import LearnerProfileRepository


async def test_profile_defaults_and_conversation_transaction() -> None:
    settings = Settings(_env_file=None, database_url="sqlite+aiosqlite:///:memory:")
    engine, session_factory = create_database(settings)
    await initialize_database(engine, session_factory, settings.database_url)

    async with session_factory() as session:
        profile_repository = LearnerProfileRepository(session)
        profile = await profile_repository.get()
        assert profile is not None
        assert profile.cefr_level == "A2"
        assert profile.correction_intensity == "balanced"

        repository = ConversationRepository(session)
        conversation = await repository.create_session("ask_tutor", None)
        conversation_id = conversation.id
        await repository.add_exchange(
            conversation_id,
            TutorRequest(message="What does allerdings mean?"),
            TutorResponse(spoken_reply="Allerdings.", german="Allerdings."),
            llm_latency_ms=25,
        )
        await session.commit()

    async with session_factory() as session:
        turns = await ConversationRepository(session).list_turns(conversation_id)

    assert len(turns) == 2
    assert turns[0].sequence_number == 1
    assert turns[1].sequence_number == 2
    assert turns[1].display_payload_json is not None
    await engine.dispose()
