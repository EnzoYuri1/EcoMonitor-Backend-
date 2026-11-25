from sqlalchemy import inspect, text
from sqlmodel import Session, create_engine

from app.db.migrations import aplicar_migracoes_leves

ESQUEMA_ANTIGO = (
    """
    CREATE TABLE users (
        id INTEGER PRIMARY KEY,
        nome VARCHAR(120) NOT NULL,
        email VARCHAR(255) NOT NULL UNIQUE,
        senha_hash VARCHAR(255) NOT NULL,
        created_at DATETIME NOT NULL
    )
    """,
    """
    CREATE TABLE ocorrencias (
        id INTEGER PRIMARY KEY,
        tipo VARCHAR(20) NOT NULL,
        municipio VARCHAR(120) NOT NULL,
        estado VARCHAR(2) NOT NULL,
        descricao TEXT NOT NULL,
        latitude FLOAT,
        longitude FLOAT,
        data_ocorrencia DATE NOT NULL,
        created_by INTEGER NOT NULL REFERENCES users(id),
        created_at DATETIME NOT NULL
    )
    """,
)


def _banco_antigo():
    engine = create_engine("sqlite://")
    with engine.begin() as conexao:
        for ddl in ESQUEMA_ANTIGO:
            conexao.execute(text(ddl))
        conexao.execute(
            text(
                "INSERT INTO users (id, nome, email, senha_hash, created_at) "
                "VALUES (1, 'Maria', 'maria@example.com', 'hash', "
                "'2026-01-01 00:00:00')"
            )
        )
        conexao.execute(
            text(
                "INSERT INTO ocorrencias (id, tipo, municipio, estado, "
                "descricao, latitude, longitude, data_ocorrencia, "
                "created_by, created_at) VALUES (1, 'queimada', 'Sinop', "
                "'MT', 'Registro antigo', -11.8, -55.5, '2026-01-01', 1, "
                "'2026-01-01 00:00:00')"
            )
        )
    return engine


def test_migracao_adiciona_colunas_em_banco_existente():
    engine = _banco_antigo()

    aplicar_migracoes_leves(engine)

    inspector = inspect(engine)
    colunas_users = {
        coluna["name"] for coluna in inspector.get_columns("users")
    }
    colunas_ocorrencias = {
        coluna["name"] for coluna in inspector.get_columns("ocorrencias")
    }

    assert "perfil" in colunas_users
    assert {"updated_by", "updated_by_nome", "updated_at"} <= (
        colunas_ocorrencias
    )

    with Session(engine) as session:
        perfil = session.execute(
            text("SELECT perfil FROM users WHERE id = 1")
        ).one()[0]
        total = session.execute(
            text("SELECT COUNT(*) FROM ocorrencias")
        ).one()[0]

    assert perfil == "funcionario"
    assert total == 1


def test_migracao_e_idempotente():
    engine = _banco_antigo()

    aplicar_migracoes_leves(engine)
    aplicar_migracoes_leves(engine)

    with Session(engine) as session:
        total = session.execute(text("SELECT COUNT(*) FROM users")).one()[0]

    assert total == 1
