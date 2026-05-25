from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError, ErrorCode
from app.models import AnalysisProfile, Resource
from app.schemas.common import (
    AnalysisConfig,
    AnalysisResultMeta,
    MetaMethod,
    MetaProfile,
    MetaResource,
    MetaWarning,
)
from app.schemas.resource import ProfileItem, ResourceDetailData, ResourceItem


@dataclass(frozen=True)
class ResourceRecord:
    id: str
    name: str
    category: str
    language: str
    domain: str
    version: str
    authority: str
    citation: str
    description: str
    license: str
    status: str
    entry_count: int

    def to_item(self) -> ResourceItem:
        return ResourceItem(
            id=self.id,
            name=self.name,
            category=self.category,
            language=self.language,
            domain=self.domain,
            version=self.version,
            authority=self.authority,
            citation=self.citation,
            description=self.description,
            license=self.license,
            status=self.status,
            entry_count=self.entry_count,
        )

    def to_meta(self) -> MetaResource:
        return MetaResource(
            category=self.category,
            id=self.id,
            name=self.name,
            version=self.version,
            authority=self.authority,
        )


@dataclass(frozen=True)
class ProfileRecord:
    id: str
    name: str
    language: str
    domain: str
    description: str
    is_default: bool
    version: str
    resources_config: dict[str, str]
    status: str = "active"

    def to_item(self) -> ProfileItem:
        return ProfileItem(
            id=self.id,
            name=self.name,
            language=self.language,
            domain=self.domain,
            description=self.description,
            is_default=self.is_default,
            version=self.version,
            resources_config=self.resources_config,
            status=self.status,
        )

    def to_meta(self) -> MetaProfile:
        return MetaProfile(id=self.id, version=self.version, name=self.name)


RESOURCES: dict[str, ResourceRecord] = {
    "tok-jieba-default": ResourceRecord(
        "tok-jieba-default",
        "jieba默认模式",
        "tokenizer",
        "zh",
        "general",
        "1.0.0",
        "Sun, 2012. jieba中文分词",
        "jieba Chinese text segmentation project",
        "通用中文分词，精确模式",
        "MIT",
        "active",
        0,
    ),
    "tok-nltk-punkt": ResourceRecord(
        "tok-nltk-punkt",
        "英文正则分词",
        "tokenizer",
        "en",
        "general",
        "1.0.0",
        "Kiss & Strunk, 2006; simplified local tokenizer",
        "Kiss, T. & Strunk, J. (2006). Unsupervised multilingual sentence boundary detection.",
        "首期使用轻量正则分词，后续可替换为 NLTK Punkt",
        "Apache-2.0",
        "active",
        0,
    ),
    "sw-hit-cn": ResourceRecord(
        "sw-hit-cn",
        "中文基础停用词",
        "stopwords",
        "zh",
        "academic",
        "1.0.0",
        "HIT-SCIR 停用词表思想；首期内置小样本",
        "HIT Stopwords, HIT-SCIR",
        "首期用于演示的中文停用词集合",
        "research",
        "active",
        16,
    ),
    "sw-nltk-en": ResourceRecord(
        "sw-nltk-en",
        "英文基础停用词",
        "stopwords",
        "en",
        "academic",
        "1.0.0",
        "NLTK Stopwords Corpus 思想；首期内置小样本",
        "Bird et al. (2009). Natural Language Processing with Python.",
        "首期用于演示的英文停用词集合",
        "Apache-2.0",
        "active",
        29,
    ),
    "sw-none": ResourceRecord(
        "sw-none",
        "不使用停用词",
        "stopwords",
        "*",
        "general",
        "1.0.0",
        "用户显式选择",
        "",
        "保留全部词汇",
        "none",
        "active",
        0,
    ),
    "lem-none": ResourceRecord(
        "lem-none",
        "不做词形还原",
        "lemmatizer",
        "*",
        "general",
        "1.0.0",
        "用户显式选择",
        "",
        "保留原始词形",
        "none",
        "active",
        0,
    ),
    "rate-ttr-laufer1995": ResourceRecord(
        "rate-ttr-laufer1995",
        "Laufer & Nation TTR参考",
        "rating_standard",
        "en",
        "academic",
        "1.0.0",
        "Laufer & Nation, 1995",
        "Laufer, B. & Nation, P. (1995). Vocabulary size and use.",
        "用于首期词汇丰富度的参考区间",
        "citation-required",
        "active",
        3,
    ),
    "sb-ma-thesis": ResourceRecord(
        "sb-ma-thesis",
        "MA论文学术句库",
        "sentence_bank",
        "en",
        "academic",
        "1.0.0",
        "示例 MA 论文句库；首期演示数据",
        "Internal curated MA thesis sentence examples",
        "硕士论文常用学术表达",
        "internal",
        "active",
        8,
    ),
    "clean-academic-pdf": ResourceRecord(
        "clean-academic-pdf",
        "学术PDF清洗",
        "cleaning_rules",
        "zh",
        "academic",
        "1.0.0",
        "项目内置规则集",
        "Corpus Toolkit built-in cleaning rules",
        "从 PDF 提取的论文文本清洗规则",
        "internal",
        "active",
        6,
    ),
    "clean-web-text": ResourceRecord(
        "clean-web-text",
        "网页文本清洗",
        "cleaning_rules",
        "*",
        "general",
        "1.0.0",
        "项目内置规则集",
        "Corpus Toolkit built-in cleaning rules",
        "从网页抓取或复制文本时移除 HTML、URL、广告导航行等噪声",
        "internal",
        "active",
        8,
    ),
    "clean-ocr-post": ResourceRecord(
        "clean-ocr-post",
        "OCR后处理",
        "cleaning_rules",
        "*",
        "general",
        "1.0.0",
        "项目内置规则集",
        "Corpus Toolkit built-in cleaning rules",
        "处理 OCR 噪点字符、断字换行和常见连字问题",
        "internal",
        "active",
        8,
    ),
    "clean-social-media": ResourceRecord(
        "clean-social-media",
        "社交媒体清洗",
        "cleaning_rules",
        "zh",
        "general",
        "1.0.0",
        "项目内置规则集",
        "Corpus Toolkit built-in cleaning rules",
        "清理微博/小红书等文本中的链接、@提及、话题标签和转发标记",
        "internal",
        "active",
        8,
    ),
    "clean-minimal": ResourceRecord(
        "clean-minimal",
        "最小清洗",
        "cleaning_rules",
        "*",
        "general",
        "1.0.0",
        "项目内置规则集",
        "Corpus Toolkit built-in cleaning rules",
        "仅统一换行、移除控制字符并压缩多余空行",
        "internal",
        "active",
        3,
    ),
}


