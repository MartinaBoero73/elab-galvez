import secrets
from uuid import UUID, uuid4

from elab_galvez.domain.auth.models import RolUsuario, Usuario
from elab_galvez.domain.auth.ports import (
    PasswordHasherPort,
    TokenProviderPort,
    UserRepositoryPort,
)
from elab_galvez.domain.exceptions import (
    CredencialesInvalidasError,
    ElabGalvezError,
    PasswordInvalidaError,
    TokenInvalidoError,
    UsuarioInactivoError,
)

MIN_PASSWORD_LENGTH = 8


def _validar_nueva_password(nueva_password: str, confirmacion: str) -> None:
    if len(nueva_password) < MIN_PASSWORD_LENGTH:
        raise PasswordInvalidaError(
            f"La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres."
        )
    if nueva_password != confirmacion:
        raise PasswordInvalidaError("Las contraseñas no coinciden.")


class CrearUsuarioUseCase:
    def __init__(
        self,
        user_repo: UserRepositoryPort,
        hasher: PasswordHasherPort,
    ) -> None:
        self._user_repo = user_repo
        self._hasher = hasher

    def ejecutar(
        self,
        email: str,
        nombre: str,
        password: str,
        rol: RolUsuario = RolUsuario("operador"),
        must_change_password: bool = True,
    ) -> Usuario:
        email_norm = email.strip().lower()
        if self._user_repo.obtener_por_email(email_norm):
            raise ElabGalvezError(f"Ya existe un usuario con el correo '{email_norm}'.")

        if len(password) < MIN_PASSWORD_LENGTH:
            raise PasswordInvalidaError(
                f"La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres."
            )

        usuario = Usuario(
            id=uuid4(),
            email=email_norm,
            nombre=nombre.strip(),
            password_hash=self._hasher.hash(password),
            rol=rol,
            is_active=True,
            must_change_password=must_change_password,
            token_version=0,
        )
        return self._user_repo.guardar(usuario)


class LoginUseCase:
    def __init__(
        self,
        user_repo: UserRepositoryPort,
        hasher: PasswordHasherPort,
        token_provider: TokenProviderPort,
    ) -> None:
        self._user_repo = user_repo
        self._hasher = hasher
        self._token_provider = token_provider

    def ejecutar(self, email: str, password: str) -> tuple[Usuario, str]:
        usuario = self._user_repo.obtener_por_email(email.strip().lower())
        if (
            not usuario
            or not usuario.password_hash
            or not self._hasher.verify(password, usuario.password_hash)
        ):
            raise CredencialesInvalidasError("Correo o contraseña incorrectos.")
        if not usuario.is_active:
            raise UsuarioInactivoError("Tu cuenta está deshabilitada. Contactá al administrador.")

        token = self._token_provider.crear_token_sesion(
            user_id=usuario.id,
            token_version=usuario.token_version,
        )
        return usuario, token


class CambiarPasswordUseCase:
    def __init__(
        self,
        user_repo: UserRepositoryPort,
        hasher: PasswordHasherPort,
        token_provider: TokenProviderPort,
    ) -> None:
        self._user_repo = user_repo
        self._hasher = hasher
        self._token_provider = token_provider

    def ejecutar(
        self,
        usuario: Usuario,
        nueva_password: str,
        confirmacion: str,
        password_actual: str | None = None,
    ) -> str:
        if not usuario.must_change_password:
            if (
                not password_actual
                or not usuario.password_hash
                or not self._hasher.verify(password_actual, usuario.password_hash)
            ):
                raise CredencialesInvalidasError("La contraseña actual es incorrecta.")

        _validar_nueva_password(nueva_password, confirmacion)

        if usuario.password_hash and self._hasher.verify(nueva_password, usuario.password_hash):
            raise PasswordInvalidaError("La nueva contraseña debe ser distinta a la actual.")

        nueva_version = usuario.token_version + 1
        self._user_repo.actualizar_password(
            user_id=usuario.id,
            password_hash=self._hasher.hash(nueva_password),
            must_change_password=False,
            nuevo_token_version=nueva_version,
        )
        return self._token_provider.crear_token_sesion(
            user_id=usuario.id,
            token_version=nueva_version,
        )


