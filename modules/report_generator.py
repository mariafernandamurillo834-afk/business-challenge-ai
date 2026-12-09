import io
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, Reference, LineChart
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter

DOCX_MIME="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX_MIME="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
NAVY="10243A"; BLUE="2563EB"; PALE="EAF1FA"

def _val(v):
    if v is None or pd.isna(v): return "No disponible"
    if isinstance(v,(int,float)): return f"{v:,.2f}"
    return str(v)

def _kpi_rows(k):
    candidates=[("Ingresos",k.get("revenue"),"COP","Suma de ingresos detectados"),
    ("Costos",k.get("cost"),"COP","Suma de costos detectados"),
    ("Utilidad",k.get("profit"),"COP","Ingresos menos costos o utilidad identificada"),
    ("Margen",k.get("margin_pct"),"%","Utilidad / ingresos × 100"),
    ("Clientes únicos",k.get("customers"),"","Conteo de clientes únicos"),
    ("Ticket promedio",k.get("avg_ticket"),"COP","Ingresos / clientes únicos"),
    ("Crecimiento",k.get("growth_pct"),"%","Variación mensual frente al mes anterior"),
    ("Satisfacción promedio",k.get("satisfaction_mean"),"","Promedio de puntuaciones disponibles"),
    ("Flujo de caja",k.get("cashflow"),"COP","Suma de flujo de caja detectado"),
    ("Conversión",k.get("conversion_pct"),"%","Conversiones / leads × 100"),
    ("CAC",k.get("cac"),"COP","Gasto de marketing / clientes únicos"),
    ("Ausentismo",k.get("absenteeism_pct"),"%","Días ausentes / días programados × 100"),
    ("Rotación",k.get("turnover_pct"),"%","Retiros / promedio de empleados × 100"),
    ("Productividad por empleado",k.get("productivity_per_employee"),"COP","Ingresos / promedio de empleados")]
    return [(n,v,u,m) for n,v,u,m in candidates if v is not None]

def _insights(df,k):
    items=[]
    for name,val,unit,method in _kpi_rows(k):
        if name in ("Margen","Crecimiento","Satisfacción promedio","Conversión","Ausentismo","Rotación"):
            items.append(f"{name}: {val:.2f}{unit}. Indicador calculado con la metodología disponible.")
        elif name in ("Ingresos","Utilidad","Costos","Clientes únicos"):
            items.append(f"{name}: {_val(val)}{(' '+unit) if unit else ''}, según los registros analizados.")
    if df.isna().sum().sum():
        items.append(f"Calidad de datos: {int(df.isna().sum().sum()):,} celdas vacías presentes.")
    dup=int(df.duplicated().sum())
    if dup: items.append(f"Se detectaron {dup:,} filas completamente duplicadas.")
    nums=df.select_dtypes(include="number")
    for col in list(nums.columns)[:2]:
        s=pd.to_numeric(nums[col],errors="coerce").dropna()
        if len(s)>1: items.append(f"{col}: promedio {_val(s.mean())}; mínimo {_val(s.min())} y máximo {_val(s.max())}.")
    cats=[c for c in df.columns if (pd.api.types.is_object_dtype(df[c]) or isinstance(df[c].dtype,pd.CategoricalDtype)) and 1<df[c].nunique(dropna=True)<=20]
    if cats:
        col=cats[0];top=df[col].fillna("Sin dato").astype(str).value_counts()
        if len(top):items.append(f"{col}: categoría más frecuente «{top.index[0]}» ({int(top.iloc[0]):,} registros).")
    return items[:7] or ["El archivo contiene registros y variables para revisión. No se identificaron KPI de negocio reconocibles; consulte los resúmenes descriptivos de las variables."]

