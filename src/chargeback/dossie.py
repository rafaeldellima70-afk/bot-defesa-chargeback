"""
Geração do dossiê de defesa em PDF (ReportLab).

O conteúdo muda conforme o tipo de dossiê:
  - comprovante_entrega: dados do pedido, nota fiscal e eventos de entrega
  - comprovante_reembolso: dados do pedido e do estorno já realizado
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .modelos import Chargeback, Decisao, TipoDossie

EMPRESA = "Loja Exemplo Ltda. (empresa fictícia)"


def _tabela(linhas: list[list[str]]) -> Table:
    t = Table(linhas, colWidths=[5 * cm, 11 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF1F5")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B8C0CC")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def gerar(cb: Chargeback, decisao: Decisao, pedido: dict, pasta_saida: Path) -> Path:
    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminho = pasta_saida / f"dossie_{cb.disputa_id}.pdf"
    estilos = getSampleStyleSheet()
    fin = cb.financeiro

    conteudo = [
        Paragraph(f"Dossiê de Defesa de Chargeback: {cb.disputa_id}", estilos["Title"]),
        Paragraph(f"Estabelecimento: {EMPRESA}", estilos["Normal"]),
        Spacer(1, 0.4 * cm),
        Paragraph("1. Dados da disputa", estilos["Heading2"]),
        _tabela([
            ["Adquirente", cb.adquirente],
            ["Motivo alegado", cb.motivo],
            ["Pedido", cb.pedido_id],
            ["Valor do pedido", f"R$ {fin.total_pedido}"],
            ["Valor disputado", f"R$ {fin.valor_disputado}"],
        ]),
        Spacer(1, 0.4 * cm),
    ]

    if decisao.tipo_dossie is TipoDossie.REEMBOLSO:
        conteudo += [
            Paragraph("2. Comprovação de reembolso", estilos["Heading2"]),
            Paragraph("O valor do pedido já foi integralmente devolvido ao portador do cartão. "
                      "A aceitação desta contestação geraria um duplo reembolso.", estilos["Normal"]),
            _tabela([["Valor reembolsado", f"R$ {fin.reembolsado}"],
                     ["Data do estorno", pedido.get("data_reembolso", "-")]]),
        ]
    else:
        eventos = "<br/>".join(pedido.get("eventos_entrega", [])) or "-"
        conteudo += [
            Paragraph("2. Comprovação de venda e entrega", estilos["Heading2"]),
            _tabela([
                ["Nota fiscal", pedido.get("nota_fiscal", "-")],
                ["Endereço de entrega", pedido.get("endereco", "-")],
                ["Transportadora", pedido.get("transportadora", "-")],
                ["Rastreamento", Paragraph(eventos, estilos["Normal"])],
            ]),
        ]

    conteudo += [
        Spacer(1, 0.4 * cm),
        Paragraph("3. Conclusão", estilos["Heading2"]),
        Paragraph(f"Com base nas evidências acima, solicitamos a reversão da contestação. "
                  f"Regra de decisão aplicada: {decisao.regra} ({decisao.motivo}).", estilos["Normal"]),
    ]
    SimpleDocTemplate(str(caminho), pagesize=A4, title=f"Dossiê {cb.disputa_id}").build(conteudo)
    return caminho
