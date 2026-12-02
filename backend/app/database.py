from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import Engine, event
from sqlmodel import Session, SQLModel, create_engine

# Anchored to the backend folder so the app finds its data from any start directory.
DATABASE_URL = f"sqlite:///{Path(__file__).parent.parent / 'crm.db'}"

# FastAPI may answer requests in different threads; SQLite must allow that explicitly.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, _record):
    # SQLite ignores foreign keys unless this is set for every connection.
    connection.execute("PRAGMA foreign_keys = ON")


def create_tables() -> None:
    # Creates missing tables only; existing tables and their data stay untouched.
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    # One database session per request; "with" closes it again after the response.
    with Session(engine) as session:
        yield session
