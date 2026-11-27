"""Integracao entre os dois bancos (Parte 3).

Aqui ficam as funcionalidades que dependem do PostgreSQL e do MongoDB ao
mesmo tempo. O resto do sistema nao precisa saber de onde vem cada dado.
"""

from __future__ import annotations

from . import naorelacional, relacional
from . import postgres as pg

# ------------------------------------------------- ficha de produto (PG + Mongo)
def ficha_produto(produto_id: int) -> dict:
    """Produto, preco e estoque (PostgreSQL) + nota media (MongoDB)."""
    produto = relacional.buscar_produto(produto_id)
    if produto is None:
        raise ValueError("Produto nao encontrado no PostgreSQL.")

    resumo = naorelacional.media_produto(produto_id)
    produto["nota_media"] = resumo["media"]
    produto["qtd_avaliacoes"] = resumo["quantidade"]
    produto["ultima_avaliacao"] = resumo["ultima"]
    return produto


# ------------------------------------- avaliacao com checagem cruzada de IDs
def criar_avaliacao(
    produto_id: int,
    cliente_id: int,
    nota: int,
    titulo: str,
    comentario: str,
    canal: str = "site",
    tags: list[str] | None = None,
) -> tuple[str, bool]:
    """Valida produto/cliente no PostgreSQL antes de gravar no MongoDB.

    `verificado` e calculado: o cliente precisa ter comprado o produto em um
    pedido nao cancelado. Isso so o banco relacional sabe dizer.
    """
    if not relacional.produto_existe(produto_id):
        raise ValueError("Produto nao existe no banco relacional.")
    if not relacional.cliente_existe(cliente_id):
        raise ValueError("Cliente nao existe no banco relacional.")

    comprou = (
        pg.one(
            """
            SELECT 1 AS ok
            FROM itens_pedido i
            JOIN pedidos p ON p.id = i.pedido_id
            WHERE p.cliente_id = %s AND i.produto_id = %s
              AND p.status <> 'CANCELADO'
            LIMIT 1
            """,
            (cliente_id, produto_id),
        )
        is not None
    )

    avaliacao_id = naorelacional.inserir(
        produto_id=produto_id,
        cliente_id=cliente_id,
        nota=nota,
        titulo=titulo,
        comentario=comentario,
        canal=canal,
        tags=tags,
        verificado=comprou,
    )
    return avaliacao_id, comprou


# ------------------------------------- ranking: vendas (PG) + nota (Mongo)
def ranking_produtos() -> list[dict]:
    """Une unidades vendidas do PostgreSQL com a nota media do MongoDB."""
    vendas = {linha["id"]: linha for linha in relacional.top_produtos(limite=100)}
    medias = naorelacional.media_por_produto()

    ranking: list[dict] = []
    for produto_id, dados in vendas.items():
        avaliacao = medias.get(produto_id, {"media": None, "quantidade": 0})
        ranking.append(
            {
                "id": produto_id,
                "nome": dados["nome"],
                "categoria": dados["categoria"],
                "unidades": int(dados["unidades"]),
                "receita": dados["receita"],
                "nota_media": avaliacao["media"],
                "qtd_avaliacoes": avaliacao["quantidade"],
            }
        )

    ranking.sort(key=lambda r: (r["nota_media"] or 0, r["unidades"]), reverse=True)
    return ranking


# ------------------------------------- consolidado por categoria (PG + Mongo)
def resumo_por_categoria() -> list[dict]:
    categorias = relacional.vendas_por_categoria()
    medias = naorelacional.media_por_produto()
    produtos = relacional.listar_produtos()

    por_categoria: dict[str, list[int]] = {}
    for produto in produtos:
        por_categoria.setdefault(produto["categoria"], []).append(produto["id"])

    for linha in categorias:
        notas = [
            medias[pid]["media"]
            for pid in por_categoria.get(linha["categoria"], [])
            if pid in medias and medias[pid]["media"] is not None
        ]
        linha["nota_media_categoria"] = round(sum(notas) / len(notas), 2) if notas else None
    return categorias
