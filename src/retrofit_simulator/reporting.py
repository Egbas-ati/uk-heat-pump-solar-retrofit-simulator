"""PDF and Excel engineering-report generation."""
from __future__ import annotations
from io import BytesIO
import math
from typing import Dict, List

from .model import OPTIONS, RetrofitInputs, assumptions_register, monthly_simulation, sensitivity_analysis


def _fmt(value, digits=0):
    if value is None: return "—"
    try:
        v=float(value)
    except Exception:
        return str(value)
    if math.isinf(v): return "> horizon"
    if math.isnan(v): return "n/a"
    return f"{v:,.{digits}f}"


def build_excel_report(inputs: RetrofitInputs, results: List[Dict]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb=Workbook(); ws=wb.active; ws.title="Summary"
    ws.append(["UK Heat Pump & Solar Retrofit Simulator — engineering screening report"])
    ws.append(["Author", "Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer"])
    ws.append(["Property", f"{inputs.property_type}, {inputs.location}, {inputs.floor_area_m2:g} m²"])
    ws.append(["Status", "Screening only: not RdSAP/SBEM, not MCS design, not a quotation"])
    ws.append([])
    headers=["Option","Gas kWh/yr","Grid import kWh/yr","Export kWh/yr","Solar kWh/yr","Bill £/yr","Saving £/yr","CO2e kg/yr","Net CAPEX £","Simple payback yr","NPV £","IRR %","Lifecycle CO2e kg"]
    ws.append(headers)
    for r in results:
        ws.append([r["option"],r["gas_kwh"],r["grid_import_kwh"],r["grid_export_kwh"],r["solar_generation_kwh"],r["annual_bill_gbp"],r["annual_saving_vs_existing_gbp"],r["operational_co2_kg"],r["net_capex_gbp"],r["simple_payback_years"] if math.isfinite(float(r["simple_payback_years"])) else "> horizon",r["npv_gbp"],100*float(r["irr"]) if math.isfinite(float(r["irr"])) else "n/a",r["lifecycle_co2_kg"]])
    for sheet in wb.worksheets:
        for cell in sheet[1]: cell.font=Font(bold=True,size=14,color="17324A")
    header_fill=PatternFill("solid",fgColor="D9EAF3")
    for cell in ws[6]: cell.font=Font(bold=True); cell.fill=header_fill
    widths=[38,15,18,15,15,14,14,15,15,18,15,11,18]
    for i,w in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=w
    ws.freeze_panes="A7"; ws.sheet_properties.pageSetUpPr.fitToPage=True; ws.page_setup.orientation="landscape"; ws.page_setup.fitToWidth=1

    ws=wb.create_sheet("Monthly selected option")
    rows=monthly_simulation(inputs, OPTIONS[-1]); ws.append([f"Monthly simulation — {OPTIONS[-1].name}"]); ws.append(list(rows[0].keys()))
    for row in rows: ws.append(list(row.values()))
    for cell in ws[2]: cell.font=Font(bold=True); cell.fill=header_fill
    for i in range(1,len(rows[0])+1): ws.column_dimensions[get_column_letter(i)].width=18
    ws.freeze_panes="A3"

    ws=wb.create_sheet("Assumptions register"); ws.append(["Category","Item","Value","Unit","Basis"])
    for row in assumptions_register(inputs): ws.append([row["category"],row["item"],row["value"],row["unit"],row["basis"]])
    for cell in ws[1]: cell.font=Font(bold=True); cell.fill=header_fill
    for col,w in zip("ABCDE",[34,44,24,20,70]): ws.column_dimensions[col].width=w

    ws=wb.create_sheet("Sensitivity"); ws.append(["Parameter","Low NPV £","High NPV £","NPV range £","Low saving £/yr","High saving £/yr"])
    for row in sensitivity_analysis(inputs): ws.append([row["parameter"],row["low_npv_gbp"],row["high_npv_gbp"],row["npv_range_gbp"],row["low_annual_saving_gbp"],row["high_annual_saving_gbp"]])
    for cell in ws[1]: cell.font=Font(bold=True); cell.fill=header_fill
    for col,w in zip("ABCDEF",[28,16,16,16,20,20]): ws.column_dimensions[col].width=w

    ws=wb.create_sheet("Inputs"); ws.append(["Input","Value"])
    for k,v in inputs.__dict__.items(): ws.append([k,v])
    ws.column_dimensions["A"].width=48; ws.column_dimensions["B"].width=28
    out=BytesIO(); wb.save(out); return out.getvalue()


def build_pdf_report(inputs: RetrofitInputs, results: List[Dict]) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    out=BytesIO(); doc=SimpleDocTemplate(out,pagesize=landscape(A4),leftMargin=14*mm,rightMargin=14*mm,topMargin=14*mm,bottomMargin=14*mm,
        title="UK Heat Pump & Solar Retrofit Simulator — Engineering Report",author="Atigbi Egbaseimokumor")
    styles=getSampleStyleSheet(); story=[]
    story.append(Paragraph("UK Heat Pump &amp; Solar Retrofit Simulator",styles["Title"]))
    story.append(Paragraph("Engineering screening report — Atigbi Egbaseimokumor, Marine &amp; Renewable Energy Engineer",styles["Heading3"]))
    story.append(Paragraph(f"Default property: {inputs.property_type}, {inputs.location}, {inputs.floor_area_m2:g} m². "
        "This report is a transparent screening calculation. It is not an RdSAP/SBEM assessment, MCS heat-pump design, "
        "structural/electrical survey, quotation or guarantee of grant eligibility or savings.",styles["BodyText"]))
    story.append(Spacer(1,5*mm))
    data=[["Option","Gas\nkWh/yr","Import\nkWh/yr","Export\nkWh/yr","Bill\n£/yr","Saving\n£/yr","CO₂e\nkg/yr","Net CAPEX\n£","Payback\nyears","NPV\n£"]]
    for r in results:
        data.append([r["option"],_fmt(r["gas_kwh"]),_fmt(r["grid_import_kwh"]),_fmt(r["grid_export_kwh"]),_fmt(r["annual_bill_gbp"]),
                     _fmt(r["annual_saving_vs_existing_gbp"]),_fmt(r["operational_co2_kg"]),_fmt(r["net_capex_gbp"]),
                     _fmt(r["simple_payback_years"],1),_fmt(r["npv_gbp"])])
    table=Table(data,repeatRows=1,colWidths=[62*mm]+[22*mm]*9)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#17324A")),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#9db8c6")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#eef5f8")]),
        ("FONTSIZE",(0,0),(-1,-1),8),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
    story.append(table); story.append(Spacer(1,6*mm))
    best=min(results,key=lambda r:float(r["operational_co2_kg"]))
    story.append(Paragraph("Interpretation",styles["Heading2"]))
    story.append(Paragraph(f"Lowest operational emissions: <b>{best['option']}</b> at {_fmt(best['operational_co2_kg'])} kgCO₂e/year. "
        "Economics are reported honestly under the selected tariffs, CAPEX, grant and escalation assumptions; a negative NPV means "
        "bill savings alone do not recover the investment over the appraisal horizon. Comfort, carbon, resilience, property value and "
        "future tariff changes are not monetised.",styles["BodyText"]))
    story.append(Spacer(1,4*mm)); story.append(Paragraph("Key defaults and sources",styles["Heading2"]))
    bullets=[
        "Ofgem Jan–Mar 2027 average Direct Debit price-cap defaults: electricity 32.69p/kWh + 54.77p/day; gas 10.96p/kWh + 29.65p/day. Editable; temporary VAT treatment noted in methodology.",
        "DESNZ 2026 factors: electricity 0.13096 kgCO₂e/kWh; natural gas 0.18231 kgCO₂e/kWh gross calorific value.",
        "Boiler Upgrade Scheme standard air-to-water heat-pump grant default £7,500 in England/Wales; eligibility not guaranteed.",
        "Monthly heat, COP, solar and battery profiles are screening assumptions, not measured property data.",
    ]
    for b in bullets: story.append(Paragraph("• "+b,styles["BodyText"]))
    story.append(Spacer(1,4*mm)); story.append(Paragraph("Assumptions register (summary)",styles["Heading2"]))
    adata=[["Category","Item","Value","Unit","Basis"]]
    for row in assumptions_register(inputs): adata.append([row["category"],row["item"],row["value"],row["unit"],row["basis"]])
    atable=Table(adata,repeatRows=1,colWidths=[48*mm,58*mm,35*mm,35*mm,84*mm])
    atable.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#2E86AB")),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#b7cbd6")),("FONTSIZE",(0,0),(-1,-1),7),("VALIGN",(0,0),(-1,-1),"TOP")]))
    story.append(atable)
    doc.build(story); return out.getvalue()
