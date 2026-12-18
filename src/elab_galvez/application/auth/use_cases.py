from elab_galvez.domain.auth.models import RolUsuario, Usuario
from elab_galvez.domain.auth.ports import (
    PasswordHasherPort,
    TokenProviderPort,
    UserRepositoryPort,
)
from elab_galvez.domain.exceptions import (
    CredencialesInvalidasError,
    UsuarioInactivoError,
    UsuarioYaExisteError,
)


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
        rol: RolUsuario = RolUsuario.OPERADOR,
        must_change_password: bool = True,
    ) -> Usuario:
        email_norm = email.strip().lower()
        if self._user_repo.obtener_por_email(email_norm):
            raise UsuarioYaExisteError(f"Ya existe un usuario con el email '{email_norm}'.")

        usuario = Usuario(
            email=email_norm,
            nombre=nombre.strip(),
            rol=rol,
            password_hash=self._hasher.hash(password),
            is_active=True,
            must_change_password=must_change_password,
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
        usuario = self._user_repo.obtener_por_email(email)
        if not usuario or not usuario.password_hash:
            raise CredencialesInvalidasError("Email o contraseña incorrectos.")

        if not self._hasher.verify(password, usuario.password_hash):
            raise CredencialesInvalidasError("Email o contraseña incorrectos.")

        if not usuario.is_active:
            raise UsuarioInactivoError("Tu cuenta está deshabilitada. Comunicate con el administrador.")

        token = self._token_provider.crear_token_sesion(usuario)
        return usuario, token