class GenerarTokenReseteoUseCase:
    def __init__(
        self,
        user_repo: UserRepositoryPort,
        token_provider: TokenProviderPort,
    ) -> None:
        self._user_repo = user_repo
        self._token_provider = token_provider

    def ejecutar(self, email: str, minutos_expiracion: int = 60) -> tuple[Usuario, str]:
        usuario = self._user_repo.obtener_por_email(email.strip().lower())
        if not usuario:
            raise CredencialesInvalidasError(f"No existe ningún usuario con el correo '{email}'.")
        if not usuario.is_active:
            raise UsuarioInactivoError("La cuenta está deshabilitada.")

        token = self._token_provider.crear_token_reseteo(
            user_id=usuario.id,
            token_version=usuario.token_version,
            minutos_expiracion=minutos_expiracion,
        )
        return usuario, token


class ResetearPasswordUseCase:
    def __init__(
        self,
        user_repo: UserRepositoryPort,
        hasher: PasswordHasherPort,
        token_provider: TokenProviderPort,
    ) -> None:
        self._user_repo = user_repo
        self._hasher = hasher
        self._token_provider = token_provider

    def validar_link(self, token: str) -> Usuario:
        user_id, token_version = self._token_provider.validar_token_reseteo(token)
        usuario = self._user_repo.obtener_por_id(user_id)
        if not usuario or not usuario.is_active or usuario.token_version != token_version:
            raise TokenInvalidoError("El enlace de recuperación es inválido o ya fue utilizado.")
        return usuario

    def ejecutar(self, token: str, nueva_password: str, confirmacion: str) -> None:
        usuario = self.validar_link(token)
        _validar_nueva_password(nueva_password, confirmacion)

        self._user_repo.actualizar_password(
            user_id=usuario.id,
            password_hash=self._hasher.hash(nueva_password),
            must_change_password=False,
            nuevo_token_version=usuario.token_version + 1,
        )

class ListarUsuariosUseCase:
    def __init__(self, user_repo: UserRepositoryPort) -> None:
        self._user_repo = user_repo

    def ejecutar(self) -> list[Usuario]:
        return self._user_repo.listar_todos()


class InvitarUsuarioUseCase:
    def __init__(
        self,
        user_repo: UserRepositoryPort,
        hasher: PasswordHasherPort,
        token_provider: TokenProviderPort,
    ) -> None:
        self._user_repo = user_repo
        self._hasher = hasher
        self._token_provider = token_provider

    def ejecutar(
        self,
        email: str,
        nombre: str,
        rol: RolUsuario = RolUsuario("operador"),
        minutos_expiracion: int = 1440,
    ) -> tuple[Usuario, str]:
        email_norm = email.strip().lower()
        nombre_limpio = nombre.strip()
        if not email_norm or "@" not in email_norm:
            raise ElabGalvezError("Ingresá un correo electrónico válido.")
        if not nombre_limpio:
            raise ElabGalvezError("El nombre no puede estar vacío.")
        if self._user_repo.obtener_por_email(email_norm):
            raise ElabGalvezError(f"Ya existe un usuario con el correo '{email_norm}'.")

        usuario = Usuario(
            id=uuid4(),
            email=email_norm,
            nombre=nombre_limpio,
            password_hash=self._hasher.hash(secrets.token_urlsafe(32)),
            rol=rol,
            is_active=True,
            must_change_password=True,
            token_version=0,
        )
        creado = self._user_repo.guardar(usuario)
        token = self._token_provider.crear_token_reseteo(
            user_id=creado.id,
            token_version=creado.token_version,
            minutos_expiracion=minutos_expiracion,
        )
        return creado, token


class CambiarEstadoUsuarioUseCase:
    def __init__(self, user_repo: UserRepositoryPort) -> None:
        self._user_repo = user_repo

    def ejecutar(self, target_user_id: UUID, admin_user_id: UUID) -> Usuario:
        if target_user_id == admin_user_id:
            raise ElabGalvezError("No podés deshabilitar tu propia cuenta.")

        usuario = self._user_repo.obtener_por_id(target_user_id)
        if not usuario:
            raise ElabGalvezError("El usuario indicado no existe.")

        nuevo_estado = not usuario.is_active
        self._user_repo.actualizar_estado(
            user_id=usuario.id,
            is_active=nuevo_estado,
            nuevo_token_version=usuario.token_version + 1,
        )
        actualizado = self._user_repo.obtener_por_id(usuario.id)
        return actualizado or usuario