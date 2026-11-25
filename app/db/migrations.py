"""Migrações leves para bancos SQLite já existentes.

O projeto usa ``SQLModel.metadata.create_all``, que cria tabelas novas mas
não altera tabelas que já existem. As migrações abaixo são idempotentes e
cobrem apenas as colunas adicionadas depois da primeira versão do banco.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

# (tabela, coluna, DDL) — aplicadas somente quando a coluna ainda não existe.
_MIGRACOES = (
    (
        "users",
        "perfil",
        "ALTER TABLE users ADD COLUMN perfil VARCHAR(20) "
        "NOT NULL DEFAULT 'funcionario'",
    ),
    (
        "ocorrencias",
        "updated_by",
        "ALTER TABLE ocorrencias ADD COLUMN updated_by INTEGER "
        "REFERENCES users(id)",
    ),
    (
        "ocorrencias",
        "updated_by_nome",
        "ALTER TABLE ocorrencias ADD COLUMN updated_by_nome VARCHAR(120)",
    ),
    (
        "ocorrencias",
        "updated_at",
        "ALTER TABLE ocorrencias ADD COLUMN updated_at DATETIME",
    ),
)

_INDICES = (
    "CREATE INDEX IF NOT EXISTS ix_users_perfil ON users (perfil)",
    (
        "CREATE INDEX IF NOT EXISTS ix_ocorrencias_updated_by "
        "ON ocorrencias (updated_by)"
    ),
)


def aplicar_migracoes_leves(engine: Engine) -> None:
    """Adiciona colunas novas em bancos já existentes, sem recriar dados."""
    if engine.dialect.name != "sqlite":
        return

    inspector = inspect(engine)
    tabelas = set(inspector.get_table_names())
    if not tabelas:
        return

    colunas = {
        tabela: {coluna["name"] for coluna in inspector.get_columns(tabela)}
        for tabela in tabelas
    }

    with engine.begin() as conexao:
        for tabela, coluna, ddl in _MIGRACOES:
            if tabela not in colunas or coluna in colunas[tabela]:
                continue
            conexao.execute(text(ddl))
            colunas[tabela].add(coluna)

        for indice in _INDICES:
            conexao.execute(text(indice))
