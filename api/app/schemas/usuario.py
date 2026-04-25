from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator

from app.models.usuario import UsuarioRole


class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    email: EmailStr
    senha: SecretStr = Field(min_length=12, max_length=200)
    role: UsuarioRole

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UsuarioUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    role: UsuarioRole | None = None
    ativo: bool | None = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str | None) -> str | None:
        return v.strip().lower() if v else v


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nome: str
    email: str
    role: UsuarioRole
    ativo: bool


class MudarSenhaRequest(BaseModel):
    senha_atual: SecretStr = Field(min_length=1, max_length=200)
    senha_nova: SecretStr = Field(min_length=12, max_length=200)


class RedefinirSenhaRequest(BaseModel):
    senha_nova: SecretStr = Field(min_length=12, max_length=200)
