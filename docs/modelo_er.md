# Modelo ER — Loja Aurora (PostgreSQL)

## Diagrama

```mermaid
erDiagram
    CATEGORIAS ||--o{ PRODUTOS : "classifica"
    CLIENTES   ||--o{ PEDIDOS  : "realiza"
    PEDIDOS    ||--|{ ITENS_PEDIDO : "contem"
    PRODUTOS   ||--o{ ITENS_PEDIDO : "aparece em"

    CATEGORIAS {
        int     id PK
        varchar nome UK
    }
    CLIENTES {
        int       id PK
        varchar   nome
        varchar   email UK
        char11    cpf UK
        varchar   cidade
        timestamp criado_em
    }
    PRODUTOS {
        int       id PK
        int       categoria_id FK
        varchar   nome
        text      descricao
        numeric   preco
        int       estoque
        boolean   ativo
        timestamp criado_em
    }
    PEDIDOS {
        int       id PK
        int       cliente_id FK
        varchar   status
        timestamp criado_em
    }
    ITENS_PEDIDO {
        int     pedido_id PK,FK
        int     produto_id PK,FK
        int     quantidade
        numeric preco_unitario
    }
```

Versão PlantUML em [`modelo_er.puml`](./modelo_er.puml).

## Entidades e chaves

| Entidade | PK | FKs | Regra de negócio |
|---|---|---|---|
| `categorias` | `id` | — | nome único |
| `clientes` | `id` | — | e-mail e CPF únicos; CHECK de formato |
| `produtos` | `id` | `categoria_id → categorias.id` | preço e estoque não negativos |
| `pedidos` | `id` | `cliente_id → clientes.id` | status restrito por CHECK |
| `itens_pedido` | (`pedido_id`, `produto_id`) | `pedido_id → pedidos.id`, `produto_id → produtos.id` | quantidade > 0; preço congelado no ato da compra |

## Relacionamentos

- **categorias 1 : N produtos** — cada produto pertence a uma categoria.
- **clientes 1 : N pedidos** — um cliente pode ter vários pedidos.
- **pedidos 1 : N itens_pedido** — pedido sem itens não existe (composição, `ON DELETE CASCADE`).
- **produtos 1 : N itens_pedido** — associação N:N entre pedidos e produtos resolvida pela tabela `itens_pedido`.

## Consultas com JOIN

1. `relacional.listar_pedidos()` — `pedidos ⨝ clientes ⨝ vw_pedido_total`.
2. `relacional.itens_do_pedido()` — `itens_pedido ⨝ produtos`.
3. `relacional.vendas_por_categoria()` — `categorias ⨝ produtos ⨝ itens_pedido ⨝ pedidos`, com `GROUP BY` e `SUM`.
4. `servicos.criar_avaliacao()` — `itens_pedido ⨝ pedidos` para decidir `verificado` no documento do MongoDB.
