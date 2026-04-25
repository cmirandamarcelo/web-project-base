from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, gen_uuid


class UsuarioRole(StrEnum):
    admin = "admin"
    operador = "operador"


def _role_values(enum_cls: type[UsuarioRole]) -> list[str]:
    return [m.value for m in enum_cls]


class Usuario(TimestampMixin, Base):
    __tablename__ = "usuario"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=gen_uuid)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(CITEXT, nullable=False, unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UsuarioRole] = mapped_column(
        Enum(UsuarioRole, name="usuario_role", values_callable=_role_values),
        nullable=False,
        default=UsuarioRole.operador,
    )
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    ultimo_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"Usuario(id={self.id}, email={self.email}, role={self.role})"
