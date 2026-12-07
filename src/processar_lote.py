"""
Processa todas as disputas em lote (sem API): decide e gera os dossiês.

Uso:
    python src/processar_lote.py
"""
import csv
from collections import Counter
from pathlib import Path

from chargeback import dossie, regras
from chargeback.modelos import Resultado
from chargeback.repositorio import Repositorio

RAIZ = Path(__file__).resolve().parent.parent


def main() -> None:
    repo = Repositorio()
    saida = RAIZ / "output"
    linhas, contagem = [], Counter()

    for disputa_id in repo.listar_disputas():
        cb = repo.montar_chargeback(disputa_id)
        d = regras.decidir(cb)
        arquivo = ""
        if d.resultado is Resultado.DEFENDER:
            arquivo = dossie.gerar(cb, d, repo.dados_pedido(cb.pedido_id), saida / "dossies").name
        contagem[d.resultado.value] += 1
        linhas.append({"disputa_id": disputa_id, "pedido_id": cb.pedido_id, "resultado": d.resultado.value,
                       "regra": d.regra, "motivo": d.motivo, "alertas": " | ".join(d.alertas), "dossie": arquivo})

    saida.mkdir(exist_ok=True)
    with (saida / "decisoes.csv").open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)

    print("Decisões:", dict(contagem))
    print("Por regra:", dict(Counter(l["regra"] for l in linhas)))
    print(f"Resultado em {saida / 'decisoes.csv'}")


if __name__ == "__main__":
    main()
