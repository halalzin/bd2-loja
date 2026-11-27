"""Loja Aurora - aplicacao de terminal (Atividade Final BD2).

Banco relacional: PostgreSQL  |  Banco de documentos: MongoDB
Executar com:  python app.py   (ou: python -m src.main)
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from . import naorelacional, relacional, servicos
from . import postgres as pg

LARGURA = 78


# ------------------------------------------------------------------ helpers
def linha(caractere: str = "=") -> None:
    print(caractere * LARGURA)


def titulo(texto: str) -> None:
    linha()
    print(texto.center(LARGURA))
    linha()


def aviso(texto: str) -> None:
    print(f"  ! {texto}")


def ok(texto: str) -> None:
    print(f"  + {texto}")


def pausar() -> None:
    input("\n  ENTER para continuar...")


def ler_inteiro(rotulo: str, minimo: int | None = None) -> int:
    while True:
        bruto = input(f"  {rotulo}: ").strip()
        try:
            valor = int(bruto)
        except ValueError:
            aviso("Digite um numero inteiro.")
            continue
        if minimo is not None and valor < minimo:
            aviso(f"Valor minimo: {minimo}.")
            continue
        return valor


def ler_decimal(rotulo: str) -> Decimal:
    while True:
        bruto = input(f"  {rotulo}: ").strip().replace(",", ".")
        try:
            return Decimal(bruto)
        except InvalidOperation:
            aviso("Digite um numero valido (ex: 1499.90).")


def ler_texto(rotulo: str, obrigatorio: bool = True) -> str:
    while True:
        valor = input(f"  {rotulo}: ").strip()
        if valor or not obrigatorio:
            return valor
        aviso("Campo obrigatorio.")


def tabela(colunas: list[str], larguras: list[int], linhas: list[list[str]]) -> None:
    cabecalho = " " + " | ".join(c.ljust(w) for c, w in zip(colunas, larguras))
    print(cabecalho)
    print(" " + "-+-".join("-" * w for w in larguras))
    for linha_dados in linhas:
        print(" " + " | ".join(str(v).ljust(w) for v, w in zip(linha_dados, larguras)))


def dinheiro(valor) -> str:
    return f"R$ {Decimal(str(valor)):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def executar(acao, *args, **kwargs):
    """Executa uma operacao tratando erros de negocio e de banco."""
    try:
        return acao(*args, **kwargs)
    except ValueError as erro:
        aviso(str(erro))
    except Exception as erro:  # erro de driver: mostra a mensagem crua
        aviso(f"Erro: {erro}")
    return None


# --------------------------------------------------------------- categorias
def menu_categorias() -> None:
    while True:
        titulo("CATEGORIAS  (PostgreSQL)")
        print("  1 - Listar   2 - Criar   3 - Excluir   0 - Voltar")
        opcao = input("  Opcao: ").strip()

        if opcao == "1":
            dados = executar(relacional.listar_categorias) or []
            tabela(["ID", "Categoria", "Produtos"], [5, 30, 8],
                   [[d["id"], d["nome"], d["qtd_produtos"]] for d in dados])
        elif opcao == "2":
            nome = ler_texto("Nome da categoria")
            novo = executar(relacional.criar_categoria, nome)
            if novo:
                ok(f"Categoria criada com id {novo}.")
        elif opcao == "3":
            executar(relacional.excluir_categoria, ler_inteiro("ID da categoria"))
            ok("Operacao concluida.")
        elif opcao == "0":
            return
        else:
            aviso("Opcao invalida.")


# ------------------------------------------------------------------ produtos
def menu_produtos() -> None:
    while True:
        titulo("PRODUTOS  (PostgreSQL)")
        print("  1 - Listar        2 - Buscar por nome   3 - Criar")
        print("  4 - Atualizar     5 - Ficha + nota media (integracao)   6 - Excluir   0 - Voltar")
        opcao = input("  Opcao: ").strip()

        if opcao == "1":
            dados = executar(relacional.listar_produtos) or []
            tabela(["ID", "Produto", "Categoria", "Preco", "Estoque"], [4, 26, 14, 14, 8],
                   [[d["id"], d["nome"], d["categoria"], dinheiro(d["preco"]), d["estoque"]]
                    for d in dados])
        elif opcao == "2":
            termo = ler_texto("Termo de busca")
            dados = executar(relacional.listar_produtos, termo) or []
            tabela(["ID", "Produto", "Categoria", "Preco", "Estoque"], [4, 26, 14, 14, 8],
                   [[d["id"], d["nome"], d["categoria"], dinheiro(d["preco"]), d["estoque"]]
                    for d in dados])
        elif opcao == "3":
            categorias = executar(relacional.listar_categorias) or []
            tabela(["ID", "Categoria"], [5, 30], [[c["id"], c["nome"]] for c in categorias])
            novo = executar(
                relacional.criar_produto,
                ler_inteiro("ID da categoria", 1),
                ler_texto("Nome do produto"),
                ler_texto("Descricao", obrigatorio=False) or None,
                ler_decimal("Preco"),
                ler_inteiro("Estoque inicial", 0),
            )
            if novo:
                ok(f"Produto criado com id {novo}.")
        elif opcao == "4":
            produto_id = ler_inteiro("ID do produto", 1)
            preco = None
            estoque = None
            if input("  Alterar preco? (s/N): ").strip().lower() == "s":
                preco = ler_decimal("Novo preco")
            if input("  Alterar estoque? (s/N): ").strip().lower() == "s":
                estoque = ler_inteiro("Novo estoque", 0)
            if preco is not None or estoque is not None:
                executar(relacional.atualizar_produto, produto_id, preco, estoque)
                ok("Produto atualizado.")
            else:
                aviso("Nada alterado.")
        elif opcao == "5":
            produto_id = ler_inteiro("ID do produto", 1)
            ficha = executar(servicos.ficha_produto, produto_id)
            if ficha:
                titulo(f"FICHA: {ficha['nome']}")
                print(f"  Categoria .....: {ficha['categoria']}")
                print(f"  Preco .........: {dinheiro(ficha['preco'])}")
                print(f"  Estoque .......: {ficha['estoque']}")
                print(f"  Descricao .....: {ficha['descricao'] or '-'}")
                linha("-")
                print("  Dados do MongoDB:")
                if ficha["qtd_avaliacoes"]:
                    print(f"  Nota media ....: {ficha['nota_media']:.1f} / 5 "
                          f"({ficha['qtd_avaliacoes']} avaliacoes)")
                    print(f"  Ultima ........: {ficha['ultima_avaliacao']}")
                else:
                    print("  Sem avaliacoes registradas.")
                for item in naorelacional.listar(produto_id, limite=5):
                    print(f"    - [{item['nota']}] {item['titulo']}")
        elif opcao == "6":
            executar(relacional.excluir_produto, ler_inteiro("ID do produto", 1))
            ok("Operacao concluida.")
        elif opcao == "0":
            return
        else:
            aviso("Opcao invalida.")


# ------------------------------------------------------------------ clientes
def menu_clientes() -> None:
    while True:
        titulo("CLIENTES  (PostgreSQL)")
        print("  1 - Listar   2 - Criar   3 - Atualizar   4 - Excluir   0 - Voltar")
        opcao = input("  Opcao: ").strip()

        if opcao == "1":
            dados = executar(relacional.listar_clientes) or []
            tabela(["ID", "Nome", "E-mail", "Cidade", "Pedidos"], [4, 20, 26, 16, 7],
                   [[d["id"], d["nome"], d["email"], d["cidade"], d["qtd_pedidos"]]
                    for d in dados])
        elif opcao == "2":
            novo = executar(
                relacional.criar_cliente,
                ler_texto("Nome"),
                ler_texto("E-mail"),
                ler_texto("CPF (11 digitos)"),
                ler_texto("Cidade"),
            )
            if novo:
                ok(f"Cliente criado com id {novo}.")
        elif opcao == "3":
            cliente_id = ler_inteiro("ID do cliente", 1)
            executar(
                relacional.atualizar_cliente,
                cliente_id,
                ler_texto("Novo nome"),
                ler_texto("Novo e-mail"),
                ler_texto("Nova cidade"),
            )
            ok("Cliente atualizado.")
        elif opcao == "4":
            executar(relacional.excluir_cliente, ler_inteiro("ID do cliente", 1))
            ok("Operacao concluida.")
        elif opcao == "0":
            return
        else:
            aviso("Opcao invalida.")


# ------------------------------------------------------------------- pedidos
def menu_pedidos() -> None:
    while True:
        titulo("PEDIDOS  (PostgreSQL)")
        print("  1 - Listar (JOIN)   2 - Criar   3 - Ver itens")
        print("  4 - Alterar status  5 - Cancelar e devolver estoque   0 - Voltar")
        opcao = input("  Opcao: ").strip()

        if opcao == "1":
            dados = executar(relacional.listar_pedidos) or []
            tabela(["ID", "Cliente", "Status", "Total", "Data"], [4, 20, 11, 14, 20],
                   [[d["id"], d["cliente"], d["status"], dinheiro(d["total"]),
                     d["criado_em"].strftime("%d/%m/%Y %H:%M")] for d in dados])
        elif opcao == "2":
            cliente_id = ler_inteiro("ID do cliente", 1)
            itens: list[tuple[int, int]] = []
            while True:
                produto_id = ler_inteiro("ID do produto (0 para fechar o pedido)", 0)
                if produto_id == 0:
                    break
                itens.append((produto_id, ler_inteiro("Quantidade", 1)))
                ok(f"Item adicionado (produto {produto_id}).")
            resultado = executar(relacional.criar_pedido, cliente_id, itens)
            if resultado:
                ok(f"Pedido {resultado['pedido_id']} criado. Total: {dinheiro(resultado['total'])}")
        elif opcao == "3":
            pedido_id = ler_inteiro("ID do pedido", 1)
            itens = executar(relacional.itens_do_pedido, pedido_id) or []
            tabela(["Produto", "Qtd", "Preco un.", "Subtotal"], [28, 5, 14, 14],
                   [[i["produto"], i["quantidade"], dinheiro(i["preco_unitario"]),
                     dinheiro(i["subtotal"])] for i in itens])
        elif opcao == "4":
            pedido_id = ler_inteiro("ID do pedido", 1)
            print("  Status: ABERTO, PAGO, ENVIADO, ENTREGUE, CANCELADO")
            status = ler_texto("Novo status").upper()
            if status == "CANCELADO":
                executar(relacional.cancelar_pedido, pedido_id)
            else:
                executar(relacional.atualizar_status, pedido_id, status)
            ok("Status atualizado.")
        elif opcao == "5":
            executar(relacional.cancelar_pedido, ler_inteiro("ID do pedido", 1))
            ok("Pedido cancelado e estoque devolvido.")
        elif opcao == "0":
            return
        else:
            aviso("Opcao invalida.")


# ---------------------------------------------------------------- avaliacoes
def menu_avaliacoes() -> None:
    while True:
        titulo("AVALIACOES  (MongoDB)")
        print("  1 - Listar por produto   2 - Criar   3 - Atualizar nota")
        print("  4 - Excluir              5 - Buscar titulo (regex)   0 - Voltar")
        opcao = input("  Opcao: ").strip()

        if opcao == "1":
            produto_id = ler_inteiro("ID do produto", 1)
            dados = executar(naorelacional.listar, produto_id) or []
            if not dados:
                aviso("Nenhuma avaliacao para este produto.")
            for d in dados:
                print(f"  [{d['nota']}] {d['titulo']}  ({d['canal']}, "
                      f"{'verificada' if d.get('verificado') else 'nao verificada'})")
                print(f"      {d['comentario']}")
                print(f"      id={d['id']}  tags={d.get('tags', [])}  {d['criado_em']}")
        elif opcao == "2":
            print("  Produto e cliente precisam existir no PostgreSQL.")
            produto_id = ler_inteiro("ID do produto", 1)
            cliente_id = ler_inteiro("ID do cliente", 1)
            nota = ler_inteiro("Nota (1 a 5)", 1)
            titulo_txt = ler_texto("Titulo (8 a 80 caracteres)")
            comentario = ler_texto("Comentario (20 a 1000 caracteres)")
            print("  Canal: site | app | loja-fisica")
            canal = ler_texto("Canal")
            tags_brutas = ler_texto("Tags separadas por virgula (opcional)", obrigatorio=False)
            tags = [t.strip().lower() for t in tags_brutas.split(",") if t.strip()] or None
            resultado = executar(
                servicos.criar_avaliacao,
                produto_id, cliente_id, nota, titulo_txt, comentario, canal, tags,
            )
            if resultado:
                avaliacao_id, verificado = resultado
                ok(f"Avaliacao gravada no MongoDB (id {avaliacao_id}).")
                ok(f"Compra conferida no PostgreSQL: "
                   f"{'sim' if verificado else 'nao'} -> campo verificado.")
        elif opcao == "3":
            avaliacao_id = ler_texto("ID da avaliacao (ObjectId)")
            nota = ler_inteiro("Nova nota (1 a 5)", 1)
            comentario = ler_texto("Novo comentario (ENTER mantem)", obrigatorio=False)
            executar(naorelacional.atualizar, avaliacao_id, nota, comentario or None)
            ok("Avaliacao atualizada.")
        elif opcao == "4":
            executar(naorelacional.excluir, ler_texto("ID da avaliacao (ObjectId)"))
            ok("Avaliacao removida.")
        elif opcao == "5":
            termo = ler_texto("Trecho do titulo")
            dados = executar(naorelacional.buscar_por_titulo, termo) or []
            for d in dados:
                print(f"  [{d['nota']}] {d['titulo']}  -> produto {d['produto_id']}")
            if not dados:
                aviso("Nenhum titulo encontrado.")
        elif opcao == "0":
            return
        else:
            aviso("Opcao invalida.")


# --------------------------------------------------------------- relatorios
def menu_relatorios() -> None:
    while True:
        titulo("RELATORIOS E INTEGRACAO")
        print("  1 - Vendas por categoria (JOIN)     2 - Top produtos (JOIN)")
        print("  3 - Ranking: vendas + nota media    4 - Categorias + nota media")
        print("  5 - Estoque baixo                   0 - Voltar")
        opcao = input("  Opcao: ").strip()

        if opcao == "1":
            dados = executar(relacional.vendas_por_categoria) or []
            tabela(["Categoria", "Pedidos", "Itens", "Receita"], [18, 8, 8, 16],
                   [[d["categoria"], d["pedidos"], d["itens_vendidos"], dinheiro(d["receita"])]
                    for d in dados])
        elif opcao == "2":
            dados = executar(relacional.top_produtos, 10) or []
            tabela(["ID", "Produto", "Categoria", "Unid.", "Receita"], [4, 26, 14, 6, 16],
                   [[d["id"], d["nome"], d["categoria"], d["unidades"], dinheiro(d["receita"])]
                    for d in dados])
        elif opcao == "3":
            dados = executar(servicos.ranking_produtos) or []
            tabela(["Pos", "Produto", "Categoria", "Unid.", "Nota", "Aval."],
                   [4, 24, 14, 6, 6, 6],
                   [[i + 1, d["nome"], d["categoria"], d["unidades"],
                     d["nota_media"] if d["nota_media"] is not None else "-",
                     d["qtd_avaliacoes"]] for i, d in enumerate(dados)])
            print("\n  Unidades/receita: PostgreSQL   |   Nota: MongoDB")
        elif opcao == "4":
            dados = executar(servicos.resumo_por_categoria) or []
            tabela(["Categoria", "Itens", "Receita", "Nota media"], [18, 8, 16, 11],
                   [[d["categoria"], d["itens_vendidos"], dinheiro(d["receita"]),
                     d["nota_media_categoria"] if d["nota_media_categoria"] is not None else "-"]
                    for d in dados])
        elif opcao == "5":
            dados = executar(relacional.estoque_baixo, 10) or []
            tabela(["ID", "Produto", "Estoque"], [4, 32, 8],
                   [[d["id"], d["nome"], d["estoque"]] for d in dados])
        elif opcao == "0":
            return
        else:
            aviso("Opcao invalida.")


# --------------------------------------------------------------- diagnostico
def menu_diagnostico() -> None:
    while True:
        titulo("DIAGNOSTICO (para a apresentacao)")
        print("  1 - Testar conexoes          2 - Documento invalido ($jsonSchema)")
        print("  3 - Busca por regex          4 - Plano de execucao do indice")
        print("  5 - Contagem por banco       0 - Voltar")
        opcao = input("  Opcao: ").strip()

        if opcao == "1":
            try:
                pg.one("SELECT version() AS v")
                ok("PostgreSQL: conectado.")
            except Exception as erro:
                aviso(f"PostgreSQL: {erro}")
            try:
                naorelacional.ping()
                ok(f"MongoDB: conectado em {naorelacional.colecao().full_name}.")
            except Exception as erro:
                aviso(f"MongoDB: {erro}")
        elif opcao == "2":
            print("  Tentando inserir nota=9, canal invalido, tag fora do pattern...")
            print(executar(naorelacional.documento_invalido))
        elif opcao == "3":
            termo = ler_texto("Expressao/trocho")
            for d in (executar(naorelacional.buscar_por_titulo, termo) or []):
                print(f"  [{d['nota']}] {d['titulo']}")
        elif opcao == "4":
            produto_id = ler_inteiro("ID do produto", 1)
            plano = executar(naorelacional.plano_de_execucao, produto_id)
            if plano:
                print(f"  Etapas ....: {' <- '.join(plano['etapas'])}")
                print(f"  Indice ....: {plano.get('indice') or 'COLLSCAN (sem indice)'}")
        elif opcao == "5":
            conta_pg = (executar(pg.one, "SELECT "
                                 "(SELECT COUNT(*) FROM clientes)::int AS clientes, "
                                 "(SELECT COUNT(*) FROM produtos)::int AS produtos, "
                                 "(SELECT COUNT(*) FROM pedidos)::int AS pedidos") or {})
            if conta_pg:
                print(f"  PostgreSQL: {conta_pg['clientes']} clientes, "
                      f"{conta_pg['produtos']} produtos, {conta_pg['pedidos']} pedidos")
            print(f"  MongoDB ...: {executar(naorelacional.colecao().count_documents, {})} avaliacoes")
        elif opcao == "0":
            return
        else:
            aviso("Opcao invalida.")


# ---------------------------------------------------------------------- main
def main() -> int:
    print("\n  Loja Aurora - Banco de Dados II")
    print(f"  Drivers: PostgreSQL({pg.driver()}) + MongoDB(pymongo)\n")

    try:
        naorelacional.garantir_indices()
    except Exception as erro:
        aviso(f"MongoDB indisponivel: {erro}")

    opcoes = {
        "1": menu_categorias,
        "2": menu_produtos,
        "3": menu_clientes,
        "4": menu_pedidos,
        "5": menu_avaliacoes,
        "6": menu_relatorios,
        "7": menu_diagnostico,
    }

    while True:
        titulo("LOJA AURORA  -  PostgreSQL + MongoDB")
        print("  1 - Categorias   2 - Produtos     3 - Clientes")
        print("  4 - Pedidos      5 - Avaliacoes   6 - Relatorios / Integracao")
        print("  7 - Diagnostico  0 - Sair")
        opcao = input("  Opcao: ").strip()

        if opcao == "0":
            break
        acao = opcoes.get(opcao)
        if acao is None:
            aviso("Opcao invalida.")
            continue
        try:
            acao()
        except (KeyboardInterrupt, EOFError):
            print()
            continue

    naorelacional.fechar()
    print("  Ate a proxima.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