def _recommendations(df,k):
    rec=[]
    if int(df.isna().sum().sum())>0:
        rec.append(("Completar o documentar los valores vacíos en las variables con mayor faltante.","Alta","Mejorar confiabilidad del análisis"))
    if int(df.duplicated().sum())>0:
        rec.append(("Validar y depurar las filas duplicadas antes de usar los resultados.","Alta","Evitar conteos o sumas duplicadas"))
    if k.get("margin_pct") is not None and k["margin_pct"]<25:
        rec.append(("Revisar estructura de costos y rentabilidad por producto, canal o segmento disponible.","Alta","Identificar factores que presionan el margen"))
    if k.get("growth_pct") is not None and k["growth_pct"]<0:
        rec.append(("Comparar ventas por periodo y segmento para localizar la contribución a la variación negativa.","Alta","Priorizar acciones de recuperación comercial"))
    if k.get("satisfaction_mean") is not None and k["satisfaction_mean"]<3.5:
        rec.append(("Analizar las respuestas de satisfacción por categoría disponible y validar causas con clientes.","Alta","Enfocar iniciativas de experiencia"))
    if not rec: rec.append(("Monitorear periódicamente los indicadores observados y segmentarlos por las dimensiones disponibles.","Media","Detectar variaciones y apoyar decisiones oportunas"))
    rec.append(("Definir una línea base y revisar el resultado de las acciones en el siguiente periodo comparable.","Media","Medir la efectividad de las decisiones"))
    return rec[:5]

def _charts(df):
    charts=[]
    numeric=df.select_dtypes(include="number")
    for col in list(numeric.columns)[:2]:
        s=pd.to_numeric(numeric[col],errors="coerce").dropna()
        if len(s)>1:
            fig,ax=plt.subplots(figsize=(6.5,3.1));ax.hist(s,bins=min(14,max(5,int(s.nunique()))),edgecolor="white")
            ax.set_title(f"Distribución de {col}");ax.set_xlabel(col);ax.set_ylabel("Frecuencia");fig.tight_layout()
            b=io.BytesIO();fig.savefig(b,format="png",dpi=130);plt.close(fig);b.seek(0)
            interpretation=f"La distribución refleja los valores presentes de «{col}»; rango observado {_val(s.min())} a {_val(s.max())}."
            charts.append((b,interpretation))
    cats=[c for c in df.columns if (pd.api.types.is_object_dtype(df[c]) or isinstance(df[c].dtype,pd.CategoricalDtype)) and 1<df[c].nunique(dropna=True)<=12]
    if cats and len(charts)<3:
        col=cats[0];counts=df[col].fillna("Sin dato").astype(str).value_counts().head(10)
        fig,ax=plt.subplots(figsize=(6.5,3.1));counts.sort_values().plot(kind="barh",ax=ax)
        ax.set_title(f"Frecuencia por {col}");ax.set_xlabel("Registros");fig.tight_layout()
        b=io.BytesIO();fig.savefig(b,format="png",dpi=130);plt.close(fig);b.seek(0)
        charts.append((b,f"Se comparan las categorías más frecuentes de «{col}» según el número de registros."))
    return charts[:3]

