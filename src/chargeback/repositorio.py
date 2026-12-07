"""
Camada de acesso a dados.

Aqui os dados vêm de arquivos JSON fictícios. Num ambiente real, este é o único
módulo que mudaria (para consultar banco, API do gateway, back-office etc.).
O motor de decisão não precisa saber de onde os dados vieram.
"""
import json
from decimal import Decimal
from pathlib import Path

from .modelos import Chargeback, Financeiro

PASTA_DADOS = Path(__file__).resolve().parents[2] / "data"


class Repositorio:
    def __init__(self, pasta: Path = PASTA_DADOS):
        self.pedidos = json.loads((pasta / "pedidos.json").read_text(encoding="utf-8"))
        self.disputas = json.loads((pasta / "disputas.json").read_text(encoding="utf-8"))

    def listar_disputas(self) -> list[str]:
        return [d["disputa_id"] for d in self.disputas]

    def montar_chargeback(self, disputa_id: str) -> Chargeback:
        disputa = next((d for d in self.disputas if d["disputa_id"] == disputa_id), None)
        if disputa is None:
            raise KeyError(f"Disputa {disputa_id} não encontrada")
        pedido = self.pedidos.get(disputa["pedido_id"])

        financeiro = None
        if pedido and pedido.get("total") is not None:
            # Decimal(str(...)) evita herdar a imprecisão do float lido do JSON
            financeiro = Financeiro(
                total_pedido=Decimal(str(pedido["total"])),
                valor_disputado=Decimal(str(disputa["valor"])),
                reembolsado=Decimal(str(pedido.get("reembolsado", 0))),
            )

        pedido = pedido or {}
        return Chargeback(
            disputa_id=disputa_id,
            pedido_id=disputa["pedido_id"],
            adquirente=disputa["adquirente"],
            motivo=disputa["motivo"],
            financeiro=financeiro,
            faturado=pedido.get("nota_fiscal") is not None,
            entregue=pedido.get("entregue", False),
            score_risco=pedido.get("score_risco"),
            chargebacks_anteriores=pedido.get("chargebacks_anteriores", 0),
            email_cliente=pedido.get("email", ""),
            pedidos_cliente=pedido.get("historico_status", []),
        )

    def dados_pedido(self, pedido_id: str) -> dict:
        return self.pedidos.get(pedido_id, {})
