"""
Configuración de Alembic para migraciones de base de datos
"""
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context
import sys
from pathlib import Path

# Agregar el directorio raíz al path para importar app
sys.path.append(str(Path(__file__).resolve().parent.parent))

# Importar configuración y modelos
from app.config.settings import settings
from app.config.database import Base

# Importar TODOS los modelos para que Alembic los detecte
from app.models.product import Product
from app.models.price_history import PriceHistory
from app.models.economic_indicator import EconomicIndicator
from app.models.product_alias import ProductAlias
from app.models.indec_observation import IndecObservation

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata

# Sobrescribir URL de base de datos desde settings.
# Usamos la conexión directa (sin pooler) para migraciones cuando está disponible.
migration_url = settings.DATABASE_URL_UNPOOLED or settings.DATABASE_URL
config.set_main_option("sqlalchemy.url", migration_url.replace("%", "%%"))


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            # Una transacción por migración: Postgres no deja usar un valor de enum
            # recién agregado (ADD VALUE) en la misma transacción, y varias migraciones
            # agregan un supermercado al enum y lo usan después. Sin esto, 'upgrade head'
            # sobre una base vacía falla (UnsafeNewEnumValueUsage).
            transaction_per_migration=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
