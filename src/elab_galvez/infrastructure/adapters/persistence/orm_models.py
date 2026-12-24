from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import Boolean, DateTime, String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from elab_galvez.domain.auth.models import RolUsuario, Usuario
from elab_galvez.infrastructure.adapters.persistence.database import Base


class UserORM(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    rol: Mapped[str] = mapped_column(String(32), nullable=False, default=RolUsuario.OPERADOR.value)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    token_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    def to_domain(self) -> Usuario:
        return Usuario(
            id=self.id,
            email=self.email,
            nombre=self.nombre,
            rol=RolUsuario(self.rol),
            password_hash=self.password_hash,
            is_active=self.is_active,
            must_change_password=self.must_change_password,
            google_sub=self.google_sub,
            created_at=self.created_at,
            token_version=self.token_version
        )

    @classmethod
    def from_domain(cls, usuario: Usuario) -> "UserORM":
        return cls(
            id=usuario.id,
            email=usuario.email,
            nombre=usuario.nombre,
            rol=usuario.rol.value,
            password_hash=usuario.password_hash,
            is_active=usuario.is_active,
            must_change_password=usuario.must_change_password,
            google_sub=usuario.google_sub,
            created_at=usuario.created_at,
            token_version=usuario.token_version
        )