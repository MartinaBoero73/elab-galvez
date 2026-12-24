import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


RAW_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://elab_user:elab_dev_password@localhost:5432/elab_galvez",
)

engine = create_engine(
    _normalize_database_url(RAW_DATABASE_URL),
    pool_pre_ping=True,  # DEtects dead connections
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    "Creates the tables defined in the ORM if they don't exist"
    #Local import to register the tables in metadata
    import elab_galvez.infrastructure.adapters.persistence.orm_models  # noqa: F401

    Base.metadata.create_all(bind=engine)