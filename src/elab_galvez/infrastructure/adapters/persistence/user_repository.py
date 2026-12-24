from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from elab_galvez.domain.auth.models import Usuario
from elab_galvez.infrastructure.adapters.persistence.orm_models import UserORM


class SqlAlchemyUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def obtener_por_email(self, email: str) -> Usuario | None:
        stmt = select(UserORM).where(UserORM.email == email.strip().lower())
        row = self._session.scalar(stmt)
        return row.to_domain() if row else None

    def obtener_por_id(self, user_id: UUID) -> Usuario | None:
        row = self._session.get(UserORM, user_id)
        return row.to_domain() if row else None

    def guardar(self, usuario: Usuario) -> Usuario:
        orm_obj = self._session.merge(UserORM.from_domain(usuario))
        self._session.commit()
        self._session.refresh(orm_obj)
        return orm_obj.to_domain()

    def actualizar_password(
        self,
        user_id: UUID,
        password_hash: str,
        must_change_password: bool,
        nuevo_token_version: int,
    ) -> None:
        row = self._session.get(UserORM, user_id)
        if not row:
            return
        row.password_hash = password_hash
        row.must_change_password = must_change_password
        row.token_version = nuevo_token_version
        self._session.commit()

    def listar_todos(self) -> list[Usuario]:
        stmt = select(UserORM).order_by(UserORM.email.asc())
        rows = self._session.scalars(stmt).all()
        return [row.to_domain() for row in rows]

    def actualizar_estado(
        self,
        user_id: UUID,
        is_active: bool,
        nuevo_token_version: int,
    ) -> None:
        row = self._session.get(UserORM, user_id)
        if not row:
            return
        row.is_active = is_active
        row.token_version = nuevo_token_version
        self._session.commit()