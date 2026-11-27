"""Operacoes no MongoDB - colecao `avaliacoes`.

Os documentos guardam avaliacoes de produtos. A validacao fica no proprio
banco ($jsonSchema, criado em mongo/setup.js); a aplicacao apenas envia
documentos e trata WriteError quando o validator rejeita.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import DESCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.errors import PyMongoError, WriteError

from . import config

_cliente: MongoClient | None = None


def _conexao() -> MongoClient:
    global _cliente
    if _cliente is None:
        _cliente = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
    return _cliente


def colecao() -> Collection:
    return _conexao()[config.MONGO_DB][config.MONGO_COLLECTION]


def ping() -> None:
    _conexao().admin.command("ping")


def garantir_indices() -> None:
    """Idempotente: garante os indices mesmo se o setup.js nao foi rodado."""
    colecao().create_index(
        [("produto_id", 1), ("criado_em", DESCENDING)], name="idx_produto_data"
    )
    colecao().create_index([("titulo", 1)], name="idx_titulo")


def _oid(texto: str) -> ObjectId:
    try:
        return ObjectId(texto)
    except (InvalidId, TypeError) as erro:
        raise ValueError("Identificador de avaliacao invalido.") from erro


def _doc_para_dict(doc: dict) -> dict:
    saida = dict(doc)
    saida["id"] = str(saida.pop("_id"))
    return saida


def _linha_violacao(linhas: list[str], caminho: str, detalhe: dict) -> None:
    operador = detalhe.get("operatorName", "?")
    indice = detalhe.get("itemIndex")
    campo = f"{caminho}[{indice}]" if indice is not None else caminho

    if "details" in detalhe and isinstance(detalhe["details"], list):
        for sub in detalhe["details"]:
            _linha_violacao(linhas, campo, sub)
        return

    especificado = detalhe.get("specifiedAs", {})
    if operador == "maximum":
        motivo = f"deve ser <= {especificado.get('maximum')}"
    elif operador == "minimum":
        motivo = f"deve ser >= {especificado.get('minimum')}"
    elif operador == "minLength":
        motivo = f"minimo de {especificado.get('minLength')} caracteres"
    elif operador == "maxLength":
        motivo = f"maximo de {especificado.get('maxLength')} caracteres"
    elif operador == "enum":
        motivo = "valores permitidos: " + ", ".join(map(str, especificado.get("enum", [])))
    elif operador == "pattern":
        motivo = f"deve casar com o pattern {especificado.get('pattern')}"
    elif operador == "bsonType":
        tipos = especificado.get("bsonType")
        motivo = f"tipo esperado: {tipos}"
    else:
        motivo = detalhe.get("reason", operador)

    valor = detalhe.get("consideredValue")
    sufijo = f" (recebido: {valor!r})" if valor is not None else ""
    linhas.append(f"  {campo}: {motivo}{sufijo}")


def _formatar_validacao(detalhe: dict) -> str:
    linhas: list[str] = []
    for regra in detalhe.get("schemaRulesNotSatisfied", []):
        for propriedade in regra.get("propertiesNotSatisfied", []):
            nome = propriedade.get("propertyName", "?")
            for sub in propriedade.get("details", []):
                _linha_violacao(linhas, nome, sub)
    if not linhas:
        return f"  {detalhe}"
    return "\n".join(linhas)


# ------------------------------------------------------------------- CRUD
def inserir(
    produto_id: int,
    cliente_id: int,
    nota: int,
    titulo: str,
    comentario: str,
    canal: str = "site",
    tags: list[str] | None = None,
    verificado: bool = False,
) -> str:
    documento: dict[str, Any] = {
        "produto_id": int(produto_id),
        "cliente_id": int(cliente_id),
        "nota": int(nota),
        "titulo": titulo.strip(),
        "comentario": comentario.strip(),
        "canal": canal,
        "verificado": bool(verificado),
        "criado_em": datetime.now(timezone.utc),
    }
    if tags:
        documento["tags"] = [t.strip().lower() for t in tags if t.strip()]

    try:
        resultado = colecao().insert_one(documento)
    except WriteError as erro:
        detalhe = erro.details.get("errInfo", {}).get("details", {})
        raise ValueError(
            "Documento rejeitado pelo $jsonSchema:\n" + _formatar_validacao(detalhe)
        ) from erro
    except PyMongoError as erro:
        raise ValueError(f"Falha ao inserir no MongoDB: {erro}") from erro
    return str(resultado.inserted_id)


def listar(produto_id: int | None = None, limite: int = 50) -> list[dict]:
    filtro = {"produto_id": int(produto_id)} if produto_id is not None else {}
    cursor = (
        colecao()
        .find(filtro)
        .sort("criado_em", DESCENDING)
        .limit(limite)
    )
    return [_doc_para_dict(d) for d in cursor]


def buscar_por_titulo(termo: str) -> list[dict]:
    """Consulta com expressao regular, case-insensitive."""
    cursor = (
        colecao()
        .find({"titulo": {"$regex": termo, "$options": "i"}})
        .sort("criado_em", DESCENDING)
    )
    return [_doc_para_dict(d) for d in cursor]


def atualizar(
    avaliacao_id: str,
    nota: int | None = None,
    comentario: str | None = None,
    verificado: bool | None = None,
) -> bool:
    campos: dict[str, Any] = {}
    if nota is not None:
        campos["nota"] = int(nota)
    if comentario is not None:
        campos["comentario"] = comentario.strip()
    if verificado is not None:
        campos["verificado"] = bool(verificado)
    if not campos:
        raise ValueError("Nada para atualizar.")

    try:
        resultado = colecao().update_one({"_id": _oid(avaliacao_id)}, {"$set": campos})
    except WriteError as erro:
        detalhe = erro.details.get("errInfo", {}).get("details", {})
        raise ValueError(
            "Atualizacao rejeitada pelo $jsonSchema:\n" + _formatar_validacao(detalhe)
        ) from erro
    if resultado.matched_count == 0:
        raise ValueError("Avaliacao nao encontrada.")
    return True


def excluir(avaliacao_id: str) -> bool:
    resultado = colecao().delete_one({"_id": _oid(avaliacao_id)})
    if resultado.deleted_count == 0:
        raise ValueError("Avaliacao nao encontrada.")
    return True


# ------------------------------------------------------------- agregacoes
def media_por_produto() -> dict[int, dict]:
    """Nota media e quantidade de avaliacoes agrupadas por produto."""
    pipeline = [
        {
            "$group": {
                "_id": "$produto_id",
                "media": {"$avg": "$nota"},
                "quantidade": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
    ]
    return {
        int(item["_id"]): {
            "media": round(float(item["media"]), 2),
            "quantidade": int(item["quantidade"]),
        }
        for item in colecao().aggregate(pipeline)
    }


def media_produto(produto_id: int) -> dict:
    pipeline = [
        {"$match": {"produto_id": int(produto_id)}},
        {
            "$group": {
                "_id": None,
                "media": {"$avg": "$nota"},
                "quantidade": {"$sum": 1},
                "ultima": {"$max": "$criado_em"},
            }
        },
    ]
    resultado = list(colecao().aggregate(pipeline))
    if not resultado:
        return {"media": None, "quantidade": 0, "ultima": None}
    r = resultado[0]
    return {
        "media": round(float(r["media"]), 2),
        "quantidade": int(r["quantidade"]),
        "ultima": r.get("ultima"),
    }


def distribuicao_notas(produto_id: int) -> dict[int, int]:
    pipeline = [
        {"$match": {"produto_id": int(produto_id)}},
        {"$group": {"_id": "$nota", "total": {"$sum": 1}}},
        {"$sort": {"_id": -1}},
    ]
    return {int(item["_id"]): int(item["total"]) for item in colecao().aggregate(pipeline)}


# ------------------------------------------------------------- diagnostico
def documento_invalido() -> str:
    """Tenta inserir um documento que viola o validator e devolve o erro."""
    invalido = {
        "produto_id": 1,
        "cliente_id": 1,
        "nota": 9,  # viola maximum: 5
        "titulo": "Ruim",  # viola minLength: 8
        "comentario": "curto",  # viola minLength: 20
        "canal": "telefone",  # viola enum
        "tags": ["TAG INVALIDA"],  # viola pattern
        "criado_em": datetime.now(timezone.utc),
    }
    try:
        colecao().insert_one(invalido)
    except WriteError as erro:
        detalhe = erro.details.get("errInfo", {}).get("details", {})
        return _formatar_validacao(detalhe)
    return "ATENCAO: o documento invalido foi aceito (o validator nao esta ativo)."


def plano_de_execucao(produto_id: int) -> dict:
    plano = colecao().find({"produto_id": int(produto_id)}).sort("criado_em", DESCENDING).explain()
    vencedor = plano.get("queryPlanner", {}).get("winningPlan", {})
    etapas = []

    def coletar(no: dict) -> None:
        if not no:
            return
        if "stage" in no:
            etapas.append(no["stage"])
        for chave in ("inputStage", "queryPlan"):
            if isinstance(no.get(chave), dict):
                coletar(no[chave])
        if isinstance(no.get("inputStages"), list):
            for filho in no["inputStages"]:
                coletar(filho)
        if isinstance(no.get("executionStages"), dict):
            coletar(no["executionStages"])

    coletar(vencedor)
    return {"etapas": etapas, "indice": vencedor.get("inputStage", {}).get("indexName")}


def fechar() -> None:
    global _cliente
    if _cliente is not None:
        _cliente.close()
        _cliente = None
