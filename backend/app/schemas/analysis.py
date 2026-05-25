from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import AnalysisConfig, AnalysisResultMeta


class BaseAnalysisRequest(BaseModel):
    api_version: str = Field("v1", alias="apiVersion")
    request_id: str | None = Field(None, alias="requestId")

    model_config = {"populate_by_name": True}


class WordFrequencyRequest(BaseAnalysisRequest):
    text: str = Field(..., min_length=10, max_length=5000)
    config: AnalysisConfig
    top_n: Literal[20, 50, 100, 200] = Field(50, alias="topN")
    include_ngrams: bool = Field(False, alias="includeNgrams")
    ngram_size: Literal[2, 3] = Field(2, alias="ngramSize")


class WordFrequencyItem(BaseModel):
    token: str
    count: int
    frequency: float


class WordFrequencySummary(BaseModel):
    total_tokens: int = Field(serialization_alias="totalTokens")
    total_types: int = Field(serialization_alias="totalTypes")

    model_config = {"populate_by_name": True}


class WordFrequencyData(BaseModel):
    summary: WordFrequencySummary
    items: list[WordFrequencyItem]
    meta: AnalysisResultMeta


class NgramRequest(BaseAnalysisRequest):
    text: str = Field(..., min_length=10, max_length=5000)
    config: AnalysisConfig
    n: Literal[2, 3, 4]
    top_n: int = Field(50, ge=1, le=200, alias="topN")
    sort_by: Literal["frequency", "alphabetical"] = Field("frequency", alias="sortBy")


class NgramItem(BaseModel):
    ngram: str
    count: int
    frequency: float


class NgramData(BaseModel):
    n: int
    total_ngrams: int = Field(serialization_alias="totalNgrams")
    items: list[NgramItem]
    meta: AnalysisResultMeta

    model_config = {"populate_by_name": True}


class LexicalDiversityRequest(BaseAnalysisRequest):
    text: str = Field(..., min_length=50, max_length=10000)
    config: AnalysisConfig
    metrics: list[Literal["ttr", "sttr", "mtld", "mattr"]] = Field(
        default_factory=lambda: ["ttr", "sttr", "mtld", "mattr"]
    )
    compare_text: str | None = Field(None, min_length=50, max_length=10000, alias="compareText")


class LexicalMetrics(BaseModel):
    ttr: float | None = None
    sttr: float | None = None
    mtld: float | None = None
    mattr: float | None = None


class InterpretationNote(BaseModel):
    metric: str
    rating: str | None = None
    message: str


class LexicalInterpretation(BaseModel):
    notes: list[InterpretationNote]


class LexicalDiversityData(BaseModel):
    summary: WordFrequencySummary
    metrics: LexicalMetrics
    compare_metrics: LexicalMetrics | None = Field(None, serialization_alias="compareMetrics")
    interpretation: LexicalInterpretation
    meta: AnalysisResultMeta

    model_config = {"populate_by_name": True}


class DirectLLInput(BaseModel):
    freq_corpus1: int = Field(..., ge=0, alias="freqCorpus1")
    size_corpus1: int = Field(..., ge=1, alias="sizeCorpus1")
    freq_corpus2: int = Field(..., ge=0, alias="freqCorpus2")
    size_corpus2: int = Field(..., ge=1, alias="sizeCorpus2")

    model_config = {"populate_by_name": True}


class TextLLInput(BaseModel):
    text_corpus1: str = Field(..., min_length=10, max_length=5000, alias="textCorpus1")
    text_corpus2: str = Field(..., min_length=10, max_length=5000, alias="textCorpus2")
    config: AnalysisConfig

    model_config = {"populate_by_name": True}


class LogLikelihoodRequest(BaseAnalysisRequest):
    mode: Literal["direct", "text"]
    input: DirectLLInput | TextLLInput
    top_n: int = Field(50, ge=1, le=200, alias="topN")

    @model_validator(mode="after")
    def validate_mode_input(self) -> "LogLikelihoodRequest":
        if self.mode == "direct" and not isinstance(self.input, DirectLLInput):
            raise ValueError("direct mode requires direct input")
        if self.mode == "text" and not isinstance(self.input, TextLLInput):
            raise ValueError("text mode requires text input")
        return self


class LogLikelihoodItem(BaseModel):
    word: str
    freq_corpus1: int = Field(serialization_alias="freqCorpus1")
    freq_corpus2: int = Field(serialization_alias="freqCorpus2")
    ll: float
    significance: str
    direction: str
    effect_size: float = Field(serialization_alias="effectSize")

    model_config = {"populate_by_name": True}


class LogLikelihoodData(BaseModel):
    items: list[LogLikelihoodItem]
    meta: AnalysisResultMeta | None = None


class CleanRequest(BaseAnalysisRequest):
    text: str = Field(..., min_length=1, max_length=50000)
    config: AnalysisConfig
    rules: list[str] | None = None
    order_id: int | None = Field(None, alias="orderId")


class CleanStats(BaseModel):
    removed_chars: int = Field(serialization_alias="removedChars")
    removed_lines: int = Field(serialization_alias="removedLines")
    rules_applied: list[str] = Field(serialization_alias="rulesApplied")

    model_config = {"populate_by_name": True}


class CleanData(BaseModel):
    cleaned_text: str = Field(serialization_alias="cleanedText")
    stats: CleanStats
    meta: AnalysisResultMeta

    model_config = {"populate_by_name": True}
