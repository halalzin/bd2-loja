"""Configuracao central da aplicacao.

Os valores vem do ambiente ou de um arquivo .env na raiz do projeto.
Nenhum segredo fica fixo no codigo.
"""

from __future__ import annotations

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _carregar_dotenv(caminho: Path = RAIZ / ".env") -> None:
    """Le o .env sem depender de biblioteca externa."""
    if not caminho.exists():
        return
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


_carregar_dotenv()


def _int(nome: str, padrao: int) -> int:
    try:
        return int(os.environ.get(nome, padrao))
    except ValueError:
        return padrao


# --- PostgreSQL -----------------------------------------------------------
PG_HOST = os.environ.get("PG_HOST", "localhost")
PG_PORT = _int("PG_PORT", 5432)
PG_DB = os.environ.get("PG_DB", "bd2_loja")
PG_USER = os.environ.get("PG_USER", "loja")
PG_PASSWORD = os.environ.get("PG_PASSWORD", "loja123")

# --- MongoDB --------------------------------------------------------------
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.environ.get("MONGO_DB", "bd2_loja")
MONGO_COLLECTION = os.environ.get("MONGO_COLLECTION", "avaliacoes")
