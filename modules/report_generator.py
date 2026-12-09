import io
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.section import WD_ORIENT
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, Reference, PieChart, LineChart
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

DOCX_MIME="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX_MIME="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

def _fmt(value, prefix=""):
    if value is None or pd.isna(value): return "No disponible"
    return f"{prefix}{value:,.2f}"

def _chart_image(series, title, kind="hist"):
    fig, ax = plt.subplots(figsize=(7.2,3.6))
    if kind=="hist": ax.hist(series.dropna(),bins=16,edgecolor="white")
    else: series.value_counts().head(12).sort_values().plot(kind="barh",ax=ax)
    ax.set_title(title); fig.tight_layout()
    out=io.BytesIO();fig.savefig(out,format="png",dpi=150);plt.close(fig);out.seek(0)
    return out

def generate_word_report(df, name, company, sector, period, k, validation=None, ai_analysis=None):
    if df is None or not isinstance(df,pd.DataFrame) or df.empty: raise ValueError("No hay registros para crear el informe.")
    doc=Document()
    sec=doc.sections[0];sec.orientation=WD_ORIENT.LANDSCAPE;sec.page_width=Inches(11);sec.page_height=Inches(8.5)
    sec.top_margin=Inches(.55);sec.bottom_margin=Inches(.55);sec.left_margin=Inches(.65);sec.right_margin=Inches(.65)
    normal=doc.styles["Normal"];normal.font.name="Aptos";normal.font.size=Pt(9);normal.font.color.rgb=RGBColor(45,55,72)
    cover=doc.add_paragraph();cover.alignment=1
    run=cover.add_run("BUSINESS CHALLENGE AI");run.bold=True;run.font.size=Pt(28);run.font.color.rgb=RGBColor(16,36,58)
    p=doc.add_paragraph();p.alignment=1
    r=p.add_run("INFORME EMPRESARIAL · ANÁLISIS Y TOMA DE DECISIONES");r.bold=True;r.font.size=Pt(16)
    for line in [f"Empresa: {company}",f"Sector: {sector}",f"Periodo: {period}",f"Archivo fuente: {name}",f"Fecha de generación: {datetime.now():%d/%m/%Y %H:%M}",f"Registros analizados: {len(df):,} | Variables: {len(df.columns)}"]:
        p=doc.add_paragraph(line);p.alignment=1
    doc.add_page_break()
    doc.add_heading("1. Resumen ejecutivo",0)
    metric_items=[("Ingresos",k.get("revenue"),"COP "),("Costos",k.get("cost"),"COP "),("Utilidad",k.get("profit"),"COP "),("Margen",k.get("margin_pct"),"%"),("Clientes únicos",k.get("customers"),""),("Ticket promedio",k.get("avg_ticket"),"COP "),("Crecimiento",k.get("growth_pct"),"%"),("Satisfacción promedio",k.get("satisfaction_mean"),""),("Flujo de caja",k.get("cashflow"),"COP "),("CAC",k.get("cac"),"COP ")]
    table=doc.add_table(rows=1,cols=2);table.style="Light Shading Accent 1";table.rows[0].cells[0].text="KPI";table.rows[0].cells[1].text="Valor"
    for label,value,prefix in metric_items:
        cells=table.add_row().cells;cells[0].text=label;cells[1].text=_fmt(value,prefix)
    doc.add_heading("2. Objetivo del análisis",1)
    doc.add_paragraph("Describir los datos proporcionados, calcular indicadores cuando las variables requeridas están disponibles, identificar hallazgos respaldados por el archivo y apoyar decisiones empresariales. No se incorporan valores externos ni se inventan datos.")
    doc.add_heading("3. Descripción de los datos",1)
    doc.add_paragraph(f"Fuente: {name}. Dimensión: {len(df):,} filas y {len(df.columns)} columnas. Periodo informado: {period}.")
    prof=pd.DataFrame({"Variable":df.columns.astype(str),"Tipo":df.dtypes.astype(str),"Nulos":df.isna().sum().values,"Valores únicos":df.nunique(dropna=True).values})
    t=doc.add_table(rows=1,cols=4);t.style="Light Shading Accent 1"
    for j,col in enumerate(prof.columns):t.rows[0].cells[j].text=str(col)
    for _,row in prof.iterrows():
        cells=t.add_row().cells
        for j,val in enumerate(row):cells[j].text=str(val)
    doc.add_heading("4. Análisis detallado e interpretación",1)
    areas={"Finanzas":["revenue","cost","profit","margin_pct","cashflow","break_even","debt_ratio_pct"],"Comercial":["customers","avg_ticket","units","growth_pct","conversion_pct"],"Marketing":["marketing_cost","cac"],"Operaciones":["units","cost"],"Talento humano":["employees_avg","turnover_pct","absenteeism_pct","productivity_per_employee","performance_mean"],"Experiencia cliente":["satisfaction_mean"]}
    for area,keys in areas.items():
        doc.add_heading(area,2);avail=[(key,k.get(key)) for key in keys if k.get(key) is not None]
        if avail:
            for key,val in avail:doc.add_paragraph(f"{key}: {val:,.3f}" if isinstance(val,(int,float)) else f"{key}: {val}",style="List Bullet")
        else:doc.add_paragraph("No hay variables suficientes para calcular indicadores de esta área. No se estiman valores.")
    doc.add_heading("5. Gráficos e interpretación visual",1)
    numeric=df.select_dtypes(include="number")
    for col in list(numeric.columns)[:5]:
        series=pd.to_numeric(numeric[col],errors="coerce").dropna()
        if len(series)>0:
            doc.add_paragraph(f"Distribución observada para {col}; representa únicamente los valores presentes en la fuente.")
            doc.add_picture(_chart_image(series,f"Distribución: {col}"),width=Inches(6.4))
    categoricals=[col for col in df.columns if (pd.api.types.is_object_dtype(df[col]) or isinstance(df[col].dtype,pd.CategoricalDtype)) and 1<df[col].nunique(dropna=True)<=15]
    for col in categoricals[:3]:
        counts=df[col].fillna("Sin dato").astype(str).value_counts().head(12)
        doc.add_paragraph(f"Frecuencias observadas en {col}.")
        doc.add_picture(_chart_image(counts,f"Distribución categórica: {col}",kind="bar"),width=Inches(6.4))
    doc.add_heading("6. Hallazgos",1)
    findings=[]
    if k.get("margin_pct") is not None:findings.append(f"Margen calculado: {k['margin_pct']:.2f}%.")
    if k.get("growth_pct") is not None:findings.append(f"Cambio de ingresos comparativo calculado: {k['growth_pct']:.2f}%.")
    if k.get("satisfaction_mean") is not None:findings.append(f"Satisfacción promedio observada: {k['satisfaction_mean']:.2f}.")
    findings.append(f"El dataset contiene {int(df.isna().sum().sum()):,} celdas nulas y {int(df.duplicated().sum()):,} filas duplicadas completas.")
    for f in findings:doc.add_paragraph(f,style="List Bullet")
    doc.add_heading("7. Conclusiones",1)
    doc.add_paragraph("Las conclusiones se limitan a los indicadores y distribuciones calculados desde la base. La disponibilidad de métricas depende de los campos reconocidos; una ausencia de indicador no equivale a un resultado cero.")
    doc.add_heading("8. Recomendaciones estratégicas y operativas",1)
    recs=[]
    if k.get("margin_pct") is not None and k["margin_pct"]<25:
        recs=["Priorizar el desglose de costos y margen por segmento antes de impulsar expansión.","Validar costos unitarios y revisar opciones de proveedores apoyándose en los datos disponibles.","Probar ajustes comerciales de forma controlada y vigilar margen e ingresos."]
    elif k.get("growth_pct") is not None and k["growth_pct"]<0:
        recs=["Analizar las categorías/canales con mayor aporte a la variación negativa, si están en la base.","Verificar comparabilidad y completitud de periodos.","Definir un piloto con línea base y KPI de seguimiento."]
    elif k.get("satisfaction_mean") is not None and k["satisfaction_mean"]<3.5:
        recs=["Investigar causas de la satisfacción observada mediante segmentación disponible.","Asignar responsables a causas identificadas y medir mejora.","Monitorear satisfacción en periodos comparables."]
    else:
        recs=["Segmentar los resultados usando campos disponibles para identificar oportunidades y riesgos.","Validar las hipótesis con responsables de las áreas antes de asignar inversión.","Definir piloto, línea base y KPI de seguimiento antes de escalar."]
    for item in recs:doc.add_paragraph(item,style="List Number")
    doc.add_heading("9. Plan de acción y seguimiento",1)
    action=doc.add_table(rows=1,cols=4);action.style="Light Shading Accent 1"
    for j,val in enumerate(["Acción sugerida","Responsable sugerido","Indicador de seguimiento","Cadencia sugerida"]):action.rows[0].cells[j].text=val
    owners=["Finanzas / Control de gestión","Comercial / Marketing","Operaciones / Dirección"]
    kpis=["Margen e ingresos frente a línea base","KPI segmentado disponible","KPI operativo pertinente disponible"]
    for i,item in enumerate(recs):
        cells=action.add_row().cells
        for j,val in enumerate([item,owners[i%3],kpis[i%3],"Mensual; ajustar al periodo del dataset"]):cells[j].text=val
    doc.add_heading("10. Alertas de calidad",1)
    if validation:
        for item in validation:doc.add_paragraph(str(item),style="List Bullet")
    else:doc.add_paragraph("No se reportaron alertas por el validador suministrado.")
    if ai_analysis:
        doc.add_heading("11. Consultoría IA (si fue solicitada)",1)
        doc.add_paragraph(str(ai_analysis))
    doc.add_heading("12. Anexo: registros íntegros de la fuente",1)
    doc.add_paragraph(f"Se adjuntan en este documento los {len(df):,} registros. La tabla refleja el contenido importado; no se limita a una muestra.")
    appendix=df.astype(object).where(pd.notna(df), "")
    tbl=doc.add_table(rows=1,cols=len(df.columns));tbl.style="Table Grid"
    for j,col in enumerate(df.columns):tbl.rows[0].cells[j].text=str(col)
    for _,row in appendix.iterrows():
        cells=tbl.add_row().cells
        for j,val in enumerate(row):cells[j].text=str(val)[:200]
    out=io.BytesIO();doc.save(out);data=out.getvalue()
    if not data.startswith(b"PK"):raise RuntimeError("DOCX creado con firma de archivo inválida.")
    return data

