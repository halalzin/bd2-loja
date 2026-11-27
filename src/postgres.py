"""Camada de acesso ao PostgreSQL.

Funciona com psycopg2 (driver padrao ensinado na disciplina) e, caso ele
nao tenha wheel compilado para a versao do Python, cai automaticamente
para pg8000 (puro Python). A API exposta e identica nos dois casos:
placeholders %s e resultados como lista de dicionarios.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator, Sequence

from . import config

try:  # pragma: no cover - depende do ambiente
    import psycopg2
    from psycopg2.extras import RealDictCursor

    _DRIVER = "psycopg2"
except ImportError:  # pragma: no cover
    psycopg2 = None
    RealDictCursor = None
    try:
        import pg8000.dbapi as _pg8000
    except ImportError:
        _pg8000 = None
    _DRIVER = "pg8000"


def driver() -> str:
    return _DRIVER


def _connect():
    if psycopg2 is not None:
        return psycopg2.connect(
            host=config.PG_HOST,
            port=config.PG_PORT,
            dbname=config.PG_DB,
            user=config.PG_USER,
            password=config.PG_PASSWORD,
            connect_timeout=5,
        )
    if _pg8000 is None:
        raise RuntimeError(
            "Nenhum driver PostgreSQL instalado. Rode: pip install psycopg2-binary"
        )
    return _pg8000.connect(
        host=config.PG_HOST,
        port=config.PG_PORT,
        database=config.PG_DB,
        user=config.PG_USER,
        password=config.PG_PASSWORD,
    )


class Tx:
    """Cursor com conversao de linhas para dicionario independente do driver."""

    def __init__(self, cursor) -> None:
        self.cur = cursor

    def all(self, sql: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
        self.cur.execute(sql, tuple(params))
        if self.cur.description is None:
            return []
        colunas = [d[0] for d in self.cur.description]
        linhas = self.cur.fetchall() or []
        return [dict(l) if isinstance(l, dict) else dict(zip(colunas, l)) for l in linhas]

    def one(self, sql: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
        linhas = self.all(sql, params)
        return linhas[0] if linhas else None

    def run(self, sql: str, params: Sequence[Any] = ()) -> int:
        self.cur.execute(sql, tuple(params))
        return self.cur.rowcount


@contextmanager
def conexao() -> Iterator[Tx]:
    conn = _connect()
    cur = conn.cursor(cursor_factory=RealDictCursor) if psycopg2 is not None else conn.cursor()
    tx = Tx(cur)
    try:
        yield tx
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def all(sql: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
    with conexao() as tx:
        return tx.all(sql, params)


def one(sql: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
    with conexao() as tx:
        return tx.one(sql, params)


def run(sql: str, params: Sequence[Any] = ()) -> int:
    with conexao() as tx:
        return tx.run(sql, params)
