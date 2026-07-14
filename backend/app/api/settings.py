from fastapi import APIRouter, Request

from app.db.session import SessionFactory
from app.repositories.learner_profile import LearnerProfileRepository
from app.schemas.settings import LearnerSettingsPatch, LearnerSettingsResponse

router = APIRouter(tags=["settings"])


@router.get("/settings", response_model=LearnerSettingsResponse)
async def get_settings(request: Request) -> LearnerSettingsResponse:
    session_factory: SessionFactory = request.app.state.session_factory
    async with session_factory() as session:
        profile = await LearnerProfileRepository(session).get_or_create_default()
        await session.commit()
        return LearnerSettingsResponse.model_validate(profile)


@router.patch("/settings", response_model=LearnerSettingsResponse)
async def update_settings(
    payload: LearnerSettingsPatch, request: Request
) -> LearnerSettingsResponse:
    session_factory: SessionFactory = request.app.state.session_factory
    async with session_factory() as session:
        profile = await LearnerProfileRepository(session).update(
            payload.model_dump(exclude_none=True)
        )
        await session.commit()
        await session.refresh(profile)
        return LearnerSettingsResponse.model_validate(profile)
