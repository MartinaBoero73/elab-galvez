import argparse
import getpass

from elab_galvez.application.auth.use_cases import CrearUsuarioUseCase
from elab_galvez.domain.auth.models import RolUsuario
from elab_galvez.infrastructure.adapters.persistence.database import SessionLocal, init_db
from elab_galvez.infrastructure.adapters.persistence.user_repository import (
    SqlAlchemyUserRepository,
)
from elab_galvez.infrastructure.adapters.security.password_hasher import (
    Argon2PasswordHasher,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="CLI administrativo de eLab Gálvez")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_cmd = subparsers.add_parser("create-user", help="Crea un usuario habilitado")
    create_cmd.add_argument("--email", required=True)
    create_cmd.add_argument("--nombre", required=True)
    create_cmd.add_argument("--rol", choices=["admin", "operador"], default="operador")
    create_cmd.add_argument("--no-force-change", action="store_true")

    args = parser.parse_args()

    if args.command == "create-user":
        init_db()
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


if __name__ == "__main__":
    main()