def generate_excel_report(df,name,company,sector,period,k):
    if df is None or not isinstance(df,pd.DataFrame) or df.empty:raise ValueError("No hay registros para crear el Excel.")
    wb=Workbook();summary=wb.active;summary.title="Resumen ejecutivo"
    summary.append(["BUSINESS CHALLENGE AI · INFORME EMPRESARIAL"])
    for row in [["Empresa",company],["Sector",sector],["Periodo",period],["Fuente",name],["Registros analizados",len(df)],["Variables",len(df.columns)],[],["Indicador KPI","Valor"]]:summary.append(row)
    metrics=[("Ingresos",k.get("revenue")),("Costos",k.get("cost")),("Utilidad",k.get("profit")),("Margen (%)",k.get("margin_pct")),("Clientes únicos",k.get("customers")),("Ticket promedio",k.get("avg_ticket")),("Crecimiento (%)",k.get("growth_pct")),("Satisfacción promedio",k.get("satisfaction_mean")),("Flujo de caja",k.get("cashflow")),("CAC",k.get("cac"))]
    for label,val in metrics:summary.append([label,val if val is not None else "No disponible"])
    summary.freeze_panes="A9";summary.column_dimensions["A"].width=32;summary.column_dimensions["B"].width=25
    for cell in summary[1]:cell.font=Font(bold=True,size=16,color="FFFFFF");cell.fill=PatternFill("solid",fgColor="10243A")
    for cell in summary[8]:cell.font=Font(bold=True,color="FFFFFF");cell.fill=PatternFill("solid",fgColor="2563EB")
    chart=BarChart();chart.type="bar";chart.title="KPI financieros (valores de origen)";chart.style=10
    chart.add_data(Reference(summary,min_col=2,min_row=9,max_row=11),titles_from_data=False);chart.set_categories(Reference(summary,min_col=1,min_row=9,max_row=11));chart.height=8;chart.width=16;summary.add_chart(chart,"D2")
    raw=wb.create_sheet("Datos originales")
    for row in [df.columns.tolist()]+df.astype(object).where(pd.notna(df),None).values.tolist():raw.append(row)
    raw.freeze_panes="A2";raw.auto_filter.ref=raw.dimensions
    processed=wb.create_sheet("Datos procesados")
    clean=df.copy()
    for col in clean.columns:
        if clean[col].dtype=="object":
            converted=pd.to_numeric(clean[col],errors="coerce")
            if converted.notna().sum()>0 and converted.notna().sum()>=clean[col].notna().sum()*.8:clean[col]=converted
    for row in [clean.columns.tolist()]+clean.astype(object).where(pd.notna(clean),None).values.tolist():processed.append(row)
    processed.freeze_panes="A2";processed.auto_filter.ref=processed.dimensions
    for idx,col in enumerate(df.columns,1):
        width=min(max(len(str(col))+3,12),30);raw.column_dimensions[get_column_letter(idx)].width=width;processed.column_dimensions[get_column_letter(idx)].width=width
    for ws,tabname in [(raw,"OriginalDataTable"),(processed,"ProcessedDataTable")]:
        if len(df.columns)<=100 and len(df)>0:
            tab=Table(displayName=tabname,ref=ws.dimensions);tab.tableStyleInfo=TableStyleInfo(name="TableStyleMedium2",showRowStripes=True,showColumnStripes=False);ws.add_table(tab)
    num=clean.select_dtypes(include="number")
    desc=wb.create_sheet("Indicadores estadísticos")
    if not num.empty:
        stats=num.describe().transpose().round(4).reset_index()
        for row in [stats.columns.tolist()]+stats.values.tolist():desc.append([str(x) for x in row])
        desc.freeze_panes="A2";desc.auto_filter.ref=desc.dimensions
        if len(stats)>0:
            bar=BarChart();bar.type="bar";bar.title="Promedios por variable numérica";bar.add_data(Reference(desc,min_col=2,min_row=1,max_row=desc.max_row),titles_from_data=True);bar.set_categories(Reference(desc,min_col=1,min_row=2,max_row=desc.max_row));bar.height=9;bar.width=16;desc.add_chart(bar,"J2")
    else:desc.append(["No hay columnas numéricas para estadística descriptiva."])
    catcols=[col for col in clean.columns if (pd.api.types.is_object_dtype(clean[col]) or isinstance(clean[col].dtype,pd.CategoricalDtype)) and 1<clean[col].nunique(dropna=True)<=15]
    if catcols:
        seg=wb.create_sheet("Tablas y gráficos")
        for ix,col in enumerate(catcols[:5]):
            counts=clean[col].fillna("Sin dato").astype(str).value_counts().head(12)
            start=ix*18+1;seg.cell(start,1,f"Distribución de: {col}");seg.cell(start+1,1,"Categoría");seg.cell(start+1,2,"Cantidad")
            for ri,(label,count) in enumerate(counts.items(),start+2):seg.cell(ri,1,label);seg.cell(ri,2,int(count))
            pie=PieChart();pie.title=f"Composición: {col}";pie.add_data(Reference(seg,min_col=2,min_row=start+1,max_row=start+1+len(counts)),titles_from_data=True);pie.set_categories(Reference(seg,min_col=1,min_row=start+2,max_row=start+1+len(counts)));pie.height=8;pie.width=13;seg.add_chart(pie,f"D{start}")
        seg.column_dimensions["A"].width=30;seg.column_dimensions["B"].width=18
    conclusion=wb.create_sheet("Conclusiones y recomendaciones")
    conclusion.append(["Conclusiones basadas en indicadores disponibles"])
    conclusion.append(["Ingresos",k.get("revenue") if k.get("revenue") is not None else "No disponible"])
    conclusion.append(["Utilidad",k.get("profit") if k.get("profit") is not None else "No disponible"])
    conclusion.append(["Margen (%)",k.get("margin_pct") if k.get("margin_pct") is not None else "No disponible"])
    conclusion.append(["Recomendación","Validar los resultados segmentados con las áreas responsables antes de tomar decisiones o asignar presupuesto."])
    conclusion.append(["Nota","No se agregan cifras ni resultados no calculados desde el dataset."])
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines=False
        for row in ws.iter_rows():
            for cell in row:cell.alignment=Alignment(vertical="center")
    out=io.BytesIO();wb.save(out);data=out.getvalue()
    if not data.startswith(b"PK"):raise RuntimeError("XLSX creado con firma de archivo inválida.")
    return data
