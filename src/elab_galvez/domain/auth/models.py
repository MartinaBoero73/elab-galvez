from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class RolUsuario(str, Enum):
    ADMIN = "admin"
    OPERADOR = "operador"


class Usuario(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    email: str
    nombre: str
    rol: RolUsuario = RolUsuario.OPERADOR
    password_hash: str | None = None
    is_active: bool = True
    must_change_password: bool = True
    google_sub: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    token_version: int = 0

    @field_validator("email")
    @classmethod
    def normalizar_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Formato de email inválido.")
        return email