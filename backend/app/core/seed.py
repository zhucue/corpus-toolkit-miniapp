from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AnalysisProfile, Resource, Sentence
from app.services.resource_catalog import PROFILES, RESOURCES
from app.services.sentence_bank import SENTENCES


async def seed_database(session: AsyncSession) -> None:
    now = datetime.now(UTC)
    _ = now

    for source in RESOURCES.values():
        existing = await session.get(Resource, source.id)
        if existing is None:
            session.add(
                Resource(
                    id=source.id,
                    name=source.name,
                    category=source.category,
                    language=source.language,
                    domain=source.domain,
                    version=source.version,
                    authority=source.authority,
                    citation=source.citation,
                    description=source.description,
                    license=source.license,
                    status=source.status,
                    entry_count=source.entry_count,
                    replacement_suggestions=[],
                )
            )

    for source in PROFILES.values():
        existing = await session.get(AnalysisProfile, source.id)
        if existing is None:
            session.add(
                AnalysisProfile(
                    id=source.id,
                    name=source.name,
                    language=source.language,
                    domain=source.domain,
                    description=source.description,
                    is_default=source.is_default,
                    version=source.version,
                    resources_config=source.resources_config,
                    status=source.status,
                )
            )

    has_sentences = (await session.execute(select(Sentence.id).limit(1))).scalar_one_or_none()
    if has_sentences is None:
        for source in SENTENCES:
            session.add(
                Sentence(
                    id=source.id,
                    text=source.text,
                    section=source.section,
                    functions=source.functions,
                    source_type=source.source_type,
                    source_label=source.source_label,
                    usage_note=source.usage_note,
                    resource_id="sb-ma-thesis",
                )
            )

    await session.commit()


async def initialize_database(session: AsyncSession) -> None:
    await seed_database(session)