def generate_word_report(df,name,company,sector,period,k,validation=None,ai_analysis=None):
    if not isinstance(df,pd.DataFrame) or df.empty: raise ValueError("No hay registros para generar el informe.")
    doc=Document();sec=doc.sections[0]
    sec.top_margin=Inches(.55);sec.bottom_margin=Inches(.55);sec.left_margin=Inches(.7);sec.right_margin=Inches(.7)
    normal=doc.styles["Normal"];normal.font.name="Aptos";normal.font.size=Pt(9);normal.font.color.rgb=RGBColor(45,55,72)
    p=doc.add_paragraph();p.alignment=1;r=p.add_run("BUSINESS CHALLENGE AI");r.bold=True;r.font.size=Pt(24);r.font.color.rgb=RGBColor(16,36,58)
    p=doc.add_paragraph();p.alignment=1;r=p.add_run("INFORME EJECUTIVO EMPRESARIAL");r.bold=True;r.font.size=Pt(17)
    for line in [f"Análisis: {company} · {sector}",f"Archivo: {name}",f"Periodo: {period}",f"Fecha de elaboración: {datetime.now():%d/%m/%Y}",f"{len(df):,} registros · {len(df.columns)} variables"]:
        p=doc.add_paragraph(line);p.alignment=1
    doc.add_page_break()
    insights=_insights(df,k);kpis=_kpi_rows(k);recs=_recommendations(df,k);charts=_charts(df)
    doc.add_heading("1. Resumen ejecutivo",0)
    desc=f"Se analizaron {len(df):,} registros y {len(df.columns)} variables del archivo «{name}», correspondientes al periodo {period}. "
    notable=[f"{n}: {_val(v)}{(' '+u) if u else ''}" for n,v,u,m in kpis[:3]]
    desc+="Los indicadores disponibles muestran "+("; ".join(notable) if notable else "que no se identificaron KPI empresariales estándar con los campos presentes")+". "
    desc+="El diagnóstico se limita a resultados calculados a partir de los datos suministrados; los indicadores ausentes no se interpretan como cero."
    doc.add_paragraph(desc)
    if insights:doc.add_paragraph("Situación observada: "+ " ".join(insights[:2]))
    doc.add_heading("2. Indicadores principales",1)
    t=doc.add_table(rows=1,cols=3);t.style="Light Shading Accent 1"
    for j,x in enumerate(["Indicador","Resultado","Interpretación breve"]):t.rows[0].cells[j].text=x
    for n,v,u,m in kpis[:8]:
        cells=t.add_row().cells;cells[0].text=n;cells[1].text=f"{_val(v)}{(' '+u) if u else ''}";cells[2].text=m
    doc.add_heading("3. Análisis de resultados",1)
    for insight in insights[:5]:doc.add_paragraph(insight,style="List Bullet")
    for idx,(chart,interp) in enumerate(charts,1):
        doc.add_picture(chart,width=Inches(5.8));doc.add_paragraph(f"Gráfico {idx}. {interp}")
    doc.add_heading("4. Conclusiones",1)
    conclusions=insights[:4]
    if not conclusions:conclusions=["Los datos disponibles permiten una lectura descriptiva; se recomienda ampliar las variables para indicadores de negocio adicionales."]
    for item in conclusions[:5]:doc.add_paragraph(item,style="List Bullet")
    doc.add_heading("5. Recomendaciones",1)
    for action,priority,benefit in recs:
        doc.add_paragraph(f"{action} Prioridad: {priority}. Beneficio esperado: {benefit}.",style="List Bullet")
    doc.add_heading("6. Plan de acción",1)
    t=doc.add_table(rows=1,cols=5);t.style="Light Shading Accent 1"
    for j,x in enumerate(["Acción","Responsable sugerido","Prioridad","Plazo sugerido","KPI seguimiento"]):t.rows[0].cells[j].text=x
    owners=["Analítica / área responsable","Finanzas / Control de gestión","Líder de área"]
    for i,(action,priority,benefit) in enumerate(recs):
        cells=t.add_row().cells
        vals=[action,owners[i%len(owners)],priority,"30 días" if priority=="Alta" else "60 días","Indicador pertinente de la fuente; comparación contra línea base"]
        for j,x in enumerate(vals):cells[j].text=x
    out=io.BytesIO();doc.save(out);data=out.getvalue()
    if not data.startswith(b"PK"):raise RuntimeError("La salida DOCX no tiene una firma válida.")
    return data

