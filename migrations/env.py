import os
import sys
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

current_directory = os.path.abspath(os.path.dirname(__file__))
project_root_directory = os.path.abspath(os.path.join(current_directory, ".."))
if project_root_directory not in sys.path:
    sys.path.insert(0, project_root_directory)

from app.config import settings
from app.database import Base
from app.models import (
    Department,
    Role,
    Employee,
    EmployeeAssignment,
    SalaryComponent,
    SalaryRevision,
    SalaryStructure,
    Holiday,
    LeaveType,
    LeaveBalance,
    LeaveRequest,
    Attendance,
)

alembic_config = context.config

if alembic_config.config_file_name is not None:
    fileConfig(alembic_config.config_file_name)

alembic_config.set_main_option("sqlalchemy.url", settings.database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    database_url = alembic_config.get_main_option("sqlalchemy.url")
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=database_url.startswith("sqlite"),
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration_section = alembic_config.get_section(alembic_config.config_ini_section, {})
    database_url = alembic_config.get_main_option("sqlalchemy.url")

    connectable_engine = engine_from_config(
        configuration_section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable_engine.connect() as database_connection:
        context.configure(
            connection=database_connection,
            target_metadata=target_metadata,
            render_as_batch=database_url.startswith("sqlite"),
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
