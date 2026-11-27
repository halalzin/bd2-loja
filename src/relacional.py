"""Regras de negocio do banco relacional (PostgreSQL).

Todas as consultas usam parametros (%s) - nada de concatenar string.
Erros de negocio sobem como ValueError com mensagem pronta para o menu.
"""

from __future__ import annotations

from decimal import Decimal

from . import postgres

STATUS_VALIDOS = ("ABERTO", "PAGO", "ENVIADO", "ENTREGUE", "CANCELADO")


# ---------------------------------------------------------------- categorias
def listar_categorias() -> list[dict]:
    return postgres.all(
        """
        SELECT c.id, c.nome, COUNT(p.id) AS qtd_produtos
        FROM categorias c
        LEFT JOIN produtos p ON p.categoria_id = c.id
        GROUP BY c.id, c.nome
        ORDER BY c.nome
        """
    )


def criar_categoria(nome: str) -> int:
    nome = nome.strip()
    if not nome:
        raise ValueError("O nome da categoria nao pode ficar vazio.")
    linha = postgres.one(
        "INSERT INTO categorias (nome) VALUES (%s) RETURNING id", (nome,)
    )
    return int(linha["id"])


def excluir_categoria(categoria_id: int) -> None:
    try:
        postgres.run("DELETE FROM categorias WHERE id = %s", (categoria_id,))
    except Exception as erro:  # ForeignKeyViolation
        raise ValueError(
            "Categoria possui produtos vinculados. Remova ou mova os produtos antes."
        ) from erro


# ------------------------------------------------------------------ produtos
def listar_produtos(busca: str | None = None) -> list[dict]:
    sql = """
        SELECT p.id, p.nome, c.nome AS categoria, p.preco, p.estoque, p.ativo
        FROM produtos p
        JOIN categorias c ON c.id = p.categoria_id
    """
    params: tuple = ()
    if busca:
        sql += " WHERE p.nome ILIKE %s"
        params = (f"%{busca}%",)
    sql += " ORDER BY c.nome, p.nome"
    return postgres.all(sql, params)


def buscar_produto(produto_id: int) -> dict | None:
    return postgres.one(
        """
        SELECT p.id, p.nome, p.descricao, p.preco, p.estoque, p.ativo,
               c.nome AS categoria, p.categoria_id
        FROM produtos p
        JOIN categorias c ON c.id = p.categoria_id
        WHERE p.id = %s
        """,
        (produto_id,),
    )


def produto_existe(produto_id: int) -> bool:
    return postgres.one("SELECT 1 AS ok FROM produtos WHERE id = %s", (produto_id,)) is not None


def criar_produto(
    categoria_id: int, nome: str, descricao: str | None, preco: Decimal | float, estoque: int
) -> int:
    if float(preco) < 0:
        raise ValueError("Preco nao pode ser negativo.")
    if estoque < 0:
        raise ValueError("Estoque nao pode ser negativo.")
    linha = postgres.one(
        """
        INSERT INTO produtos (categoria_id, nome, descricao, preco, estoque)
        VALUES (%s, %s, %s, %s, %s) RETURNING id
        """,
        (categoria_id, nome.strip(), descricao, Decimal(str(preco)), estoque),
    )
    return int(linha["id"])


def atualizar_produto(
    produto_id: int,
    novo_preco: Decimal | float | None = None,
    novo_estoque: int | None = None,
    ativo: bool | None = None,
) -> None:
    campos, valores = [], []
    if novo_preco is not None:
        campos.append("preco = %s")
        valores.append(Decimal(str(novo_preco)))
    if novo_estoque is not None:
        campos.append("estoque = %s")
        valores.append(novo_estoque)
    if ativo is not None:
        campos.append("ativo = %s")
        valores.append(ativo)
    if not campos:
        raise ValueError("Nada para atualizar.")
    valores.append(produto_id)
    postgres.run(f"UPDATE produtos SET {', '.join(campos)} WHERE id = %s", tuple(valores))


def excluir_produto(produto_id: int) -> None:
    try:
        removidos = postgres.run("DELETE FROM produtos WHERE id = %s", (produto_id,))
    except Exception as erro:
        raise ValueError(
            "Produto aparece em pedidos e nao pode ser excluido. Marque como inativo."
        ) from erro
    if removidos == 0:
        raise ValueError("Produto nao encontrado.")


# ------------------------------------------------------------------ clientes
def listar_clientes() -> list[dict]:
    return postgres.all(
        """
        SELECT c.id, c.nome, c.email, c.cidade, COUNT(p.id) AS qtd_pedidos
        FROM clientes c
        LEFT JOIN pedidos p ON p.cliente_id = c.id
        GROUP BY c.id, c.nome, c.email, c.cidade
        ORDER BY c.nome
        """
    )


def cliente_existe(cliente_id: int) -> bool:
    return postgres.one("SELECT 1 AS ok FROM clientes WHERE id = %s", (cliente_id,)) is not None


def criar_cliente(nome: str, email: str, cpf: str, cidade: str) -> int:
    cpf = "".join(filter(str.isdigit, cpf))
    if len(cpf) != 11:
        raise ValueError("CPF deve ter 11 digitos.")
    linha = postgres.one(
        """
        INSERT INTO clientes (nome, email, cpf, cidade)
        VALUES (%s, %s, %s, %s) RETURNING id
        """,
        (nome.strip(), email.strip().lower(), cpf, cidade.strip()),
    )
    return int(linha["id"])


def atualizar_cliente(cliente_id: int, nome: str, email: str, cidade: str) -> None:
    postgres.run(
        "UPDATE clientes SET nome = %s, email = %s, cidade = %s WHERE id = %s",
        (nome.strip(), email.strip().lower(), cidade.strip(), cliente_id),
    )


