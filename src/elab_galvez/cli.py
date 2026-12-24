import argparse
import getpass
import os
import sys

from dotenv import load_dotenv

from elab_galvez.application.auth.use_cases import (
    CrearUsuarioUseCase,
    GenerarTokenReseteoUseCase
)
from elab_galvez.domain.auth.models import RolUsuario
from elab_galvez.domain.exceptions import ElabGalvezError
from elab_galvez.infrastructure.adapters.persistence.database import SessionLocal, init_db
from elab_galvez.infrastructure.adapters.persistence.user_repository import (
    SqlAlchemyUserRepository,
)
from elab_galvez.infrastructure.adapters.security.password_hasher import (
    Argon2PasswordHasher,
)
from elab_galvez.infrastructure.adapters.security.token_provider import (
    JwtTokenProvider,
)


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="CLI administrativo de eLab Gálvez")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_cmd = subparsers.add_parser("create-user", help="Crea un usuario habilitado")
    create_cmd.add_argument("--email", required=True)
    create_cmd.add_argument("--nombre", required=True)
    create_cmd.add_argument("--rol", choices=["admin", "operador"], default="operador")
    create_cmd.add_argument("--no-force-change", action="store_true")

    reset_cmd = subparsers.add_parser(
        "reset-link", help="Genera un enlace temporal de un solo uso para restablecer contraseña"
    )
    reset_cmd.add_argument("--email", required=True)
    reset_cmd.add_argument("--minutos", type=int, default=60)

    args = parser.parse_args()
    init_db()

    try:
        if args.command == "create-user":
            password = getpass.getpass("Contraseña temporal: ")
            with SessionLocal() as session:
                uc = CrearUsuarioUseCase(
                    user_repo=SqlAlchemyUserRepository(session),
                    hasher=Argon2PasswordHasher(),
                )
                user = uc.ejecutar(
                    email=args.email,
                    nombre=args.nombre,
                    password=password,
                    rol=RolUsuario(args.rol),
                    must_change_password=not args.no_force_change,
                )
                print(f"Usuario creado OK: {user.email} (rol={user.rol.value}, id={user.id})")

        elif args.command == "reset-link":
            with SessionLocal() as session:
                uc = GenerarTokenReseteoUseCase(
                    user_repo=SqlAlchemyUserRepository(session),
                    token_provider=JwtTokenProvider(secret_key=os.getenv("SECRET_KEY", "")),
                )
                usuario, token = uc.ejecutar(
                    email=args.email,
                    minutos_expiracion=args.minutos,
                )
                base_url = os.getenv("APP_BASE_URL", "http://localhost:8000").rstrip("/")
                print(f"Enlace de un solo uso para {usuario.email} (vence en {args.minutos} min):")
                print(f"{base_url}/reset-password?token={token}")

    except (ElabGalvezError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()