from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt

from elab_galvez.domain.auth.models import Usuario
from elab_galvez.domain.exceptions import TokenInvalidoError


class JwtTokenProvider:
    def __init__(self, secret_key: str, expire_hours: int = 12) -> None:
        if not secret_key:
            raise RuntimeError("Falta configurar la variable de entorno SECRET_KEY.")
        self._secret_key = secret_key
        self._expire_hours = expire_hours

    def crear_token_sesion(self, usuario: Usuario) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(usuario.id),
            "rol": usuario.rol.value,
            "iat": now,
            "exp": now + timedelta(hours=self._expire_hours),
        }
        return jwt.encode(payload, self._secret_key, algorithm="HS256")

    def validar_token_sesion(self, token: str) -> UUID:
        try:
            payload = jwt.decode(token, self._secret_key, algorithms=["HS256"])
            return UUID(payload["sub"])
        except Exception as e:
            raise TokenInvalidoError("Sesión inválida o expirada.") from e