def excluir_cliente(cliente_id: int) -> None:
    try:
        postgres.run("DELETE FROM clientes WHERE id = %s", (cliente_id,))
    except Exception as erro:
        raise ValueError("Cliente possui pedidos e nao pode ser excluido.") from erro


# ------------------------------------------------------------------- pedidos
def criar_pedido(cliente_id: int, itens: list[tuple[int, int]]) -> dict:
    """Cria pedido, valida estoque, baixa estoque e devolve id + total."""
    if not itens:
        raise ValueError("Informe pelo menos um item.")

    with postgres.conexao() as tx:
        if tx.one("SELECT 1 AS ok FROM clientes WHERE id = %s", (cliente_id,)) is None:
            raise ValueError("Cliente nao encontrado.")

        pedido = tx.one(
            "INSERT INTO pedidos (cliente_id) VALUES (%s) RETURNING id", (cliente_id,)
        )
        pedido_id = int(pedido["id"])
        total = Decimal("0")

        for produto_id, quantidade in itens:
            if quantidade <= 0:
                raise ValueError("Quantidade precisa ser maior que zero.")
            produto = tx.one(
                "SELECT nome, preco, estoque FROM produtos WHERE id = %s FOR UPDATE",
                (produto_id,),
            )
            if produto is None:
                raise ValueError(f"Produto {produto_id} nao existe.")
            if produto["estoque"] < quantidade:
                raise ValueError(
                    f"Estoque insuficiente para '{produto['nome']}' "
                    f"(disponivel: {produto['estoque']})."
                )
            tx.run(
                """
                INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario)
                VALUES (%s, %s, %s, %s)
                """,
                (pedido_id, produto_id, quantidade, produto["preco"]),
            )
            tx.run(
                "UPDATE produtos SET estoque = estoque - %s WHERE id = %s",
                (quantidade, produto_id),
            )
            total += Decimal(produto["preco"]) * quantidade

        return {"pedido_id": pedido_id, "total": total}


def listar_pedidos() -> list[dict]:
    return postgres.all(
        """
        SELECT p.id, c.nome AS cliente, c.email, p.status, p.criado_em, t.total
        FROM pedidos p
        JOIN clientes c ON c.id = p.cliente_id
        JOIN vw_pedido_total t ON t.pedido_id = p.id
        ORDER BY p.criado_em DESC
        """
    )


def itens_do_pedido(pedido_id: int) -> list[dict]:
    return postgres.all(
        """
        SELECT pr.nome AS produto, i.quantidade, i.preco_unitario,
               (i.quantidade * i.preco_unitario) AS subtotal
        FROM itens_pedido i
        JOIN produtos pr ON pr.id = i.produto_id
        WHERE i.pedido_id = %s
        ORDER BY pr.nome
        """,
        (pedido_id,),
    )


def atualizar_status(pedido_id: int, status: str) -> None:
    status = status.upper()
    if status not in STATUS_VALIDOS:
        raise ValueError(f"Status invalido. Use: {', '.join(STATUS_VALIDOS)}")
    afetados = postgres.run(
        "UPDATE pedidos SET status = %s WHERE id = %s", (status, pedido_id)
    )
    if afetados == 0:
        raise ValueError("Pedido nao encontrado.")


def cancelar_pedido(pedido_id: int) -> None:
    """Cancela o pedido e devolve o estoque dos itens."""
    with postgres.conexao() as tx:
        pedido = tx.one("SELECT status FROM pedidos WHERE id = %s", (pedido_id,))
        if pedido is None:
            raise ValueError("Pedido nao encontrado.")
        if pedido["status"] == "CANCELADO":
            raise ValueError("Pedido ja esta cancelado.")

        itens = tx.all(
            "SELECT produto_id, quantidade FROM itens_pedido WHERE pedido_id = %s",
            (pedido_id,),
        )
        for item in itens:
            tx.run(
                "UPDATE produtos SET estoque = estoque + %s WHERE id = %s",
                (item["quantidade"], item["produto_id"]),
            )
        tx.run("UPDATE pedidos SET status = 'CANCELADO' WHERE id = %s", (pedido_id,))


# ---------------------------------------------------------------- relatorios
def vendas_por_categoria() -> list[dict]:
    return postgres.all(
        """
        SELECT c.nome AS categoria,
               COUNT(DISTINCT p.id)                       AS pedidos,
               SUM(i.quantidade)                          AS itens_vendidos,
               SUM(i.quantidade * i.preco_unitario)       AS receita
        FROM categorias c
        JOIN produtos p      ON p.categoria_id = c.id
        JOIN itens_pedido i  ON i.produto_id = p.id
        JOIN pedidos pd      ON pd.id = i.pedido_id
        WHERE pd.status <> 'CANCELADO'
        GROUP BY c.nome
        ORDER BY receita DESC
        """
    )


def top_produtos(limite: int = 5) -> list[dict]:
    return postgres.all(
        """
        SELECT p.id, p.nome, c.nome AS categoria,
               SUM(i.quantidade)                    AS unidades,
               SUM(i.quantidade * i.preco_unitario) AS receita
        FROM produtos p
        JOIN categorias c   ON c.id = p.categoria_id
        JOIN itens_pedido i ON i.produto_id = p.id
        JOIN pedidos pd     ON pd.id = i.pedido_id
        WHERE pd.status <> 'CANCELADO'
        GROUP BY p.id, p.nome, c.nome
        ORDER BY unidades DESC
        LIMIT %s
        """,
        (limite,),
    )


def estoque_baixo(limite: int = 10) -> list[dict]:
    return postgres.all(
        """
        SELECT id, nome, estoque FROM produtos
        WHERE estoque <= %s AND ativo = TRUE
        ORDER BY estoque
        """,
        (limite,),
    )
