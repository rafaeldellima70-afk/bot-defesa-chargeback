"""
API REST (FastAPI) do bot de defesa de chargeback.

Pensada para ser chamada por um orquestrador (ex.: n8n), com aprovação humana
antes de qualquer envio às adquirentes.

Endpoints:
  GET  /health                         -> status do serviço (sem autenticação)
  GET  /chargebacks                    -> lista disputas disponíveis
  POST /chargebacks/{id}/decisao       -> roda o motor de decisão
  POST /chargebacks/{id}/dossie        -> gera o PDF (só se a decisão for defender)

Autenticação: cabeçalho X-API-Key, com valor definido na variável de ambiente API_KEY.

Uso:
    set API_KEY=uma-chave-local-de-teste
    uvicorn src.chargeback.api:app --reload
    # documentação interativa em http://127.0.0.1:8000/docs
"""
import hmac
import os
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException

from . import dossie, regras
from .modelos import Resultado
from .repositorio import Repositorio

app = FastAPI(title="Bot de Defesa de Chargeback", version="1.0")
repo = Repositorio()
PASTA_DOSSIES = Path(__file__).resolve().parents[2] / "output" / "dossies"


def exigir_api_key(x_api_key: str = Header(default="")) -> None:
    esperado = os.getenv("API_KEY")
    if not esperado:
        raise HTTPException(500, "API_KEY não configurada no servidor")
    # compare_digest leva o mesmo tempo para qualquer entrada: evita ataques de temporização
    if not hmac.compare_digest(x_api_key.encode(), esperado.encode()):
        raise HTTPException(401, "API key inválida")


def _carregar(disputa_id: str):
    try:
        return repo.montar_chargeback(disputa_id)
    except KeyError as erro:
        raise HTTPException(404, str(erro)) from erro


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/chargebacks", dependencies=[Depends(exigir_api_key)])
def listar() -> list[str]:
    return repo.listar_disputas()


@app.post("/chargebacks/{disputa_id}/decisao", dependencies=[Depends(exigir_api_key)])
def decidir(disputa_id: str) -> dict:
    cb = _carregar(disputa_id)
    d = regras.decidir(cb)
    return {"disputa_id": disputa_id, "resultado": d.resultado, "regra": d.regra, "motivo": d.motivo,
            "tipo_dossie": d.tipo_dossie, "alertas": list(d.alertas)}


@app.post("/chargebacks/{disputa_id}/dossie", dependencies=[Depends(exigir_api_key)])
def gerar_dossie(disputa_id: str) -> dict:
    cb = _carregar(disputa_id)
    d = regras.decidir(cb)
    if d.resultado is not Resultado.DEFENDER:
        raise HTTPException(409, f"Decisão é '{d.resultado.value}': não há dossiê a gerar")
    caminho = dossie.gerar(cb, d, repo.dados_pedido(cb.pedido_id), PASTA_DOSSIES)
    return {"disputa_id": disputa_id, "arquivo": caminho.name}
