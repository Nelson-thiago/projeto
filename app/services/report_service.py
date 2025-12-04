import io
import base64
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from datetime import datetime
from starlette.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.enums import TA_LEFT

from app.schemas.kpi import ReportRequest, KPIColumn, KpiDashboardResponse

def generate_backend_chart(columns: list[KPIColumn]) -> io.BytesIO:
    if not columns: return None

    labels = [c.label for c in columns]
    qty_local = [c.metrics.qty_local for c in columns]
    qty_cskd = [c.metrics.qty_cskd for c in columns]
    prr_values = [c.metrics.prr_total for c in columns]
    targets = [c.metrics.target for c in columns]

    fig, ax1 = plt.subplots(figsize=(12, 3.5)) 

    bar_width = 0.35
    x = np.arange(len(labels))

    p1 = ax1.bar(x - bar_width/2, qty_local, bar_width, label='Local Parts Defect Qty', color='#333333')
    p2 = ax1.bar(x + bar_width/2, qty_cskd, bar_width, label='CSKD Parts Defect Qty', color='#999999')

    ax1.set_ylabel('Defect Qty', fontsize=9)
    
    ax2 = ax1.twinx()
    line1 = ax2.plot(x, prr_values, color='black', marker='o', linewidth=1.5, label='Parts Line Return Rate (ppm)')
    
    for i, v in enumerate(prr_values):
        ax2.text(i, v + (max(prr_values)*0.05 if max(prr_values) > 0 else 5), f"{v:.0f}", ha='center', va='bottom', fontsize=8, color='black')

    last_target = targets[-1] if targets else 0
    line2 = ax2.plot(x, targets, color='gray', linestyle='--', linewidth=1, label=f'Target ({last_target} ppm)')
    
    ax2.set_ylabel('PPM', fontsize=9)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    
    ax1.legend(lines1 + lines2, labels1 + labels2, 
               loc='upper right', bbox_to_anchor=(-0.08, 1), 
               fontsize='8', frameon=False, title="Legenda", title_fontsize='9')

    plt.subplots_adjust(left=0.22, right=0.95, top=0.85, bottom=0.15)

    plt.title("PRR - Parts Return Rate 2025 - ES/HS RAC/SAC/MWO", loc='center', fontsize=10)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=0, fontsize=8)
    ax1.yaxis.grid(True, linestyle=':', alpha=0.3) 
    
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=120)
    buf.seek(0)
    plt.close()
    return buf

