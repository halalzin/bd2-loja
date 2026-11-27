"""Teste rapido de fumaça: valida os dois bancos e a integracao.

Uso (com os bancos no ar e os scripts SQL/Mongo ja executados):
    python scripts/smoke_test.py

Nao altera dados existentes: cria uma avaliacao de teste e apaga no final.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import naorelacional, relacional, servicos  # noqa: E402
from src import postgres as pg  # noqa: E402

falhas = 0


def check(rotulo: str, condicao: bool, detalhe: str = "") -> None:
    global falhas
    marca = "OK  " if condicao else "FALHA"
    if not condicao:
        falhas += 1
    print(f"  [{marca}] {rotulo}" + (f" -> {detalhe}" if detalhe else ""))


def main() -> int:
    print("\n=== Loja Aurora - teste de fumaça ===\n")

    # 1. Conexoes
    versao = pg.one("SELECT version() AS v")
    check("PostgreSQL conectado", versao is not None, pg.driver())

    colecao = naorelacional.colecao()
    naorelacional.ping()
    check("MongoDB conectado", True, colecao.full_name)

    # 2. Estrutura relacional
    tabelas = pg.all(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY table_name"
    )
    nomes = {t["table_name"] for t in tabelas}
    esperadas = {"categorias", "clientes", "produtos", "pedidos", "itens_pedido"}
    check("5 tabelas relacionadas", esperadas.issubset(nomes), ", ".join(sorted(nomes)))

    # 3. JOIN
    pedidos = relacional.listar_pedidos()
    check("JOIN pedidos + clientes + total", len(pedidos) > 0,
          f"{len(pedidos)} pedidos, total do 1o: {pedidos[0]['total'] if pedidos else '-'}")

    categorias = relacional.vendas_por_categoria()
    check("Agregacao por categoria (4 JOINs)", len(categorias) > 0,
          f"receita top: {categorias[0]['categoria'] if categorias else '-'}")

    # 4. Mongo: validator, regex, indice
    total_avaliacoes = colecao.count_documents({})
    check("Colecao avaliacoes", total_avaliacoes > 0, f"{total_avaliacoes} documentos")

    encontrados = naorelacional.buscar_por_titulo("teclado")
    check("Busca por regex no titulo", isinstance(encontrados, list),
          f"{len(encontrados)} resultado(s) para 'teclado'")

    erro = naorelacional.documento_invalido()
    check("Documento invalido rejeitado pelo $jsonSchema",
          any(t in erro for t in ("deve", "pattern", "minimo", "valores permitidos")),
          erro.replace("\n", " | ")[:160])

    plano = naorelacional.plano_de_execucao(1)
    check("Indice usado na consulta", "IXSCAN" in (plano["etapas"] or []),
          f"etapas: {' <- '.join(plano['etapas'])}")

    # 5. Integracao
    ficha = servicos.ficha_produto(1)
    check("Ficha produto (PostgreSQL + MongoDB)",
          ficha["nome"] is not None and "nota_media" in ficha,
          f"{ficha['nome']} / nota {ficha['nota_media']}")

    avaliacao_id, verificado = servicos.criar_avaliacao(
        produto_id=1,
        cliente_id=1,
        nota=5,
        titulo="Teste automatico de integracao",
        comentario="Documento criado pelo smoke_test para validar a integracao.",
        canal="site",
        tags=["teste-automatico"],
    )
    check("Avaliacao criada via integracao", bool(avaliacao_id), f"id {avaliacao_id}")
    check("Cliente marcado como verificado (comprou no PostgreSQL)", verificado)

    naorelacional.atualizar(avaliacao_id, nota=4)
    atualizada = naorelacional.listar(1, limite=50)
    check("Avaliacao alterada", any(a["id"] == avaliacao_id and a["nota"] == 4 for a in atualizada))

    naorelacional.excluir(avaliacao_id)
    restantes = [a for a in naorelacional.listar(1, limite=50) if a["id"] == avaliacao_id]
    check("Avaliacao excluida", len(restantes) == 0)

    ranking = servicos.ranking_produtos()
    check("Ranking integrado", len(ranking) > 0,
          f"{len(ranking)} produtos com vendas e nota")

    # 6. CRUD relacional completo
    nova_categoria = relacional.criar_categoria("Categoria de Teste")
    novo_produto = relacional.criar_produto(nova_categoria, "Produto de Teste", None, 99.90, 3)
    relacional.atualizar_produto(novo_produto, novo_preco=89.90, novo_estoque=5)
    relacional.excluir_produto(novo_produto)
    relacional.excluir_categoria(nova_categoria)
    check("CRUD relacional (categoria + produto)", True)

    print()
    if falhas:
        print(f"  {falhas} verificacao(oes) falharam.\n")
        return 1
    print("  Tudo verde.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