def generate_excel_report(df,name,company,sector,period,k):
    if not isinstance(df,pd.DataFrame) or df.empty:raise ValueError("No hay registros para generar el Excel.")
    wb=Workbook();dash=wb.active;dash.title="Dashboard"
    dash.append(["BUSINESS CHALLENGE AI · DASHBOARD EJECUTIVO"])
    for row in [["Empresa",company],["Sector",sector],["Periodo",period],["Fuente",name],["Registros",len(df)],[],["KPI","Resultado"]]:dash.append(row)
    kpis=_kpi_rows(k)
    for n,v,u,m in kpis:dash.append([n,v if v is not None else "No disponible"])
    dash.freeze_panes="A8";dash.column_dimensions["A"].width=30;dash.column_dimensions["B"].width=24
    for c in dash[1]:c.font=Font(bold=True,size=16,color="FFFFFF");c.fill=PatternFill("solid",fgColor=NAVY)
    for c in dash[7]:c.font=Font(bold=True,color="FFFFFF");c.fill=PatternFill("solid",fgColor=BLUE)
    if kpis:
        chart=BarChart();chart.type="bar";chart.title="Indicadores principales";chart.style=10
        chart.add_data(Reference(dash,min_col=2,min_row=7,max_row=7+min(len(kpis),8)),titles_from_data=True)
        chart.set_categories(Reference(dash,min_col=1,min_row=8,max_row=7+min(len(kpis),8)));chart.height=8;chart.width=15;dash.add_chart(chart,"D2")
    dataws=wb.create_sheet("Datos")
    dataws.append([str(c) for c in df.columns])
    for row in df.astype(object).where(pd.notna(df),None).itertuples(index=False,name=None):dataws.append(list(row))
    dataws.freeze_panes="A2";dataws.auto_filter.ref=dataws.dimensions
    if len(df.columns)<=100:
        tab=Table(displayName="DatasetTable",ref=dataws.dimensions);tab.tableStyleInfo=TableStyleInfo(name="TableStyleMedium2",showRowStripes=True,showColumnStripes=False);dataws.add_table(tab)
    for i,col in enumerate(df.columns,1):dataws.column_dimensions[get_column_letter(i)].width=min(32,max(12,len(str(col))+3))
    ind=wb.create_sheet("Indicadores");ind.append(["KPI","Resultado","Fórmula / metodología","Interpretación"])
    for n,v,u,m in kpis:ind.append([n,v if v is not None else "No disponible",m,m])
    ind.freeze_panes="A2";ind.auto_filter.ref=ind.dimensions
    for col,width in {"A":30,"B":22,"C":44,"D":44}.items():ind.column_dimensions[col].width=width
    cr=wb.create_sheet("Conclusiones y recomendaciones");cr.append(["Hallazgo / conclusión","Recomendación","Prioridad","Beneficio esperado"])
    ins=_insights(df,k);recs=_recommendations(df,k)
    for i,item in enumerate(ins[:5]):
        rec=recs[min(i,len(recs)-1)]
        cr.append([item,rec[0],rec[1],rec[2]])
    cr.freeze_panes="A2";cr.auto_filter.ref=cr.dimensions
    for col,width in {"A":55,"B":65,"C":16,"D":45}.items():cr.column_dimensions[col].width=width
    plan=wb.create_sheet("Plan de acción");plan.append(["Acción","Responsable","Prioridad","Plazo","KPI seguimiento"])
    owners=["Analítica / área responsable","Finanzas / Control de gestión","Líder de área"]
    for i,(action,priority,benefit) in enumerate(recs):
        plan.append([action,owners[i%3],priority,"30 días" if priority=="Alta" else "60 días","Indicador de la fuente; comparación con línea base"])
    plan.freeze_panes="A2";plan.auto_filter.ref=plan.dimensions
    for col,width in {"A":65,"B":32,"C":16,"D":18,"E":48}.items():plan.column_dimensions[col].width=width
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines=False
        for row in ws.iter_rows():
            for cell in row:cell.alignment=Alignment(vertical="center",wrap_text=True)
            if row[0].row>1 and row[0].row%2==0:
                for cell in row:cell.fill=PatternFill("solid",fgColor="F4F7FB")
        for row in ws.iter_rows(min_row=2,max_row=ws.max_row):
            for cell in row:
                if cell.column==2 and isinstance(cell.value,(int,float)):cell.number_format="#,##0.00"
    for ws in [ind,cr,plan]:
        for cell in ws[1]:cell.font=Font(bold=True,color="FFFFFF");cell.fill=PatternFill("solid",fgColor=BLUE)
    for cell in dataws[1]:cell.font=Font(bold=True,color="FFFFFF");cell.fill=PatternFill("solid",fgColor=NAVY)
    out=io.BytesIO();wb.save(out);data=out.getvalue()
    if not data.startswith(b"PK"):raise RuntimeError("La salida XLSX no tiene una firma válida.")
    return data
