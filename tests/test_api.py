"""Testes da API: autenticação e fluxo decisão -> dossiê."""
import pytest
from fastapi.testclient import TestClient

from chargeback.api import app

CHAVE = "chave-de-teste"


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setenv("API_KEY", CHAVE)
    return TestClient(app)


def test_health_nao_exige_chave(cliente):
    assert cliente.get("/health").json() == {"status": "ok"}


def test_sem_chave_retorna_401(cliente):
    assert cliente.get("/chargebacks").status_code == 401


def test_disputa_inexistente_retorna_404(cliente):
    r = cliente.post("/chargebacks/NAO_EXISTE/decisao", headers={"X-API-Key": CHAVE})
    assert r.status_code == 404


def test_fluxo_completo(cliente):
    cabecalho = {"X-API-Key": CHAVE}
    for disputa in cliente.get("/chargebacks", headers=cabecalho).json():
        decisao = cliente.post(f"/chargebacks/{disputa}/decisao", headers=cabecalho).json()
        r = cliente.post(f"/chargebacks/{disputa}/dossie", headers=cabecalho)
        # Só gera dossiê quando a decisão é defender; nos outros casos responde 409
        assert r.status_code == (200 if decisao["resultado"] == "defender" else 409)
