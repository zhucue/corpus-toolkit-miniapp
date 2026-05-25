from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import AnalysisConfig, AnalysisResultMeta

ThesisSection = Literal[
    "introduction",
    "literature_review",
    "methodology",
    "results",
    "discussion",
    "conclusion",
]
PragmaticFunction = Literal[
    "hedging",
    "boosting",
    "reporting",
    "comparing",
    "defining",
    "exemplifying",
    "transitioning",
    "concluding",
]


class SentenceQuery(BaseModel):
    config: AnalysisConfig
    keyword: str | None = Field(None, min_length=1, max_length=50)
    section: ThesisSection | None = None
    function: PragmaticFunction | None = None
    functions: list[PragmaticFunction] = Field(default_factory=lambda: [])
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100, alias="pageSize")

    model_config = {"populate_by_name": True}


class SentenceItem(BaseModel):
    id: int
    text: str
    section: str
    functions: list[str]
    source_type: str = Field(serialization_alias="sourceType")
    source_label: str = Field(serialization_alias="sourceLabel")
    usage_note: str = Field(serialization_alias="usageNote")

    model_config = {"populate_by_name": True}


class SentenceListData(BaseModel):
    items: list[SentenceItem]
    total: int
    page: int
    page_size: int = Field(serialization_alias="pageSize")
    recommendations: list[SentenceItem] = Field(default_factory=lambda: [])
    meta: AnalysisResultMeta

    model_config = {"populate_by_name": True}
