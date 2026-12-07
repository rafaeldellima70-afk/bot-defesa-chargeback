"""
Classificação do histórico de compras do cliente.

Ideia: um cliente com muitos pedidos entregues e poucos problemas tem baixa
probabilidade de estar cometendo fraude, e a contestação provavelmente é
indevida. O contrário também vale.
"""
import re

from .modelos import Historico

# Códigos de status FICTÍCIOS, em grupos
STATUS_ENTREGUE = {90, 91}
STATUS_PROBLEMA = {41, 42, 70, 75, 80, 95, 96, 98}

MINIMO_PEDIDOS = 5          # abaixo disso, a amostra é pequena demais para concluir algo
TAXA_ENTREGA_MINIMA = 0.60  # constante e comentário dizem a mesma coisa (e o teste garante isso)


def email_suspeito(email: str) -> bool:
    """Heurística simples: parte antes do @ sem nenhuma sequência de 4+ letras (ex.: 'x8k2j91@...')."""
    usuario = email.split("@")[0]
    return re.search(r"[a-zA-Z]{4,}", usuario) is None


def classificar(pedidos_status: list[int]) -> Historico:
    concluidos = [s for s in pedidos_status if s in STATUS_ENTREGUE | STATUS_PROBLEMA]
    if len(concluidos) < MINIMO_PEDIDOS:
        return Historico.INSUFICIENTE
    taxa_entrega = sum(s in STATUS_ENTREGUE for s in concluidos) / len(concluidos)
    return Historico.BOM if taxa_entrega >= TAXA_ENTREGA_MINIMA else Historico.RUIM
