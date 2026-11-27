-- ============================================================
-- Loja Aurora - Atividade Final Banco de Dados II
-- Banco relacional: PostgreSQL
-- Script de criacao do schema (Parte 1)
-- Execucao:  psql -h localhost -U loja -d bd2_loja -f sql/01_schema.sql
-- ============================================================

DROP TABLE IF EXISTS itens_pedido CASCADE;
DROP TABLE IF EXISTS pedidos     CASCADE;
DROP TABLE IF EXISTS produtos    CASCADE;
DROP TABLE IF EXISTS clientes    CASCADE;
DROP TABLE IF EXISTS categorias  CASCADE;

CREATE TABLE categorias (
    id    SERIAL       PRIMARY KEY,
    nome  VARCHAR(80)  NOT NULL UNIQUE
);

CREATE TABLE clientes (
    id        SERIAL       PRIMARY KEY,
    nome      VARCHAR(120) NOT NULL,
    email     VARCHAR(160) NOT NULL UNIQUE,
    cpf       CHAR(11)     NOT NULL UNIQUE,
    cidade    VARCHAR(80)  NOT NULL,
    criado_em TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT cpf_somente_digitos CHECK (cpf ~ '^[0-9]{11}$'),
    CONSTRAINT email_formato       CHECK (email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[A-Za-z]{2,}$')
);

CREATE TABLE produtos (
    id            SERIAL        PRIMARY KEY,
    categoria_id  INTEGER       NOT NULL REFERENCES categorias (id) ON DELETE RESTRICT,
    nome          VARCHAR(120)  NOT NULL,
    descricao     TEXT,
    preco         NUMERIC(10,2) NOT NULL CHECK (preco >= 0),
    estoque       INTEGER       NOT NULL DEFAULT 0 CHECK (estoque >= 0),
    ativo         BOOLEAN       NOT NULL DEFAULT TRUE,
    criado_em     TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE pedidos (
    id         SERIAL      PRIMARY KEY,
    cliente_id INTEGER     NOT NULL REFERENCES clientes (id) ON DELETE RESTRICT,
    status     VARCHAR(20) NOT NULL DEFAULT 'ABERTO',
    criado_em  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT status_valido CHECK (status IN ('ABERTO', 'PAGO', 'ENVIADO', 'ENTREGUE', 'CANCELADO'))
);

CREATE TABLE itens_pedido (
    pedido_id      INTEGER       NOT NULL REFERENCES pedidos (id)  ON DELETE CASCADE,
    produto_id     INTEGER       NOT NULL REFERENCES produtos (id) ON DELETE RESTRICT,
    quantidade     INTEGER       NOT NULL CHECK (quantidade > 0),
    preco_unitario NUMERIC(10,2) NOT NULL CHECK (preco_unitario >= 0),
    PRIMARY KEY (pedido_id, produto_id)
);

-- Indices das chaves estrangeiras: aceleram JOINs e a checagem de integridade
CREATE INDEX idx_produtos_categoria ON produtos (categoria_id);
CREATE INDEX idx_pedidos_cliente    ON pedidos  (cliente_id);
CREATE INDEX idx_itens_produto      ON itens_pedido (produto_id);
CREATE INDEX idx_pedidos_status     ON pedidos  (status);

-- View de apoio: total de cada pedido calculado no banco
CREATE OR REPLACE VIEW vw_pedido_total AS
SELECT p.id                AS pedido_id,
       p.cliente_id,
       p.status,
       p.criado_em,
       COALESCE(SUM(i.quantidade * i.preco_unitario), 0) AS total
FROM pedidos p
LEFT JOIN itens_pedido i ON i.pedido_id = p.id
GROUP BY p.id, p.cliente_id, p.status, p.criado_em;
