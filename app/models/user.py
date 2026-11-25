from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.ocorrencia import Ocorrencia

PERFIL_ADMIN = "admin"
PERFIL_FUNCIONARIO = "funcionario"
PERFIS_VALIDOS = (PERFIL_ADMIN, PERFIL_FUNCIONARIO)


class User(SQLModel, table=True):
    """Usuário responsável por registrar ocorrências ambientais."""

    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    nome: str = Field(max_length=120)
    email: str = Field(max_length=255, unique=True, index=True)
    senha_hash: str = Field(max_length=255)
    perfil: str = Field(
        default=PERFIL_FUNCIONARIO,
        max_length=20,
        index=True,
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    ocorrencias: list["Ocorrencia"] = Relationship(
        back_populates="owner",
        sa_relationship_kwargs={
            "foreign_keys": "[Ocorrencia.created_by]",
        },
    )