PROFILES: dict[str, ProfileRecord] = {
    "profile-en-academic": ProfileRecord(
        "profile-en-academic",
        "英文学术默认",
        "en",
        "academic",
        "适合英文论文和学术写作文本的默认分析模板",
        True,
        "1.0.0",
        {
            "tokenizer": "tok-nltk-punkt",
            "stopwords": "sw-nltk-en",
            "lemmatizer": "lem-none",
            "ratingStandard": "rate-ttr-laufer1995",
            "sentenceBank": "sb-ma-thesis",
            "cleaningRules": "clean-academic-pdf",
        },
    ),
    "profile-en-general": ProfileRecord(
        "profile-en-general",
        "英文通用默认",
        "en",
        "general",
        "适合快速查看英文文本原始分布",
        False,
        "1.0.0",
        {
            "tokenizer": "tok-nltk-punkt",
            "stopwords": "sw-none",
            "lemmatizer": "lem-none",
            "sentenceBank": "sb-ma-thesis",
            "cleaningRules": "clean-minimal",
        },
    ),
    "profile-zh-academic": ProfileRecord(
        "profile-zh-academic",
        "中文学术默认",
        "zh",
        "academic",
        "适合中文论文和学术文本的默认分析模板",
        True,
        "1.0.0",
        {
            "tokenizer": "tok-jieba-default",
            "stopwords": "sw-hit-cn",
            "lemmatizer": "lem-none",
            "cleaningRules": "clean-academic-pdf",
        },
    ),
}


def list_profiles(language: str | None = None, domain: str | None = None) -> list[ProfileItem]:
    records = PROFILES.values()
    if language:
        records = [record for record in records if record.language == language]
    if domain:
        records = [record for record in records if record.domain == domain]
    return [record.to_item() for record in records if record.status == "active"]


async def list_profiles_from_db(
    session: AsyncSession,
    language: str | None = None,
    domain: str | None = None,
) -> list[ProfileItem]:
    statement = select(AnalysisProfile).where(AnalysisProfile.status == "active")
    if language:
        statement = statement.where(AnalysisProfile.language == language)
    if domain:
        statement = statement.where(AnalysisProfile.domain == domain)
    result = await session.execute(statement.order_by(AnalysisProfile.id))
    return [
        ProfileItem(
            id=profile.id,
            name=profile.name,
            language=profile.language,
            domain=profile.domain,
            description=profile.description,
            is_default=profile.is_default,
            version=profile.version,
            resources_config=profile.resources_config,
            status=profile.status,
        )
        for profile in result.scalars().all()
    ]


