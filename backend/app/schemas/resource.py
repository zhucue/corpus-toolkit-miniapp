from pydantic import BaseModel, Field


class ResourceItem(BaseModel):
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
    entry_count: int = Field(serialization_alias="entryCount")

    model_config = {"populate_by_name": True}


class ResourceListData(BaseModel):
    items: list[ResourceItem]
    total: int


class ResourceDetailData(ResourceItem):
    replacement_suggestions: list[str] = Field(
        default_factory=list,
        serialization_alias="replacementSuggestions",
    )

    model_config = {"populate_by_name": True}


class ProfileItem(BaseModel):
    id: str
    name: str
    language: str
    domain: str
    description: str
    is_default: bool = Field(serialization_alias="isDefault")
    version: str
    resources_config: dict[str, str] = Field(serialization_alias="resourcesConfig")
    status: str

    model_config = {"populate_by_name": True}


class ProfileListData(BaseModel):
    items: list[ProfileItem]
    total: int
