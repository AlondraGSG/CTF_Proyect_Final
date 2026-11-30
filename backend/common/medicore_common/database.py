"""Conexión a PostgreSQL y ejecución de Alembic."""

from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker


def make_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True)


def ping(engine: Engine) -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def upgrade(url: str, service_root: Path) -> None:
    from alembic import command
    from alembic.config import Config

    config = Config(str(service_root / "alembic.ini"))
    config.set_main_option("script_location", str(service_root / "migrations"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")


def prepare(url: str, service_root: Path) -> tuple[Engine, sessionmaker[Session]]:
    upgrade(url, service_root)
    engine = make_engine(url)
    return engine, sessionmaker(bind=engine, expire_on_commit=False)