def list_resources(
    category: str | None = None,
    language: str | None = None,
    domain: str | None = None,
    status: str = "active",
) -> list[ResourceItem]:
    records = RESOURCES.values()
    if category:
        records = [record for record in records if record.category == category]
    if language:
        records = [record for record in records if record.language in {language, "*"}]
    if domain:
        records = [record for record in records if record.domain in {domain, "general"}]
    return [record.to_item() for record in records if record.status == status]


async def list_resources_from_db(
    session: AsyncSession,
    category: str | None = None,
    language: str | None = None,
    domain: str | None = None,
    status: str = "active",
) -> list[ResourceItem]:
    statement = select(Resource).where(Resource.status == status)
    if category:
        statement = statement.where(Resource.category == category)
    if language:
        statement = statement.where(Resource.language.in_([language, "*"]))
    if domain:
        statement = statement.where(Resource.domain.in_([domain, "general"]))
    result = await session.execute(statement.order_by(Resource.id))
    return [
        ResourceItem(
            id=resource.id,
            name=resource.name,
            category=resource.category,
            language=resource.language,
            domain=resource.domain,
            version=resource.version,
            authority=resource.authority,
            citation=resource.citation,
            description=resource.description,
            license=resource.license,
            status=resource.status,
            entry_count=resource.entry_count,
        )
        for resource in result.scalars().all()
    ]


def get_resource(resource_id: str) -> ResourceRecord:
    resource = RESOURCES.get(resource_id)
    if resource is None:
        raise BusinessError(ErrorCode.RESOURCE_NOT_FOUND, f"resource not found: {resource_id}")
    return resource


def get_resource_detail(resource_id: str) -> ResourceDetailData:
    resource = get_resource(resource_id)
    return ResourceDetailData(**resource.to_item().model_dump())


async def get_resource_detail_from_db(
    session: AsyncSession, resource_id: str
) -> ResourceDetailData:
    resource = await session.get(Resource, resource_id)
    if resource is None:
        raise BusinessError(ErrorCode.RESOURCE_NOT_FOUND, f"resource not found: {resource_id}")
    return ResourceDetailData(
        id=resource.id,
        name=resource.name,
        category=resource.category,
        language=resource.language,
        domain=resource.domain,
        version=resource.version,
        authority=resource.authority,
        citation=resource.citation,
        description=resource.description,
        license=resource.license,
        status=resource.status,
        entry_count=resource.entry_count,
        replacement_suggestions=resource.replacement_suggestions,
    )


def resolve_profile(config: AnalysisConfig) -> ProfileRecord:
    if config.profile is not None:
        profile = PROFILES.get(config.profile.id)
        if profile is None:
            raise BusinessError(
                ErrorCode.PROFILE_NOT_FOUND,
                f"profile not found: {config.profile.id}",
            )
        return profile

    for profile in PROFILES.values():
        if (
            profile.language == config.language
            and profile.is_default
            and profile.status == "active"
        ):
            return profile

    raise BusinessError(
        ErrorCode.PROFILE_NOT_FOUND,
        f"default profile not found: {config.language}",
    )


def resolve_resource_ids(config: AnalysisConfig) -> dict[str, str]:
    profile = resolve_profile(config)
    resolved = dict(profile.resources_config)
    overrides = config.resources
    if overrides.tokenizer:
        resolved["tokenizer"] = overrides.tokenizer.id
    if overrides.stopwords:
        resolved["stopwords"] = overrides.stopwords.id
    if overrides.lemmatizer:
        resolved["lemmatizer"] = overrides.lemmatizer.id
    if overrides.reference_frequency:
        resolved["referenceFrequency"] = overrides.reference_frequency.id
    if overrides.sentence_bank:
        resolved["sentenceBank"] = overrides.sentence_bank.id
    if overrides.cleaning_rules:
        resolved["cleaningRules"] = overrides.cleaning_rules.id
    if overrides.rating_standard:
        resolved["ratingStandard"] = overrides.rating_standard.id
    for resource_id in resolved.values():
        get_resource(resource_id)
    return resolved


def build_meta(
    config: AnalysisConfig,
    method: MetaMethod,
    warnings: list[MetaWarning] | None = None,
    categories: list[str] | None = None,
) -> AnalysisResultMeta:
    profile = resolve_profile(config)
    resource_ids = resolve_resource_ids(config)
    resources: list[MetaResource] = []
    for category_key, resource_id in resource_ids.items():
        resource = get_resource(resource_id)
        if categories is None or resource.category in categories or category_key in categories:
            resources.append(resource.to_meta())
    return AnalysisResultMeta(
        profile=profile.to_meta(),
        resources=resources,
        method=method,
        warnings=warnings or [],
    )
