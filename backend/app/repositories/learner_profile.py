from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import LearnerProfileModel

DEFAULT_PROFILE_ID = "local-learner"


class LearnerProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self) -> LearnerProfileModel | None:
        result = await self.session.execute(
            select(LearnerProfileModel).where(LearnerProfileModel.id == DEFAULT_PROFILE_ID)
        )
        return result.scalar_one_or_none()

    async def get_or_create_default(self) -> LearnerProfileModel:
        profile = await self.get()
        if profile is not None:
            return profile
        profile = LearnerProfileModel(
            id=DEFAULT_PROFILE_ID,
            native_language="en",
            target_language="de",
            cefr_level="A2",
            preferred_explanation_language="en",
            preferred_speaking_rate=0.92,
            correction_intensity="balanced",
            interests=[],
        )
        self.session.add(profile)
        await self.session.flush()
        return profile

    async def update(self, changes: dict[str, Any]) -> LearnerProfileModel:
        profile = await self.get_or_create_default()
        for field, value in changes.items():
            setattr(profile, field, value)
        await self.session.flush()
        return profile
