from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=128)


class LoginData(BaseModel):
    token: str
    expires_in: int = Field(serialization_alias="expiresIn")
    is_new_user: bool = Field(serialization_alias="isNewUser")

    model_config = {"populate_by_name": True}


class QuotaSummary(BaseModel):
    analysis_used: int = Field(serialization_alias="analysisUsed")
    analysis_limit: int | None = Field(serialization_alias="analysisLimit")
    query_used: int = Field(serialization_alias="queryUsed")
    query_limit: int | None = Field(serialization_alias="queryLimit")

    model_config = {"populate_by_name": True}


class UserInfo(BaseModel):
    user_id: int = Field(serialization_alias="userId")
    openid: str
    nickname: str
    avatar_url: str = Field(serialization_alias="avatarUrl")
    tier: str
    tier_expiry: str | None = Field(None, serialization_alias="tierExpiry")
    quota: QuotaSummary

    model_config = {"populate_by_name": True}
