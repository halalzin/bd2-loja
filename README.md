# Loja Aurora — Atividade Final de Banco de Dados II

Aplicação de terminal para uma loja de eletrônicos que usa **dois bancos ao mesmo tempo**:
PostgreSQL para os dados transacionais (catálogo, clientes, pedidos) e MongoDB para as
avaliações dos produtos.

| Item | Definição |
|---|---|
| Tema | Loja de eletrônicos (Loja Aurora) |
| Linguagem | Python 3.10+ |
| Banco relacional | PostgreSQL 16 |
| Banco não relacional | MongoDB 7 |
| Interface | Terminal (menu numérico) |

## Integrantes

- Gustavo Halal
- Gustavo Alves
- Guilherme Lambrecht
- Carlos Zambrano

## Por que dois bancos?

O catálogo, os clientes e os pedidos têm **relações rígidas** entre si: um pedido precisa de
um cliente existente, um item precisa de um produto existente, o estoque é debitado em
transação, e o total do pedido é uma soma relacional. Isso pede chaves estrangeiras,
`CHECK`, isolamento transacional e `JOIN` — PostgreSQL resolve.

As avaliações são texto livre, quantidade variável de tags, e o formato muda com o tempo
(hoje tem `canal`, amanhã pode ter fotos ou votos). Isso é documento: schema flexível,
validação declarativa e consulta por agregação — MongoDB resolve.

Tentar colocar avaliação em tabela relacional exigiria tabela de tags, tabela de votos,
`ALTER TABLE` a cada campo novo. Tentar colocar pedido em documento exigiria validar
estoque e integridade na mão. Cada banco faz o que sabe fazer.

## Estrutura do projeto

```
.
├── app.py                  # entrada: python app.py
├── requirements.txt
├── docker-compose.yml      # sobe PostgreSQL + MongoDB e já roda os scripts abaixo
├── .env.example            # copie para .env para trocar host/porta/senha
├── sql/
│   ├── 01_schema.sql       # 5 tabelas, chaves, CHECKs, índices, view
│   └── 02_seed.sql         # dados iniciais
├── mongo/
│   └── setup.js            # coleção com $jsonSchema + índices + exemplos
├── scripts/
│   └── smoke_test.py       # confere conexões, JOIN, validator, regex, índice e integração
├── src/
│   ├── config.py           # carrega .env / variáveis de ambiente
│   ├── postgres.py         # conexão e cursor (psycopg2, fallback pg8000)
│   ├── relacional.py       # CRUD e consultas do PostgreSQL
│   ├── naorelacional.py    # CRUD e agregações do MongoDB
│   ├── servicos.py         # integração entre os dois bancos
│   └── main.py             # menus
└── docs/
    ├── modelo_er.md        # diagrama Mermaid + explicação
    └── modelo_er.puml      # mesmo diagrama em PlantUML
```

## Como executar

Pré-requisitos: Docker Desktop e Python 3.10+. Não é preciso instalar `psql` nem `mongosh`
na máquina — os dois já vêm dentro dos containers.

### 1. Criar o `.env`

```bash
copy .env.example .env        # Windows
# cp .env.example .env        # Linux/macOS
```

> **PostgreSQL já instalado no Windows?** Se existir um serviço `postgres.exe` usando a
> porta 5432, ele responde no lugar do container e a conexão falha com
> “autenticação do tipo senha falhou para o usuário loja” (com `psycopg2` aparece como
> `UnicodeDecodeError`). Troque `PG_PORT=5432` por `PG_PORT=5433` no `.env` — o
> `docker compose` e a aplicação leem o mesmo valor.

### 2. Subir os bancos (já cria tudo)

```bash
docker compose up -d --wait
```

Na **primeira** subida os containers executam sozinhos os scripts montados em
`/docker-entrypoint-initdb.d`:

- PostgreSQL: `sql/01_schema.sql` (tabelas, chaves, índices, view) e `sql/02_seed.sql`
  (dados iniciais);
- MongoDB: `mongo/setup.js` — cria a coleção `bd2_loja.avaliacoes` **com o validator
  `$jsonSchema`**, cria os índices e insere 6 avaliações de exemplo.

Para rodar os scripts de novo sem apagar os volumes (eles começam com `DROP`, então
recriam tudo):

```bash
docker compose exec postgres psql -U loja -d bd2_loja -f /docker-entrypoint-initdb.d/01_schema.sql
docker compose exec postgres psql -U loja -d bd2_loja -f /docker-entrypoint-initdb.d/02_seed.sql
docker compose exec mongo mongosh --quiet /docker-entrypoint-initdb.d/setup.js
```

(Rode no PowerShell ou no cmd. No Git Bash, coloque `MSYS_NO_PATHCONV=1` antes de cada
comando, senão ele transforma `/docker-entrypoint-initdb.d` em um caminho do Windows.)

Ou, para zerar tudo e deixar a inicialização automática rodar outra vez:
`docker compose down -v` e depois `docker compose up -d --wait`.

(Se preferir instalação local em vez de Docker: rode `sql/01_schema.sql`,
`sql/02_seed.sql` com `psql` e `mongo/setup.js` com `mongosh`, e ajuste o `.env`.)

