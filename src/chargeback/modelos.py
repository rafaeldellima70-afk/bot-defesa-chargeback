"""
Modelos de dados do bot de defesa de chargeback.

Dinheiro é sempre Decimal: float acumula erros de arredondamento
(0.1 + 0.2 = 0.30000000000000004), o que é inaceitável em valores financeiros.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class Resultado(str, Enum):
    DEFENDER = "defender"
    ACEITAR = "aceitar"
    REVISAO_MANUAL = "revisao_manual"


class TipoDossie(str, Enum):
    ENTREGA = "comprovante_entrega"            # pedido entregue: prova de entrega + nota fiscal
    REEMBOLSO = "comprovante_reembolso"        # cliente já foi reembolsado: prova do estorno


class Historico(str, Enum):
    BOM = "bom"
    RUIM = "ruim"
    INSUFICIENTE = "insuficiente"


@dataclass(frozen=True)
class Financeiro:
    total_pedido: Decimal
    valor_disputado: Decimal
    reembolsado: Decimal = Decimal("0")

    @property
    def reembolso_total(self) -> bool:
        # tolerância de 1 centavo para diferenças de arredondamento entre sistemas
        return self.reembolsado >= self.total_pedido - Decimal("0.01")

    @property
    def valor_contestavel(self) -> Decimal:
        """Quanto ainda está em jogo: o disputado, limitado ao que não foi devolvido."""
        return max(Decimal("0"), min(self.valor_disputado, self.total_pedido - self.reembolsado))


@dataclass
class Chargeback:
    disputa_id: str
    pedido_id: str
    adquirente: str
    motivo: str
    financeiro: Financeiro | None
    faturado: bool
    entregue: bool
    score_risco: int | None          # 0 = baixo risco, 100 = alto risco; None = indisponível
    chargebacks_anteriores: int
    email_cliente: str
    pedidos_cliente: list[int] = field(default_factory=list)   # códigos de status dos pedidos anteriores


@dataclass(frozen=True)
class Decisao:
    resultado: Resultado
    regra: str
    motivo: str
    tipo_dossie: TipoDossie | None = None
    alertas: tuple[str, ...] = ()
