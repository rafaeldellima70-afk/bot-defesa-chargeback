"""
Testes do motor de decisão e do histórico do cliente.

Cada teste monta um chargeback "bom" e altera só o campo que interessa,
para provar que cada regra funciona isoladamente.

Rodar:  pytest
"""
from dataclasses import replace
from decimal import Decimal

from chargeback import historico, regras
from chargeback.modelos import Chargeback, Financeiro, Historico, Resultado, TipoDossie

BOM_HISTORICO = [90] * 8


def chargeback_base(**mudancas) -> Chargeback:
    cb = Chargeback(
        disputa_id="D1", pedido_id="P1", adquirente="A", motivo="Fraude",
        financeiro=Financeiro(Decimal("200.00"), Decimal("200.00")),
        faturado=True, entregue=True, score_risco=20, chargebacks_anteriores=0,
        email_cliente="cliente.teste@exemplo.com", pedidos_cliente=BOM_HISTORICO,
    )
    return replace(cb, **mudancas)


def test_caso_ideal_defende_com_comprovante_de_entrega():
    d = regras.decidir(chargeback_base())
    assert d.resultado is Resultado.DEFENDER
    assert d.tipo_dossie is TipoDossie.ENTREGA


def test_sem_dados_financeiros_vai_para_revisao():
    assert regras.decidir(chargeback_base(financeiro=None)).regra == "R01"


def test_historico_ruim_aceita():
    d = regras.decidir(chargeback_base(pedidos_cliente=[95, 95, 98, 70, 90]))
    assert (d.resultado, d.regra) == (Resultado.ACEITAR, "R02")


def test_score_alto_sozinho_nao_aceita():
    assert regras.decidir(chargeback_base(score_risco=95)).resultado is Resultado.DEFENDER


def test_score_alto_com_reincidencia_aceita():
    assert regras.decidir(chargeback_base(score_risco=95, chargebacks_anteriores=1)).regra == "R03"


def test_score_indisponivel_gera_alerta_e_segue():
    d = regras.decidir(chargeback_base(score_risco=None))
    assert d.resultado is Resultado.DEFENDER
    assert any("indisponível" in a for a in d.alertas)


def test_valor_abaixo_do_minimo_aceita():
    fin = Financeiro(Decimal("25.00"), Decimal("25.00"))
    assert regras.decidir(chargeback_base(financeiro=fin)).regra == "R04"


def test_ja_reembolsado_defende_com_comprovante_de_reembolso():
    fin = Financeiro(Decimal("200.00"), Decimal("200.00"), reembolsado=Decimal("200.00"))
    d = regras.decidir(chargeback_base(financeiro=fin, entregue=False))
    assert (d.resultado, d.tipo_dossie) == (Resultado.DEFENDER, TipoDossie.REEMBOLSO)


def test_reembolso_parcial_reduz_valor_contestavel():
    fin = Financeiro(Decimal("200.00"), Decimal("200.00"), reembolsado=Decimal("180.00"))
    assert fin.valor_contestavel == Decimal("20.00")
    assert regras.decidir(chargeback_base(financeiro=fin)).regra == "R04"


def test_nao_faturado_aceita():
    assert regras.decidir(chargeback_base(faturado=False)).regra == "R06"


def test_nao_entregue_aceita():
    assert regras.decidir(chargeback_base(entregue=False)).regra == "R07"


def test_historico_insuficiente_com_poucos_pedidos():
    assert historico.classificar([90, 90]) is Historico.INSUFICIENTE


def test_limite_da_taxa_de_entrega():
    # 3 de 5 entregues = 60%: exatamente no limite, conta como BOM
    assert historico.classificar([90, 90, 90, 95, 95]) is Historico.BOM
    assert historico.classificar([90, 90, 95, 95, 95]) is Historico.RUIM


def test_email_suspeito():
    assert historico.email_suspeito("x8k2j91@exemplo.com")
    assert not historico.email_suspeito("maria.souza@exemplo.com")
