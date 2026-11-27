// ============================================================
// Loja Aurora - MongoDB (Parte 2)
// Colecao: avaliacoes
// Execucao:  mongosh "mongodb://localhost:27017" mongo/setup.js
// ============================================================

const database = db.getSiblingDB("bd2_loja");

database.avaliacoes.drop();

database.createCollection("avaliacoes", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      title: "Documento de avaliacao de produto",
      required: ["produto_id", "cliente_id", "nota", "titulo", "comentario", "canal", "criado_em"],
      additionalProperties: false,
      properties: {
        _id: { description: "ObjectId gerado pelo MongoDB" },

        produto_id: {
          bsonType: ["int", "long"],
          minimum: 1,
          description: "ID do produto no PostgreSQL (obrigatorio, inteiro positivo)"
        },

        cliente_id: {
          bsonType: ["int", "long"],
          minimum: 1,
          description: "ID do cliente no PostgreSQL (obrigatorio, inteiro positivo)"
        },

        nota: {
          bsonType: ["int", "long"],
          minimum: 1,
          maximum: 5,
          description: "Nota de 1 a 5 estrelas"
        },

        titulo: {
          bsonType: "string",
          minLength: 8,
          maxLength: 80,
          description: "Titulo curto da avaliacao (8 a 80 caracteres)"
        },

        comentario: {
          bsonType: "string",
          minLength: 20,
          maxLength: 1000,
          description: "Texto da avaliacao (20 a 1000 caracteres)"
        },

        canal: {
          bsonType: "string",
          enum: ["site", "app", "loja-fisica"],
          description: "Canal onde a avaliacao foi registrada"
        },

        tags: {
          bsonType: "array",
          maxItems: 5,
          description: "Etiquetas em formato slug: minusculas, numeros e hifen",
          items: {
            bsonType: "string",
            pattern: "^[a-z0-9-]{3,24}$"
          }
        },

        verificado: {
          bsonType: "bool",
          description: "Avaliacao vinculada a uma compra confirmada"
        },

        criado_em: {
          bsonType: "date",
          description: "Data de criacao do documento"
        }
      }
    }
  },
  validationLevel: "strict",
  validationAction: "error"
});

// Indice composto: as consultas da aplicacao sempre filtram por produto_id
// e ordenam por criado_em decrescente (avaliacoes mais recentes primeiro).
// Sem ele o MongoDB faz COLLSCAN + SORT em memoria (limite de 32 MB).
database.avaliacoes.createIndex(
  { produto_id: 1, criado_em: -1 },
  { name: "idx_produto_data" }
);

// Indice para a busca textual por titulo usada na demonstracao de regex
database.avaliacoes.createIndex(
  { titulo: 1 },
  { name: "idx_titulo" }
);

const agora = new Date();

database.avaliacoes.insertMany([
  {
    produto_id: 1,
    cliente_id: 1,
    nota: 5,
    titulo: "Notebook excelente para trabalho",
    comentario: "Roda tudo sem travar, ventila bem e a bateria dura o dia inteiro.",
    canal: "site",
    tags: ["custo-beneficio", "trabalho"],
    verificado: true,
    criado_em: new Date(agora.getTime() - 12 * 24 * 3600 * 1000)
  },
  {
    produto_id: 1,
    cliente_id: 4,
    nota: 4,
    titulo: "Bom, mas esquenta em jogos",
    comentario: "Para estudo e perfeito. Em jogos pesados o teclado esquenta um pouco.",
    canal: "app",
    tags: ["games", "aquecimento"],
    verificado: true,
    criado_em: new Date(agora.getTime() - 8 * 24 * 3600 * 1000)
  },
  {
    produto_id: 2,
    cliente_id: 1,
    nota: 5,
    titulo: "Maquina de trabalho pesado",
    comentario: "Compilei projetos grandes sem nenhum engasgo, tela muito boa.",
    canal: "site",
    tags: ["desempenho"],
    verificado: true,
    criado_em: new Date(agora.getTime() - 5 * 24 * 3600 * 1000)
  },
  {
    produto_id: 3,
    cliente_id: 2,
    nota: 4,
    titulo: "Camera muito boa",
    comentario: "Fotos noturnas surpreendentes. O software podia ser mais leve.",
    canal: "site",
    tags: ["camera"],
    verificado: true,
    criado_em: new Date(agora.getTime() - 3 * 24 * 3600 * 1000)
  },
  {
    produto_id: 5,
    cliente_id: 3,
    nota: 5,
    titulo: "Teclado silencioso e firme",
    comentario: "Switch marrom na medida certa, digitar o dia todo nao cansa.",
    canal: "loja-fisica",
    tags: ["teclado", "conforto"],
    verificado: false,
    criado_em: new Date(agora.getTime() - 2 * 24 * 3600 * 1000)
  },
  {
    produto_id: 7,
    cliente_id: 5,
    nota: 3,
    titulo: "Cancelamento mediano",
    comentario: "O som e bom, mas o cancelamento de ruido deixa a desejar no onibus.",
    canal: "app",
    tags: ["audio"],
    verificado: true,
    criado_em: new Date(agora.getTime() - 24 * 3600 * 1000)
  }
]);

print("Colecao avaliacoes criada com validator, indices e " +
      database.avaliacoes.countDocuments() + " documentos.");
printjson(database.avaliacoes.getIndexes());