def generate_report_file(req_data: ReportRequest, kpi_data: KpiDashboardResponse) -> StreamingResponse:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), 
                            leftMargin=5*mm, rightMargin=5*mm, 
                            topMargin=5*mm, bottomMargin=5*mm)
    story = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle('Title', parent=styles['Title'], fontSize=12, alignment=TA_LEFT, spaceAfter=2)
    normal_style = styles['Normal']

    story.append(Paragraph(f"3.0 ILO Daily Report (SQA)", title_style))
    
    # --- 1. GRÁFICO ---
    chart_cols = []
    if kpi_data.annual: chart_cols.extend(kpi_data.annual)
    if kpi_data.monthly: chart_cols.extend(kpi_data.monthly)

    if chart_cols:
        chart_buf = generate_backend_chart(chart_cols)
        if chart_buf:
            img = Image(chart_buf, width=780, height=180)
            story.append(img)
    else:
        story.append(Paragraph("(Sem dados suficientes para gráfico)", normal_style))
    
    story.append(Spacer(1, 5))

    # --- 2. TABELA DE DADOS ---
    all_cols = []
    if kpi_data.annual: all_cols.extend(kpi_data.annual)
    if kpi_data.monthly: all_cols.extend(kpi_data.monthly)
    if kpi_data.weekly: all_cols.extend(kpi_data.weekly)
    if kpi_data.daily: all_cols.extend(kpi_data.daily)

    if all_cols:
        headers = ["Item"] + [c.label for c in all_cols]
        
        r_prr = ["PRR (ppm)"]
        r_local = ["PRR Local"]
        r_cskd = ["PRR CSKD"]
        r_prod = ["Production Qty"] 
        r_qty_tot = ["Parts Defect Qty"]
        r_qty_loc = ["Local Defect Qty"]
        r_qty_cskd = ["CSKD Defect Qty"]
        r_target = ["Target (ppm)"]

        for col in all_cols:
            m = col.metrics
            
            if m.production_qty == 0 and m.qty_total == 0:
                val_str = "-"
                r_prr.append(val_str)
                r_local.append(val_str)
                r_cskd.append(val_str)
                r_prod.append(val_str)
                r_qty_tot.append(val_str)
                r_qty_loc.append(val_str)
                r_qty_cskd.append(val_str)
                r_target.append(str(m.target))
            else:
                r_prr.append(f"{m.prr_total:.0f}")
                r_local.append(f"{m.prr_local:.0f}")
                r_cskd.append(f"{m.prr_cskd:.0f}")
                r_prod.append(f"{m.production_qty:,}".replace(",", "."))
                r_qty_tot.append(str(m.qty_total))
                r_qty_loc.append(str(m.qty_local))
                r_qty_cskd.append(str(m.qty_cskd))
                r_target.append(str(m.target))

        table_data = [headers, r_prr, r_local, r_cskd, r_prod, r_qty_tot, r_qty_loc, r_qty_cskd, r_target]
        
        n_cols = len(all_cols)
        col_w = max(25, min(700 / (n_cols if n_cols > 0 else 1), 50))
        
        t = Table(table_data, colWidths=[110] + [col_w] * n_cols)
        t.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('BACKGROUND', (0,0), (0,-1), colors.lightgrey),
            ('FONTSIZE', (0,0), (-1,-1), 6),
            ('ALIGN', (1,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('topPadding', (0,0), (-1,-1), 2),
            ('bottomPadding', (0,0), (-1,-1), 2),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("Sem dados de KPI para exibir.", normal_style))

    story.append(Spacer(1, 10))

    # --- 3. DETALHE DO DEFEITO ---
    detail = req_data.defect_detail
    if detail:
        data_top = [
            ["Date", detail.date, "Division", detail.division, "Part Name/Code", detail.part_name_code]
        ]
        t_top = Table(data_top, colWidths=[40, 80, 50, 80, 90, 450])
        t_top.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BACKGROUND', (0,0), (0,0), colors.lightgrey),
            ('BACKGROUND', (2,0), (2,0), colors.lightgrey),
            ('BACKGROUND', (4,0), (4,0), colors.lightgrey),
            ('FONTSIZE', (0,0), (-1,-1), 7),
            ('topPadding', (0,0), (-1,-1), 2),
            ('bottomPadding', (0,0), (-1,-1), 2),
        ]))
        story.append(t_top)
        
        data_mid = [
            ["Details", "Lot Qty", detail.lot_qty, "Qty Used", detail.qty_used, "Defect", detail.defect_qty, "ppm", f"{detail.ppm:.0f}"]
        ]
        t_mid = Table(data_mid, colWidths=[50, 60, 60, 60, 60, 60, 60, 40, 340])
        t_mid.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BACKGROUND', (0,0), (0,0), colors.lightgrey),
            ('BACKGROUND', (1,0), (1,0), colors.lightgrey),
            ('BACKGROUND', (3,0), (3,0), colors.lightgrey),
            ('BACKGROUND', (5,0), (5,0), colors.lightgrey),
            ('BACKGROUND', (7,0), (7,0), colors.lightgrey),
            ('FONTSIZE', (0,0), (-1,-1), 7),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('topPadding', (0,0), (-1,-1), 2),
            ('bottomPadding', (0,0), (-1,-1), 2),
        ]))
        story.append(t_mid)
        
        p_desc = Paragraph(detail.defect_description, normal_style)
        p_action = Paragraph(detail.action, normal_style)
        p_supp = Paragraph(detail.supplier, normal_style)
        
        data_bot = [
            ["Defect Description", p_desc, "Action", p_action, "Supplier", p_supp]
        ]
        t_bot = Table(data_bot, colWidths=[80, 260, 40, 260, 40, 110])
        t_bot.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BACKGROUND', (0,0), (0,-1), colors.lightgrey),
            ('BACKGROUND', (2,0), (2,-1), colors.lightgrey),
            ('BACKGROUND', (4,0), (4,-1), colors.lightgrey),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('FONTSIZE', (0,0), (-1,-1), 7),
            ('topPadding', (0,0), (-1,-1), 2),
            ('bottomPadding', (0,0), (-1,-1), 2),
        ]))
        story.append(t_bot)
        story.append(Spacer(1, 5))

        if detail.image_base64:
            try:
                img_str = detail.image_base64
                if "base64," in img_str: img_str = img_str.split("base64,")[1]
                pad = len(img_str) % 4
                if pad: img_str += "=" * (4 - pad)
                img_data = base64.b64decode(img_str)
                img = Image(io.BytesIO(img_data), width=180, height=120, kind='proportional')
                story.append(Paragraph("<b>Foto do Defeito:</b>", normal_style))
                story.append(img)
            except: pass
    else:
        story.append(Paragraph("Formulário de detalhes não preenchido.", normal_style))

    doc.build(story)
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=report_prr.pdf"})