### 3. Instalar dependências e rodar

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
python app.py
```

### 4. Conferir se está tudo no ar

```bash
python scripts/smoke_test.py
```

O script testa conexão com os dois bancos, as 5 tabelas, o `JOIN`, o validator, a regex,
o índice (`IXSCAN`), a integração, o CRUD completo e apaga o que criou no final.

## O que a aplicação faz

Menu principal:

```
1 - Categorias   2 - Produtos     3 - Clientes
4 - Pedidos      5 - Avaliações   6 - Relatórios / Integração
7 - Diagnóstico  0 - Sair
```

**PostgreSQL (Parte 1)** — 5 tabelas relacionadas: `categorias`, `clientes`, `produtos`,
`pedidos`, `itens_pedido`. Inclusão, consulta, alteração e exclusão em todas elas, com
consultas `JOIN`:

- pedidos + clientes + total calculado pela view `vw_pedido_total`;
- itens do pedido + nome do produto;
- vendas por categoria (4 tabelas + `GROUP BY`);
- top produtos por unidades vendidas.

**MongoDB (Parte 2)** — coleção `avaliacoes`:

- inclusão, consulta, alteração e exclusão de documentos;
- validação `$jsonSchema` com campos obrigatórios (`required`), tipos (`bsonType`),
  `minimum`/`maximum` na nota, `minLength`/`maxLength` em título e comentário,
  `enum` no canal e `pattern` nas tags (`^[a-z0-9-]{3,24}$`);
- índice composto `{ produto_id: 1, criado_em: -1 }`.

**Integração (Parte 3)** — três funcionalidades usam os dois bancos:

1. **Ficha do produto** (`2 → 5`): nome, preço e estoque vêm do PostgreSQL; nota média,
   quantidade de avaliações e últimas avaliações vêm do MongoDB.
2. **Nova avaliação** (`5 → 2`): o produto e o cliente são conferidos no PostgreSQL antes
   do `insert` no MongoDB; o campo `verificado` é calculado consultando `itens_pedido ⨝ pedidos`
   — só recebe `true` quem realmente comprou aquele produto.
3. **Ranking de produtos** (`6 → 3`): unidades vendidas e receita (PostgreSQL) ao lado da
   nota média (MongoDB), ordenado por nota.

## Validação, regex e índice (para a apresentação)

**Documento inválido** (`7 → 2`) tenta inserir um documento com `nota: 9`, título de 4
caracteres, comentário curto, canal `telefone` e tag `TAG INVALIDA`. O MongoDB recusa o
`insert` (erro `121 DocumentValidationFailure`) e a aplicação traduz o detalhe devolvido:

```
nota: deve ser <= 5 (recebido: 9)
titulo: minimo de 8 caracteres (recebido: 'Ruim')
comentario: minimo de 20 caracteres (recebido: 'curto')
canal: valores permitidos: site, app, loja-fisica (recebido: 'telefone')
tags[0]: deve casar com o pattern ^[a-z0-9-]{3,24}$ (recebido: 'TAG INVALIDA')
```

**Expressão regular** (`5 → 5` ou `7 → 3`) busca por trecho do título:

```js
db.avaliacoes.find({ titulo: { $regex: "teclado", $options: "i" } })
```

**Índice** (`7 → 4`) mostra o plano de execução:

```
Etapas ....: FETCH <- IXSCAN
Índice ....: idx_produto_data
```

Por que `{ produto_id: 1, criado_em: -1 }`: toda consulta de avaliação na aplicação filtra
por produto e ordena da mais recente para a mais antiga. Com esse índice o MongoDB faz
`IXSCAN` na faixa exata do produto e já entrega na ordem da data, sem `COLLSCAN` e sem
`SORT` em memória (que tem limite de 32 MB). O prefixo `produto_id` também serve consultas
que usam só o produto; a média por agregação (`$match` + `$group`) usa o mesmo índice.

## Mapa do checklist

| Requisito | Onde está |
|---|---|
| Conecta ao PostgreSQL | `src/postgres.py`, menu `7 → 1` |
| Conecta ao MongoDB | `src/naorelacional.py`, menu `7 → 1` |
| 3+ tabelas relacionadas | `sql/01_schema.sql` (5 tabelas) |
| Inclusão, consulta, alteração, exclusão | menus 1 a 5 |
| Consulta com `JOIN` | `relacional.listar_pedidos`, `itens_do_pedido`, `vendas_por_categoria` |
| `$jsonSchema` | `mongo/setup.js` |
| Validação com regex (`pattern`) | `tags` em `mongo/setup.js` |
| Índice no MongoDB | `idx_produto_data` em `mongo/setup.js` |
| Funcionalidade integrada | `src/servicos.py` (ficha, avaliação verificada, ranking) |
| Modelo ER | `docs/modelo_er.md` e `docs/modelo_er.puml` |
| Scripts SQL e MongoDB | `sql/` e `mongo/` |

## Notas

- Senhas do `docker-compose.yml` são de ambiente local de estudo. Em produção, use `.env`
  fora do versionamento.
- Valores monetários usam `NUMERIC(10,2)` e `Decimal` no Python — nada de `float` para
  dinheiro.
- `src/postgres.py` usa `psycopg2` quando disponível e cai para `pg8000` (puro Python) em
  interpretadores sem wheel compilada.
