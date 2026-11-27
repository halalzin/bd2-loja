-- ============================================================
-- Loja Aurora - dados iniciais (seed)
-- Execucao: psql -h localhost -U loja -d bd2_loja -f sql/02_seed.sql
-- Rode DEPOIS de 01_schema.sql.
-- Os IDs gerados aqui sao usados pelo script mongo/setup.js
-- (avaliacoes de exemplo apontam para produtos 1..8).
-- ============================================================

INSERT INTO categorias (nome) VALUES
    ('Notebooks'),
    ('Smartphones'),
    ('Perifericos'),
    ('Audio');

INSERT INTO clientes (nome, email, cpf, cidade) VALUES
    ('Ana Souza',        'ana.souza@email.com',        '11122233344', 'Sao Paulo'),
    ('Bruno Lima',       'bruno.lima@email.com',       '22233344455', 'Campinas'),
    ('Carla Mendes',     'carla.mendes@email.com',     '33344455566', 'Rio de Janeiro'),
    ('Diego Ferreira',   'diego.ferreira@email.com',   '44455566677', 'Belo Horizonte'),
    ('Elisa Rocha',      'elisa.rocha@email.com',      '55566677788', 'Curitiba');

INSERT INTO produtos (categoria_id, nome, descricao, preco, estoque) VALUES
    (1, 'Notebook Aurora 14',      'Ryzen 7, 16GB RAM, SSD 512GB',  4599.00, 12),
    (1, 'Notebook Aurora Pro 16',  'i7, 32GB RAM, RTX 4060',        8799.00,  5),
    (2, 'Smartphone Aurora X',     '6.5 polegadas, 256GB',          3299.00, 20),
    (2, 'Smartphone Aurora Lite',  '6.1 polegadas, 128GB',          1799.00, 30),
    (3, 'Teclado Mecanico K68',    'Switch marrom, ABNT2',           349.90, 45),
    (3, 'Mouse Aurora M2',         'Sensor 26000 DPI, sem fio',       249.90, 60),
    (4, 'Headset Aurora H7',       'Over-ear, ANC, Bluetooth 5.3',    899.00, 18),
    (4, 'Caixa de Som Mini',       'Portatil, 20W, IPX7',             399.00, 25);

INSERT INTO pedidos (cliente_id, status, criado_em) VALUES
    (1, 'ENTREGUE', now() - INTERVAL '20 days'),
    (2, 'ENTREGUE', now() - INTERVAL '15 days'),
    (3, 'PAGO',     now() - INTERVAL '7 days'),
    (4, 'ABERTO',   now() - INTERVAL '2 days'),
    (1, 'CANCELADO', now() - INTERVAL '30 days');

INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES
    (1, 1, 1, 4599.00),
    (1, 5, 2,  349.90),
    (2, 3, 1, 3299.00),
    (2, 7, 1,  899.00),
    (3, 4, 2, 1799.00),
    (3, 6, 1,  249.90),
    (4, 8, 1,  399.00),
    (5, 2, 1, 8799.00);

-- Ajusta o estoque com base nos pedidos ainda ativos (nao cancelados)
UPDATE produtos p
SET estoque = p.estoque - COALESCE(vendas.qtd, 0)
FROM (
    SELECT i.produto_id, SUM(i.quantidade) AS qtd
    FROM itens_pedido i
    JOIN pedidos p2 ON p2.id = i.pedido_id
    WHERE p2.status <> 'CANCELADO'
    GROUP BY i.produto_id
) AS vendas
WHERE p.id = vendas.produto_id;

SELECT setval('categorias_id_seq', (SELECT MAX(id) FROM categorias));
SELECT setval('clientes_id_seq',   (SELECT MAX(id) FROM clientes));
SELECT setval('produtos_id_seq',   (SELECT MAX(id) FROM produtos));
SELECT setval('pedidos_id_seq',    (SELECT MAX(id) FROM pedidos));
