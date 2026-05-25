from typing import Literal

from pydantic import BaseModel, Field


class FileExtractWarning(BaseModel):
    code: str
    message: str


class FileExtractData(BaseModel):
    file_name: str = Field(serialization_alias="fileName")
    file_type: Literal["txt", "pdf", "excel"] = Field(serialization_alias="fileType")
    size: int
    text: str
    char_count: int = Field(serialization_alias="charCount")
    warnings: list[FileExtractWarning] = Field(default_factory=list[FileExtractWarning])

    model_config = {"populate_by_name": True}


class TextExportRequest(BaseModel):
    file_name: str = Field(
        default="cleaned-corpus.txt",
        alias="fileName",
        min_length=1,
        max_length=120,
    )
    text: str = Field(min_length=1, max_length=20000)

    model_config = {"populate_by_name": True}
