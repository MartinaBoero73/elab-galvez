from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt

from elab_galvez.domain.exceptions import TokenInvalidoError


class JwtTokenProvider:
    ALGORITHM = "HS256"

    def __init__(self, secret_key: str, session_hours: int = 12) -> None:
        if not secret_key:
            raise ValueError("SECRET_KEY no está configurada.")
        self._secret_key = secret_key
        self._session_hours = session_hours

    def _encode(self, user_id: UUID, token_version: int, purpose: str, delta: timedelta) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user_id),
            "ver": token_version,
            "purpose": purpose,
            "iat": now,
            "exp": now + delta,
        }
        return jwt.encode(payload, self._secret_key, algorithm=self.ALGORITHM)

    def _decode(self, token: str, expected_purpose: str) -> tuple[UUID, int]:
        try:
            payload = jwt.decode(token, self._secret_key, algorithms=[self.ALGORITHM])
            if payload.get("purpose") != expected_purpose:
                raise TokenInvalidoError("Tipo de token inválido.")
            return UUID(payload["sub"]), int(payload["ver"])
        except (jwt.PyJWTError, KeyError, ValueError) as exc:
            raise TokenInvalidoError("Token inválido o expirado.") from exc

    def crear_token_sesion(self, user_id: UUID, token_version: int) -> str:
        return self._encode(
            user_id, token_version, "session", timedelta(hours=self._session_hours)
        )

    def validar_token_sesion(self, token: str) -> tuple[UUID, int]:
        return self._decode(token, "session")

    def crear_token_reseteo(
        self, user_id: UUID, token_version: int, minutos_expiracion: int = 60
    ) -> str:
        return self._encode(
            user_id, token_version, "password_reset", timedelta(minutes=minutos_expiracion)
        )

    def validar_token_reseteo(self, token: str) -> tuple[UUID, int]:
        return self._decode(token, "password_reset")