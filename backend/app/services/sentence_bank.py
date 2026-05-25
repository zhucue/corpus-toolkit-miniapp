from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Sentence
from app.schemas.common import MetaMethod
from app.schemas.sentence import SentenceItem, SentenceListData, SentenceQuery
from app.services.resource_catalog import build_meta, resolve_resource_ids


@dataclass(frozen=True)
class SentenceRecord:
    id: int
    text: str
    section: str
    functions: list[str]
    source_type: str
    source_label: str
    usage_note: str

    def to_item(self) -> SentenceItem:
        return SentenceItem(
            id=self.id,
            text=self.text,
            section=self.section,
            functions=self.functions,
            source_type=self.source_type,
            source_label=self.source_label,
            usage_note=self.usage_note,
        )


SENTENCES = [
    SentenceRecord(
        1,
        (
            "Previous studies have suggested that learner autonomy is shaped "
            "by institutional context."
        ),
        "literature_review",
        ["reporting", "hedging"],
        "MA论文",
        "MA-thesis-sample-01",
        "用于谨慎概述已有研究结论。",
    ),
    SentenceRecord(
        2,
        (
            "This study aims to examine how feedback practices influence "
            "academic writing development."
        ),
        "introduction",
        ["defining"],
        "MA论文",
        "MA-thesis-sample-02",
        "用于介绍研究目的。",
    ),
    SentenceRecord(
        3,
        (
            "The findings indicate a significant relationship between revision "
            "frequency and textual quality."
        ),
        "results",
        ["reporting", "boosting"],
        "MA论文",
        "MA-thesis-sample-03",
        "用于报告主要发现。",
    ),
    SentenceRecord(
        4,
        (
            "In contrast to earlier accounts, the present analysis foregrounds "
            "genre-specific variation."
        ),
        "discussion",
        ["comparing"],
        "DA论文",
        "DA-thesis-sample-01",
        "用于对比当前研究和已有解释。",
    ),
    SentenceRecord(
        5,
        (
            "For example, students frequently used hedging devices when "
            "interpreting quantitative results."
        ),
        "discussion",
        ["exemplifying"],
        "MA论文",
        "MA-thesis-sample-04",
        "用于举例说明。",
    ),
    SentenceRecord(
        6,
        "Overall, these results contribute to a more nuanced understanding of academic discourse.",
        "conclusion",
        ["concluding"],
        "DA论文",
        "DA-thesis-sample-02",
        "用于总结研究贡献。",
    ),
    SentenceRecord(
        7,
        "The data were coded independently by two researchers before disagreements were resolved.",
        "methodology",
        ["reporting"],
        "MA论文",
        "MA-thesis-sample-05",
        "用于描述研究过程。",
    ),
    SentenceRecord(
        8,
        (
            "Furthermore, the analysis reveals several transitions between "
            "personal stance and disciplinary voice."
        ),
        "results",
        ["transitioning", "reporting"],
        "DA论文",
        "DA-thesis-sample-03",
        "用于承接并报告进一步发现。",
    ),
]


def _to_item(sentence: Sentence) -> SentenceItem:
    return SentenceItem(
        id=sentence.id,
        text=sentence.text,
        section=sentence.section,
        functions=sentence.functions,
        source_type=sentence.source_type,
        source_label=sentence.source_label,
        usage_note=sentence.usage_note,
    )


async def query_sentences(session: AsyncSession, query: SentenceQuery) -> SentenceListData:
    resource_ids = resolve_resource_ids(query.config)
    sentence_bank_id = resource_ids.get("sentenceBank", "sb-ma-thesis")
    filters = [Sentence.resource_id == sentence_bank_id]
    if query.keyword:
        pattern = f"%{query.keyword.lower()}%"
        filters.append(
            or_(
                func.lower(Sentence.text).like(pattern),
                func.lower(Sentence.usage_note).like(pattern),
            )
        )
    if query.section:
        filters.append(Sentence.section == query.section)
    functions = list(query.functions)
    if query.function:
        functions.append(query.function)

    result = await session.execute(select(Sentence).where(*filters).order_by(Sentence.id))
    records = list(result.scalars().all())
    if functions:
        wanted = set(functions)
        records = [record for record in records if wanted.intersection(record.functions)]

    total = len(records)
    start = (query.page - 1) * query.page_size
    end = start + query.page_size
    items = [_to_item(record) for record in records[start:end]]
    recommendations_result = await session.execute(
        select(Sentence)
        .where(Sentence.resource_id == sentence_bank_id)
        .order_by(Sentence.id)
        .limit(3)
    )
    recommendations = (
        []
        if items
        else [_to_item(record) for record in recommendations_result.scalars()]
    )
    meta = build_meta(
        query.config,
        MetaMethod(
            summary="按关键词、论文章节和语用功能检索结构化学术句库。",
            filtering="句库资源由分析配置中的 sentenceBank 决定。",
            calculation="关键词采用大小写不敏感的模糊匹配。",
        ),
        categories=["sentence_bank"],
    )
    return SentenceListData(
        items=items,
        total=total,
        page=query.page,
        page_size=query.page_size,
        recommendations=recommendations,
        meta=meta,
    )
