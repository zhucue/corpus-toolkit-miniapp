from typing import Literal

from pydantic import BaseModel, Field, model_validator

Language = Literal["zh", "en"]
ResourceCategory = Literal[
    "tokenizer",
    "stopwords",
    "lemmatizer",
    "frequency_ref",
    "rating_standard",
    "sentence_bank",
    "cleaning_rules",
]


class ClientInfo(BaseModel):
    platform: str = "miniapp"
    app_version: str = Field("0.1.0", alias="appVersion")

    model_config = {"populate_by_name": True}


class ResourceRef(BaseModel):
    id: str
    version: str | None = None


class ProfileRef(BaseModel):
    id: str
    version: str | None = None


class AnalysisResources(BaseModel):
    tokenizer: ResourceRef | None = None
    stopwords: ResourceRef | None = None
    lemmatizer: ResourceRef | None = None
    reference_frequency: ResourceRef | None = Field(None, alias="referenceFrequency")
    sentence_bank: ResourceRef | None = Field(None, alias="sentenceBank")
    cleaning_rules: ResourceRef | None = Field(None, alias="cleaningRules")
    rating_standard: ResourceRef | None = Field(None, alias="ratingStandard")

    model_config = {"populate_by_name": True}


class AnalysisConfig(BaseModel):
    language: Language
    profile: ProfileRef | None = None
    resources: AnalysisResources | None = Field(default_factory=AnalysisResources.model_construct)
    options: dict[str, str | int | float | bool] | None = Field(default_factory=dict)

    @model_validator(mode="after")
    def coerce_nulls(self) -> "AnalysisConfig":
        if self.resources is None:
            self.resources = AnalysisResources.model_construct()
        if self.options is None:
            self.options = {}
        return self


class MetaProfile(BaseModel):
    id: str
    version: str
    name: str


class MetaResource(BaseModel):
    category: str
    id: str
    name: str
    version: str
    authority: str


class MetaMethod(BaseModel):
    summary: str
    tokenization: str = ""
    normalization: str = ""
    filtering: str = ""
    calculation: str = ""


class MetaWarning(BaseModel):
    code: str
    message: str


class AnalysisResultMeta(BaseModel):
    profile: MetaProfile
    resources: list[MetaResource]
    method: MetaMethod
    warnings: list[MetaWarning] = Field(default_factory=lambda: [])
