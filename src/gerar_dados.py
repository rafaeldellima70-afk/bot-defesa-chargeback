"""
Gera pedidos e disputas FICTÍCIOS cobrindo todos os caminhos do motor de decisão.
"""
import json
import random
from pathlib import Path

SEMENTE = 99
PASTA = Path(__file__).resolve().parent.parent / "data"
ADQUIRENTES = ["Adquirente A", "Adquirente B", "Adquirente C"]
MOTIVOS = ["Fraude - transação não reconhecida", "Mercadoria não recebida", "Produto diferente do anunciado"]
TRANSPORTADORAS = ["Transportadora Alfa", "Transportadora Beta"]


def main() -> None:
    rng = random.Random(SEMENTE)
    pedidos, disputas = {}, []
    for i in range(1, 41):
        pid = f"PED{i:05d}"
        total = round(rng.uniform(20, 900), 2)
        faturado = rng.random() > 0.1
        entregue = faturado and rng.random() > 0.15
        reembolsado = total if rng.random() < 0.1 else (round(total * 0.3, 2) if rng.random() < 0.1 else 0)
        bom_cliente = rng.random() > 0.15
        historico = [rng.choice([90, 91]) if (bom_cliente or rng.random() < 0.3) else rng.choice([70, 95, 98])
                     for _ in range(rng.randint(0, 12))]
        pedidos[pid] = {
            "total": None if i == 7 else total,          # um pedido sem dados financeiros
            "reembolsado": reembolsado,
            "data_reembolso": "2026-05-10" if reembolsado else None,
            "nota_fiscal": f"NF-{rng.randint(100000, 999999)}" if faturado else None,
            "entregue": entregue,
            "endereco": "Rua Exemplo, 123 - São Paulo/SP",
            "transportadora": rng.choice(TRANSPORTADORAS),
            "eventos_entrega": ["Pedido postado", "Em trânsito", "Entregue ao destinatário"] if entregue else ["Pedido postado"],
            "score_risco": None if rng.random() < 0.1 else rng.randint(1, 100),
            "chargebacks_anteriores": rng.choices([0, 1, 2], weights=[80, 15, 5])[0],
            "email": rng.choice(["cliente.silva@exemplo.com", "maria.souza@exemplo.com", "x8k2j91@exemplo.com"]),
            "historico_status": historico,
        }
        disputas.append({"disputa_id": f"DSP{i:04d}", "pedido_id": pid, "adquirente": rng.choice(ADQUIRENTES),
                         "motivo": rng.choice(MOTIVOS), "valor": total})

    PASTA.mkdir(exist_ok=True)
    (PASTA / "pedidos.json").write_text(json.dumps(pedidos, indent=2, ensure_ascii=False), encoding="utf-8")
    (PASTA / "disputas.json").write_text(json.dumps(disputas, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(pedidos)} pedidos e {len(disputas)} disputas fictícias em {PASTA}")


if __name__ == "__main__":
    main()
