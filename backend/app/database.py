from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import Engine, event
from sqlmodel import Session, SQLModel, create_engine

# Anchored to the backend folder so the app finds its data from any start directory.
DATABASE_URL = f"sqlite:///{Path(__file__).parent.parent / 'crm.db'}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, _record):
    # SQLite ignores foreign keys unless this is set for every connection.
    connection.execute("PRAGMA foreign_keys = ON")


def create_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
