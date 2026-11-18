from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import settings

DATABASE_METADATA_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

normalized_database_url = settings.get_normalized_database_url()

database_engine = create_engine(
    normalized_database_url,
    connect_args={"check_same_thread": False} if normalized_database_url.startswith("sqlite") else {},
    pool_pre_ping=True,
)

DatabaseSessionFactory = sessionmaker(
    bind=database_engine,
    autoflush=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=DATABASE_METADATA_NAMING_CONVENTION)


def get_database_session():
    database_session = DatabaseSessionFactory()
    try:
        yield database_session
    finally:
        database_session.close()
