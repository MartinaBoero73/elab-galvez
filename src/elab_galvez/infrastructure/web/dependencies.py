import os
from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from elab_galvez.application.auth.use_cases import (
    CambiarPasswordUseCase,
    LoginUseCase,
    ResetearPasswordUseCase,
    CambiarEstadoUsuarioUseCase,
    GenerarTokenReseteoUseCase,
    InvitarUsuarioUseCase,
    ListarUsuariosUseCase 
)
from elab_galvez.application.payroll.use_cases import (
    GenerarReciboPdfUseCase,
    ParsearReciboUseCase,
)
from elab_galvez.domain.auth.models import Usuario
from elab_galvez.domain.exceptions import (
    CambioPasswordRequeridoError,
    TokenInvalidoError,
    PermisoDenegadoError
)
from elab_galvez.infrastructure.adapters.pdf_generator.adapter import (
    ReportLabPdfGenerator,
)
from elab_galvez.infrastructure.adapters.persistence.database import SessionLocal
from elab_galvez.infrastructure.adapters.persistence.user_repository import (
    SqlAlchemyUserRepository,
)
from elab_galvez.infrastructure.adapters.security.password_hasher import (
    Argon2PasswordHasher,
)
from elab_galvez.infrastructure.adapters.security.token_provider import (
    JwtTokenProvider,
)
from elab_galvez.infrastructure.adapters.storage.local_storage import LocalAssetStorage
from elab_galvez.infrastructure.adapters.txt_parser.adapter import LegacyTxtParser

load_dotenv()

WEB_DIR = Path(__file__).resolve().parent
BASE_DIR = WEB_DIR.parents[1]  # src/elab_galvez
ASSETS_DIR = Path(os.getenv("ASSETS_DIR", str(BASE_DIR / "assets")))

templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))

SESSION_COOKIE_NAME = "elab_session"
IS_PROD = os.getenv("ENVIRONMENT", "development").lower() == "production"


# --- Payroll ---
def get_parsear_recibo_use_case() -> ParsearReciboUseCase:
    return ParsearReciboUseCase(parser=LegacyTxtParser())


def get_generar_pdf_use_case() -> GenerarReciboPdfUseCase:
    return GenerarReciboPdfUseCase(pdf_generator=ReportLabPdfGenerator())


@lru_cache
def get_asset_storage() -> LocalAssetStorage:
    return LocalAssetStorage(base_dir=ASSETS_DIR)


# --- DB & Auth ---
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_token_provider() -> JwtTokenProvider:
    return JwtTokenProvider(secret_key=os.getenv("SECRET_KEY", ""))


def get_login_use_case(db: Session = Depends(get_db)) -> LoginUseCase:
    return LoginUseCase(
        user_repo=SqlAlchemyUserRepository(db),
        hasher=Argon2PasswordHasher(),
        token_provider=get_token_provider(),
    )


def get_cambiar_password_use_case(
    db: Session = Depends(get_db),
) -> CambiarPasswordUseCase:
    return CambiarPasswordUseCase(
        user_repo=SqlAlchemyUserRepository(db),
        hasher=Argon2PasswordHasher(),
        token_provider=get_token_provider(),
    )


def get_resetear_password_use_case(
    db: Session = Depends(get_db),
) -> ResetearPasswordUseCase:
    return ResetearPasswordUseCase(
        user_repo=SqlAlchemyUserRepository(db),
        hasher=Argon2PasswordHasher(),
        token_provider=get_token_provider(),
    )


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> Usuario:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise TokenInvalidoError("Debés iniciar sesión para acceder.")

    user_id, token_version = get_token_provider().validar_token_sesion(token)
    usuario = SqlAlchemyUserRepository(db).obtener_por_id(user_id)

    if not usuario or not usuario.is_active or usuario.token_version != token_version:
        raise TokenInvalidoError("Sesión inválida o vencida.")

    return usuario


def get_verified_user(user: Usuario = Depends(get_current_user)) -> Usuario:
    if user.must_change_password:
        raise CambioPasswordRequeridoError(
            "Debés definir una contraseña propia antes de continuar."
        )
    return user


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
) -> Usuario | None:
    try:
        return get_current_user(request, db)
    except TokenInvalidoError:
        return None

def get_admin_user(user: Usuario = Depends(get_verified_user)) -> Usuario:
    if user.rol.value != "admin":
        raise PermisoDenegadoError("Se requieren permisos de administrador.")
    return user


def get_listar_usuarios_use_case(
    db: Session = Depends(get_db),
) -> ListarUsuariosUseCase:
    return ListarUsuariosUseCase(user_repo=SqlAlchemyUserRepository(db))


def get_invitar_usuario_use_case(
    db: Session = Depends(get_db),
) -> InvitarUsuarioUseCase:
    return InvitarUsuarioUseCase(
        user_repo=SqlAlchemyUserRepository(db),
        hasher=Argon2PasswordHasher(),
        token_provider=get_token_provider(),
    )


def get_generar_token_reseteo_use_case(
    db: Session = Depends(get_db),
) -> GenerarTokenReseteoUseCase:
    return GenerarTokenReseteoUseCase(
        user_repo=SqlAlchemyUserRepository(db),
        token_provider=get_token_provider(),
    )


def get_cambiar_estado_usuario_use_case(
    db: Session = Depends(get_db),
) -> CambiarEstadoUsuarioUseCase:
    return CambiarEstadoUsuarioUseCase(user_repo=SqlAlchemyUserRepository(db))