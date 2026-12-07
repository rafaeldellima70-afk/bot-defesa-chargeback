# Bot de Defesa de Chargeback

Motor de decisão + API (FastAPI) que avalia cada disputa de chargeback, decide entre **defender**, **aceitar** ou **mandar para revisão manual**, e gera o **dossiê de defesa em PDF**.

> **Dados 100% fictícios.** Versão de portfólio inspirada na rotina de prevenção à fraude em e-commerce. Nenhuma regra proprietária, sistema ou dado de empresa real foi utilizado.

## O problema

Quando um cliente contesta uma compra no cartão (chargeback), a loja tem um prazo para se defender com evidências. Defender tudo custa caro. Aceitar tudo significa perder dinheiro com contestações indevidas. A decisão depende de vários fatores: o pedido foi entregue? Tem nota fiscal? O cliente já foi reembolsado? O histórico dele é confiável?

## Arquitetura

```
data/ (JSON fictício)
   │
   ▼
repositorio.py ──► monta o Chargeback (dados + Financeiro com Decimal)
   │
   ▼
regras.py ───────► motor de decisão PURO (sem I/O), regras em lista ordenada
   │
   ├──► processar_lote.py  (CLI: processa todas as disputas)
   └──► api.py             (FastAPI: decisão e dossiê sob demanda)
              │
              ▼
          dossie.py ─► PDF (ReportLab), conteúdo conforme o tipo de defesa
```

## Regras de decisão (avaliadas em ordem; a primeira que decide encerra)

| Regra | Condição | Resultado |
|---|---|---|
| R01 | Sem dados financeiros do pedido | Revisão manual |
| R02 | Histórico do cliente ruim (taxa de entrega < 60%, mínimo de 5 pedidos) | Aceitar |
| R03 | Score de risco > 85 **e** chargebacks anteriores | Aceitar |
| R05 | Pedido já reembolsado integralmente | **Defender** com comprovante de reembolso (aceitar seria pagar duas vezes) |
| R04 | Valor contestável < R$ 30 | Aceitar (defender custa mais) |
| R06 | Sem nota fiscal | Aceitar |
| R07 | Não entregue | Aceitar |
| — | Passou por todas | **Defender** com comprovante de entrega |

Alertas que não mudam a decisão, mas aparecem no resultado: score antifraude indisponível e e-mail com padrão suspeito.

> **Um bug que os testes pegaram:** na primeira versão, a regra de valor baixo (R04) vinha antes da regra de reembolso (R05). Um pedido 100% reembolsado tem valor contestável zero, e era aceito por "valor baixo" em vez de defendido. O teste `test_ja_reembolsado_defende_com_comprovante_de_reembolso` falhou e a ordem foi corrigida. É para isso que servem testes.

## Como rodar

```bash
pip install -r requirements.txt
python src/gerar_dados.py

# Em lote
cd src && python processar_lote.py && cd ..

# Testes
pytest

# API
set API_KEY=uma-chave-local-de-teste          # Linux/Mac: export API_KEY=...
uvicorn chargeback.api:app --app-dir src --reload
# Documentação interativa: http://127.0.0.1:8000/docs
```

## Decisões técnicas

- **Motor de decisão puro:** fácil de testar e auditar; CLI e API usam exatamente as mesmas regras.
- **`Decimal` para dinheiro**, nunca `float`.
- **Autenticação por API key** com `hmac.compare_digest` (comparação em tempo constante) e chave lida de variável de ambiente.
- **Camada de repositório separada:** trocar o JSON fictício por banco ou API real não afeta o motor.
- **18 testes automatizados** cobrindo cada regra, os limites e a API.

## Tecnologias

Python · FastAPI · ReportLab · pytest
