"""Access-control configuration schemas."""

from pydantic import BaseModel, Field, field_validator


class RoleAccessRule(BaseModel):
    """Capability grants assigned to a role."""

    role: str = Field(min_length=1)
    capabilities: list[str] = Field(min_length=1)

    @field_validator("role")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("capabilities", mode="before")
    @classmethod
    def normalize_capabilities(cls, value: object) -> object:
        if isinstance(value, list):
            return [str(item).strip().lower() for item in value if str(item).strip()]
        return value


class RoleAccessMatrixPayload(BaseModel):
    """Role-to-capability matrix payload."""

    roles: list[RoleAccessRule] = Field(min_length=1)


class EffectiveAccessResponse(BaseModel):
    """Effective capabilities for current user."""

    user_id: str = Field(alias="userId")
    roles: list[str]
    capabilities: list[str]

    model_config = {"populate_by_name": True}
