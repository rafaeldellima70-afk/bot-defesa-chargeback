"""
Motor de decisão: defender ou aceitar um chargeback?

Princípios de projeto:
  - FUNÇÃO PURA: recebe dados, devolve uma decisão. Não acessa banco, API nem
    navegador. Isso torna o motor fácil de testar e de auditar.
  - REGRAS EM LISTA ORDENADA: cada regra é uma função pequena. A primeira que
    "decidir" encerra a avaliação. Para mudar a política, basta mexer na lista.
  - UMA ÚNICA FONTE DA VERDADE: CLI e API usam este mesmo motor, então não há
    risco de dois fluxos aplicarem regras diferentes.
"""
from collections.abc import Callable
from decimal import Decimal

from . import historico
from .modelos import Chargeback, Decisao, Historico, Resultado, TipoDossie

VALOR_MINIMO_DEFESA = Decimal("30.00")   # abaixo disso, o custo de defender supera o ganho
SCORE_ALTO_RISCO = 85

Regra = Callable[[Chargeback], Decisao | None]


def r01_dados_financeiros(cb: Chargeback) -> Decisao | None:
    if cb.financeiro is None:
        return Decisao(Resultado.REVISAO_MANUAL, "R01", "Dados financeiros do pedido não encontrados")
    return None


def r02_historico_ruim(cb: Chargeback) -> Decisao | None:
    if historico.classificar(cb.pedidos_cliente) is Historico.RUIM:
        return Decisao(Resultado.ACEITAR, "R02", "Histórico do cliente com alta taxa de problemas")
    return None


def r03_risco_alto_com_reincidencia(cb: Chargeback) -> Decisao | None:
    # Score alto SOZINHO não basta para aceitar: precisa vir junto de chargebacks anteriores.
    if cb.score_risco is not None and cb.score_risco > SCORE_ALTO_RISCO and cb.chargebacks_anteriores > 0:
        return Decisao(Resultado.ACEITAR, "R03", f"Score de risco {cb.score_risco} e {cb.chargebacks_anteriores} chargeback(s) anterior(es)")
    return None


def r04_valor_baixo(cb: Chargeback) -> Decisao | None:
    if cb.financeiro.valor_contestavel < VALOR_MINIMO_DEFESA:
        return Decisao(Resultado.ACEITAR, "R04", f"Valor contestável R$ {cb.financeiro.valor_contestavel} abaixo do mínimo")
    return None


def r05_ja_reembolsado(cb: Chargeback) -> Decisao | None:
    # Se o cliente já recebeu o dinheiro de volta, aceitar o chargeback seria pagar duas vezes.
    if cb.financeiro.reembolso_total:
        return Decisao(Resultado.DEFENDER, "R05", "Pedido já reembolsado integralmente", TipoDossie.REEMBOLSO)
    return None


def r06_nao_faturado(cb: Chargeback) -> Decisao | None:
    if not cb.faturado:
        return Decisao(Resultado.ACEITAR, "R06", "Pedido sem nota fiscal: não há prova de venda")
    return None


def r07_nao_entregue(cb: Chargeback) -> Decisao | None:
    if not cb.entregue:
        return Decisao(Resultado.ACEITAR, "R07", "Pedido não entregue: sem prova de entrega")
    return None


REGRAS: list[Regra] = [
    r01_dados_financeiros,
    r02_historico_ruim,
    r03_risco_alto_com_reincidencia,
    r05_ja_reembolsado,   # ANTES do valor baixo: reembolso total zera o valor contestável
    r04_valor_baixo,
    r06_nao_faturado,
    r07_nao_entregue,
]


def decidir(cb: Chargeback) -> Decisao:
    alertas = []
    if cb.score_risco is None:
        alertas.append("Score antifraude indisponível: regra R03 não avaliada")
    if historico.email_suspeito(cb.email_cliente):
        alertas.append("E-mail do cliente com padrão suspeito")

    for regra in REGRAS:
        decisao = regra(cb)
        if decisao is not None:
            return Decisao(decisao.resultado, decisao.regra, decisao.motivo, decisao.tipo_dossie, tuple(alertas))

    return Decisao(Resultado.DEFENDER, "PADRAO", "Pedido faturado e entregue", TipoDossie.ENTREGA, tuple(alertas))
