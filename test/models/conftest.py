import os

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from testcontainers.community.postgres import PostgresContainer

from app.models.base import Base  # Importa tu Base declarativa

load_dotenv()

POSTGRES_VERSION = os.getenv("POSTGRES_VERSION", "16-alpine")


@pytest.fixture(scope="session")
def postgres_container():
    # Levanta un contenedor oficial de PostgreSQL (puedes fijar la versión que usarás en prod)
    with PostgresContainer(f"postgres:{POSTGRES_VERSION}") as postgres:
        yield postgres


@pytest.fixture(scope="session")
def engine(postgres_container):
    url = postgres_container.get_connection_url()
    engine = create_engine(url)
    # Crea todas las tablas definidas en tus modelos
    Base.metadata.create_all(engine)

    try:
        yield engine
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def db_session(engine):
    connection = engine.connect()
    # Inicia una transacción por cada test para aislarlos
    transaction = connection.begin()
    Session = sessionmaker(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )
    session = Session()

    try:
        yield session
    finally:
        # Revierte todo al finalizar cada test (deja la BD limpia y es ultrarrápido)
        session.close()
        transaction.rollback()
        connection.close()
