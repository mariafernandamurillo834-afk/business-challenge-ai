import io
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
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

def _decision_guidance(df,k):
    """Decisiones gerenciales sugeridas y vinculadas a métricas observadas."""
    decisions=[]
    def add(evidence,decision,priority="Media"):
        decisions.append((evidence,decision,priority))
    margin=k.get("margin_pct")
    if margin is not None:
        if margin<0:add(f"Margen observado negativo ({margin:.2f}%).","Evaluar un plan inmediato de revisión de costos, precios y mezcla de productos/servicios antes de ampliar operaciones.","Alta")
        elif margin<25:add(f"Margen observado de {margin:.2f}%, por debajo del umbral orientativo usado en el informe.","Analizar rentabilidad por producto, canal o segmento disponible y priorizar medidas sobre los segmentos de menor contribución.","Alta")
        else:add(f"Margen observado de {margin:.2f}%.","Mantener seguimiento del margen por periodo y segmento; validar que el resultado se sostenga antes de aumentar inversión.","Media")
    growth=k.get("growth_pct")
    if growth is not None and growth<0:add(f"Variación de ingresos observada negativa ({growth:.2f}%).","Identificar los periodos, productos o canales que explican la caída y definir un plan de recuperación focalizado.","Alta")
    elif growth is not None and growth>0:add(f"Variación de ingresos observada positiva ({growth:.2f}%).","Evaluar qué segmentos contribuyen al crecimiento y asignar recursos gradualmente a los que también mantienen rentabilidad.","Media")
    satisfaction=k.get("satisfaction_mean")
    if satisfaction is not None and satisfaction<3.5:add(f"Satisfacción promedio {satisfaction:.2f} en la escala disponible.","Priorizar la revisión de la experiencia en los segmentos con menor satisfacción y validar las causas con clientes.","Alta")
    elif satisfaction is not None:add(f"Satisfacción promedio {satisfaction:.2f} en la escala disponible.","Sostener las prácticas que acompañan la satisfacción y monitorear cambios por segmento.","Media")
    missing=int(df.isna().sum().sum())
    if missing:add(f"{missing:,} celdas vacías en la fuente.","Antes de decisiones de alto impacto, completar o documentar los campos faltantes que afectan los indicadores.","Alta")
    duplicates=int(df.duplicated().sum())
    if duplicates:add(f"{duplicates:,} filas duplicadas exactas.","Validar duplicados con la clave de negocio y depurar solo después de confirmar que son registros repetidos.","Alta")
    # Reglas de ciberseguridad activadas solo si los campos y categorías existen.
    norm=lambda x: str(x).lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u").replace("_"," ").strip()
    sevcol=next((col for col in df.columns if norm(col) in ("severidad","nivel de severidad","severity")),None)
    statuscol=next((col for col in df.columns if norm(col) in ("estado remediacion","estado de remediacion","estado","remediation status")),None)
    if sevcol:
        severity=df[sevcol].astype(str).map(norm)
        high=int(severity.isin(["critica","critical","alta","high"]).sum())
        if high:add(f"{high:,} incidentes clasificados como críticos/altos en la columna «{sevcol}».","Priorizar triage y asignación de responsables a incidentes severos; revisar estado y antigüedad antes de establecer fechas comprometidas.","Alta")
    if statuscol:
        status=df[statuscol].astype(str).map(norm)
        pending=int(status.isin(["pendiente","pendiente de parche","en investigacion","open","unresolved"]).sum())
        if pending:add(f"{pending:,} registros con estado pendiente o en investigación en «{statuscol}».","Establecer seguimiento operativo de pendientes, responsables y fechas de remediación; medir evolución contra la línea base.","Alta")
    if not decisions:
        add("Las variables presentes no activaron reglas de decisión específicas.","Revisar los indicadores descriptivos y definir objetivos y línea base con responsables de la empresa antes de elegir una intervención.","Media")
    return decisions[:6]

def _swot_matrix(df,k):
    strengths=[];weaknesses=[];opportunities=[];threats=[]
    margin=k.get("margin_pct");growth=k.get("growth_pct");satisfaction=k.get("satisfaction_mean")
    if margin is not None:
        if margin>=25:strengths.append(f"Margen observado de {margin:.2f}% (umbral orientativo).")
        elif margin>=0:weaknesses.append(f"Margen de {margin:.2f}%: revisar rentabilidad por segmento.")
        else:weaknesses.append(f"Margen negativo de {margin:.2f}%; el resultado requiere revisión de costos e ingresos.")
    if growth is not None:
        if growth>0:strengths.append(f"Variación positiva de ingresos: {growth:.2f}% en periodo comparado.")
        elif growth<0:weaknesses.append(f"Variación negativa de ingresos: {growth:.2f}% en periodo comparado.")
    if satisfaction is not None:
        if satisfaction>=3.5:strengths.append(f"Satisfacción media registrada: {satisfaction:.2f}.")
        else:weaknesses.append(f"Satisfacción media de {satisfaction:.2f}; revisar experiencia por segmento.")
    missing=int(df.isna().sum().sum());dups=int(df.duplicated().sum())
    if missing:weaknesses.append(f"{missing:,} celdas vacías pueden limitar el análisis.")
    if dups:weaknesses.append(f"{dups:,} filas idénticas requieren validación.")
    cats=[col for col in df.columns if (pd.api.types.is_object_dtype(df[col]) or isinstance(df[col].dtype,pd.CategoricalDtype)) and 1<df[col].nunique(dropna=True)<=20]
    if cats:
        col=cats[0];freq=df[col].fillna("Sin dato").astype(str).value_counts()
        opportunities.append(f"Segmentación disponible por «{col}»: comparar categorías para focalizar recursos.")
        if len(freq)>1 and freq.iloc[0]/max(1,len(df))>.5:threats.append(f"Concentración de registros en «{freq.index[0]}» ({freq.iloc[0]/len(df)*100:.1f}%) para «{col}»; verificar dependencia de segmento.")
    if growth is not None and growth>0:opportunities.append("Evaluar expansión gradual en segmentos que contribuyan al crecimiento, verificando rentabilidad.")
    if margin is not None and margin>=25:opportunities.append("Considerar reinversión selectiva si se confirma la sostenibilidad del margen.")
    if not opportunities:opportunities.append("Oportunidad por validar con datos de mercado, clientes o metas estratégicas.")
    if not threats:threats.append("Amenazas externas no identificables en esta fuente; contrastar competencia, mercado y regulación.")
    if not strengths:strengths.append("No se identificaron fortalezas cuantificables con los KPI disponibles.")
    if not weaknesses:weaknesses.append("No se identificaron debilidades cuantificables con los campos actuales.")
    return {"Fortalezas":strengths[:4],"Debilidades":weaknesses[:4],"Oportunidades":opportunities[:4],"Amenazas":threats[:4]}

def _charts(df):
    charts=[]
    datecol=None
    revenuecol=None
    # Busca aliases reconocidos para una gráfica temporal de ingresos.
    try:
        from modules.kpi_engine import find_column
        datecol=find_column(df,"date");revenuecol=find_column(df,"revenue")
    except Exception:
        pass
    if datecol and revenuecol:
        tmp=pd.DataFrame({"Fecha":pd.to_datetime(df[datecol],errors="coerce"),"Ingresos":pd.to_numeric(df[revenuecol],errors="coerce")}).dropna()
        monthly=tmp.groupby(tmp.Fecha.dt.to_period("M").astype(str)).Ingresos.sum().sort_index()
        if len(monthly)>=2:
            fig,ax=plt.subplots(figsize=(6.6,3.2));monthly.plot(kind="line",marker="o",ax=ax)
            ax.set_title("Evolución mensual de ingresos");ax.set_xlabel("Periodo");ax.set_ylabel("Ingresos");ax.grid(axis="y",alpha=.25);fig.tight_layout()
            b=io.BytesIO();fig.savefig(b,format="png",dpi=150);plt.close(fig);b.seek(0)
            first=float(monthly.iloc[0]);last=float(monthly.iloc[-1]);var=(last/first-1)*100 if first else None
            interp=f"Los ingresos agregados por mes muestran una variación del {var:.2f}% entre el primer y último periodo." if var is not None else "Se muestra la serie mensual; no se calcula variación porque el primer periodo es cero."
            charts.append((b,interp))
    numeric=df.select_dtypes(include="number")
    for col in list(numeric.columns)[:2]:
        s=pd.to_numeric(numeric[col],errors="coerce").dropna()
        if len(s)>1 and len(charts)<3:
            fig,ax=plt.subplots(figsize=(6.6,3.2));ax.hist(s,bins=min(14,max(5,int(s.nunique()))),edgecolor="white")
            ax.set_title(f"Distribución de {col}");ax.set_xlabel(col);ax.set_ylabel("Frecuencia");ax.grid(axis="y",alpha=.2);fig.tight_layout()
            b=io.BytesIO();fig.savefig(b,format="png",dpi=150);plt.close(fig);b.seek(0)
            charts.append((b,f"La distribución de «{col}» presenta valores entre {_val(s.min())} y {_val(s.max())}; gráfico descriptivo, no inferencial."))
    cats=[col for col in df.columns if (pd.api.types.is_object_dtype(df[col]) or isinstance(df[col].dtype,pd.CategoricalDtype)) and 1<df[col].nunique(dropna=True)<=12]
    if cats and len(charts)<3:
        col=cats[0];counts=df[col].fillna("Sin dato").astype(str).value_counts().head(8)
        fig,ax=plt.subplots(figsize=(6.6,3.2));counts.sort_values().plot(kind="barh",ax=ax)
        ax.set_title(f"Registros por {col}");ax.set_xlabel("Cantidad de registros");fig.tight_layout()
        b=io.BytesIO();fig.savefig(b,format="png",dpi=150);plt.close(fig);b.seek(0)
        charts.append((b,f"Se comparan las categorías de «{col}» por frecuencia de registros; esto no representa ventas salvo que la métrica lo indique."))
    return charts[:3]

def generate_word_report(df,name,company,sector,period,k,validation=None,ai_analysis=None):
    if not isinstance(df,pd.DataFrame) or df.empty: raise ValueError("No hay registros para generar el informe.")
    doc=Document();sec=doc.sections[0]
    sec.top_margin=Inches(.62);sec.bottom_margin=Inches(.62);sec.left_margin=Inches(.72);sec.right_margin=Inches(.72)
    normal=doc.styles["Normal"];normal.font.name="Aptos";normal.font.size=Pt(9);normal.font.color.rgb=RGBColor(45,55,72)
    normal.paragraph_format.space_after=Pt(4)
    for style_name,size,color in [("Title",25,16),("Heading 1",15,16),("Heading 2",11,37)]:
        st=doc.styles[style_name];st.font.name="Aptos Display";st.font.size=Pt(size);st.font.bold=True;st.font.color.rgb=RGBColor(16,36,58) if color==16 else RGBColor(37,99,235)
        st.paragraph_format.space_before=Pt(8);st.paragraph_format.space_after=Pt(4)
    # Encabezado y pie para identidad y paginación del documento.
    header=sec.header.paragraphs[0];header.text="BUSINESS CHALLENGE AI  |  ANALÍTICA EMPRESARIAL";header.alignment=2
    for run in header.runs:run.font.size=Pt(8);run.font.bold=True;run.font.color.rgb=RGBColor(37,99,235)
    footer=sec.footer.paragraphs[0];footer.alignment=1
    run=footer.add_run(f"Informe ejecutivo · {company}  |  Página ");run.font.size=Pt(8);run.font.color.rgb=RGBColor(100,116,139)
    fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),"PAGE");footer._p.append(fld)
    insights=_insights(df,k);kpis=_kpi_rows(k);recs=_recommendations(df,k);charts=_charts(df)
    # Portada compacta con franja de marca.
    band=doc.add_table(rows=1,cols=1);band.autofit=False;band.columns[0].width=Inches(6.9)
    cell=band.cell(0,0);cell.text="BUSINESS CHALLENGE AI\nINFORME EJECUTIVO EMPRESARIAL"
    cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    tcPr=cell._tc.get_or_add_tcPr();shd=OxmlElement("w:shd");shd.set(qn("w:fill"),NAVY);tcPr.append(shd)
    for p in cell.paragraphs:
        p.alignment=1
        for run in p.runs:run.font.bold=True;run.font.size=Pt(20 if "BUSINESS" in run.text else 15);run.font.color.rgb=RGBColor(255,255,255)
    doc.add_paragraph()
    for label,value in [("Empresa",company),("Sector",sector),("Periodo analizado",period),("Archivo fuente",name),("Elaboración",datetime.now().strftime("%d/%m/%Y · %H:%M")),("Cobertura",f"{len(df):,} registros · {len(df.columns)} variables")]:
        p=doc.add_paragraph();p.paragraph_format.space_after=Pt(2)
        a=p.add_run(label+"  ");a.bold=True;a.font.color.rgb=RGBColor(37,99,235);p.add_run(str(value))
    doc.add_paragraph("Este documento resume resultados calculados a partir de la fuente proporcionada. Los indicadores no disponibles se omiten; los hallazgos son descriptivos y no atribuyen causalidad.")
    doc.add_heading("1. Resumen ejecutivo",1)
    kpi_names=[f"{n}: {_val(v)}{(' '+u) if u else ''}" for n,v,u,m in kpis[:3]]
    summary=(f"Se analizaron {len(df):,} registros y {len(df.columns)} variables para {company}. "
             +( "Los principales indicadores calculados son "+ "; ".join(kpi_names)+". " if kpi_names else "No se identificaron KPI estándar con las columnas reconocidas. ")
             +"La lectura se limita a los campos disponibles; no se completaron valores ausentes ni se estimaron indicadores faltantes.")
    doc.add_paragraph(summary)
    # Tarjetas KPI compactas con valores reales detectados.
    if kpis:
        tile=doc.add_table(rows=2,cols=min(4,len(kpis)));tile.autofit=True
        for idx,(label,value,unit,method) in enumerate(kpis[:4]):
            tile.cell(0,idx).text=label.upper()
            tile.cell(1,idx).text=f"{_val(value)}{(' '+unit) if unit else ''}"
            for rowi in (0,1):
                tcPr=tile.cell(rowi,idx)._tc.get_or_add_tcPr();shd=OxmlElement("w:shd");shd.set(qn("w:fill"),PALE if rowi==0 else "F8FAFC");tcPr.append(shd)
                for p in tile.cell(rowi,idx).paragraphs:
                    p.alignment=1
                    for run in p.runs:run.font.bold=(rowi==1);run.font.size=Pt(8 if rowi==0 else 11);run.font.color.rgb=RGBColor(37,99,235) if rowi==0 else RGBColor(16,36,58)
    doc.add_heading("2. Indicadores principales",1)
    t=doc.add_table(rows=1,cols=3);t.style="Light Shading Accent 1"
    for j,x in enumerate(["Indicador","Resultado","Metodología / lectura"]):t.rows[0].cells[j].text=x
    for n,v,u,m in kpis[:7]:
        cells=t.add_row().cells;cells[0].text=n;cells[1].text=f"{_val(v)}{(' '+u) if u else ''}";cells[2].text=m
    doc.add_heading("3. Análisis de resultados",1)
    for insight in insights[:4]:doc.add_paragraph(insight,style="List Bullet")
    if charts:
        for idx,(chart,interp) in enumerate(charts,1):
            p=doc.add_paragraph();p.alignment=1;p.add_run().add_picture(chart,width=Inches(5.8))
            cap=doc.add_paragraph();cap.alignment=1;cap.paragraph_format.space_after=Pt(5)
            r=cap.add_run(f"Gráfico {idx}. {interp}");r.italic=True;r.font.size=Pt(8);r.font.color.rgb=RGBColor(71,85,105)
    else:
        doc.add_paragraph("No fue posible construir gráficos con las variables disponibles; se requieren valores numéricos o categorías comparables.")
    doc.add_heading("4. Conclusiones",1)
    conclusions=[]
    if k.get("margin_pct") is not None:
        conclusions.append(f"El margen calculado es {_val(k['margin_pct'])}%; su lectura debe contrastarse con la estructura de costos y el sector.")
    if k.get("growth_pct") is not None:
        conclusions.append(f"La variación calculada de ingresos es {_val(k['growth_pct'])}%; corresponde al periodo de comparación reconocido en la fuente.")
    if k.get("satisfaction_mean") is not None:
        conclusions.append(f"La satisfacción promedio observada es {_val(k['satisfaction_mean'])}; interpretar según la escala utilizada.")
    if int(df.isna().sum().sum())>0:conclusions.append(f"La fuente presenta {int(df.isna().sum().sum()):,} celdas vacías, que pueden limitar ciertos cálculos.")
    if int(df.duplicated().sum())>0:conclusions.append(f"Se observan {int(df.duplicated().sum()):,} filas idénticas; validar antes de consolidar métricas.")
    if not conclusions:conclusions=insights[:3]
    if not conclusions:conclusions=["La información disponible es descriptiva; no hay suficientes variables reconocidas para conclusiones empresariales específicas."]
    for item in conclusions[:4]:doc.add_paragraph(item,style="List Bullet")
    doc.add_heading("5. Recomendaciones",1)
    for action,priority,benefit in recs[:4]:
        p=doc.add_paragraph(style="List Bullet");r=p.add_run(f"{action} ");r.bold=True
        r=p.add_run(f"Prioridad {priority} · Beneficio esperado: {benefit}.");r.font.color.rgb=RGBColor(37,99,235)
    doc.add_heading("6. Plan de acción",1)
    t=doc.add_table(rows=1,cols=5);t.style="Light Shading Accent 1"
    for j,x in enumerate(["Acción","Responsable sugerido","Prioridad","Plazo","KPI seguimiento"]):t.rows[0].cells[j].text=x
    owners=["Área responsable / Analítica","Finanzas / Control de gestión","Líder de área"]
    for i,(action,priority,benefit) in enumerate(recs[:4]):
        cells=t.add_row().cells
        vals=[action,owners[i%len(owners)],priority,"30 días" if priority=="Alta" else "60 días", "KPI fuente asociado; comparar con línea base"]
        for j,x in enumerate(vals):cells[j].text=x
    doc.add_heading("7. Matriz FODA y decisiones estratégicas",1)
    doc.add_paragraph("La matriz se basa en los indicadores y patrones de la fuente. Las oportunidades y amenazas externas no presentes en el archivo se señalan como hipótesis por validar.")
    swot=_swot_matrix(df,k)
    foda=doc.add_table(rows=2,cols=2);foda.style="Table Grid"
    quadrants=[("FORTALEZAS",swot["Fortalezas"],"E2F0D9"),("OPORTUNIDADES",swot["Oportunidades"],"DDEBF7"),("DEBILIDADES",swot["Debilidades"],"FCE4D6"),("AMENAZAS",swot["Amenazas"],"FFF2CC")]
    for idx,(title,items,color) in enumerate(quadrants):
        cell=foda.cell(idx//2,idx%2);cell.text=title
        tcPr=cell._tc.get_or_add_tcPr();shd=OxmlElement("w:shd");shd.set(qn("w:fill"),color);tcPr.append(shd)
        for item in items:
            p=cell.add_paragraph(style="List Bullet");p.add_run(item)
    doc.add_heading("Decisiones derivadas de la matriz",2)
    doc.add_paragraph("Evaluar las siguientes decisiones según la evidencia, prioridades y contexto de la organización:")
    decisions=_decision_guidance(df,k)
    dt=doc.add_table(rows=1,cols=3);dt.style="Light Shading Accent 1"
    for j,label in enumerate(["Evidencia del archivo","Decisión sugerida para evaluar","Prioridad"]):dt.rows[0].cells[j].text=label
    for evidence,decision,priority in decisions:
        cells=dt.add_row().cells;cells[0].text=evidence;cells[1].text=decision;cells[2].text=priority
    # Ajuste tipográfico compacto y contraste de encabezados de tablas.
    for table in doc.tables:
        for rowi,row in enumerate(table.rows):
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.space_after=Pt(2)
                    for run in p.runs:run.font.name="Aptos";run.font.size=Pt(8)
                if rowi==0 and table is not band:
                    tcPr=cell._tc.get_or_add_tcPr();shd=OxmlElement("w:shd");shd.set(qn("w:fill"),BLUE);tcPr.append(shd)
                    for p in cell.paragraphs:
                        for run in p.runs:run.font.bold=True;run.font.color.rgb=RGBColor(255,255,255)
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
        chart.add_data(Reference(dash,min_col=2,min_row=8,max_row=8+min(len(kpis),8)),titles_from_data=True)
        chart.set_categories(Reference(dash,min_col=1,min_row=9,max_row=8+min(len(kpis),8)));chart.height=8;chart.width=15;dash.add_chart(chart,"D2")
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
    swotws=wb.create_sheet("Matriz FODA");swotws.append(["Cuadrante FODA","Factor / hallazgo","Base o nota"])
    swot=_swot_matrix(df,k)
    notes={"Fortalezas":"Factor interno respaldado por indicador","Debilidades":"Factor interno respaldado por indicador o calidad de datos","Oportunidades":"Posibilidad inferida; validar","Amenazas":"Riesgo externo hipotético; validar"}
    for quadrant,items in swot.items():
        for item in items:swotws.append([quadrant,item,notes[quadrant]])
    swotws.freeze_panes="A2";swotws.auto_filter.ref=swotws.dimensions
    for col,width in {"A":22,"B":82,"C":65}.items():swotws.column_dimensions[col].width=width
    decisionws=wb.create_sheet("Decisiones sugeridas");decisionws.append(["Evidencia calculada / hallazgo","Decisión que la empresa puede evaluar","Prioridad"])
    for evidence,decision,priority in _decision_guidance(df,k):decisionws.append([evidence,decision,priority])
    decisionws.freeze_panes="A2";decisionws.auto_filter.ref=decisionws.dimensions
    for col,width in {"A":58,"B":78,"C":16}.items():decisionws.column_dimensions[col].width=width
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
    for ws in [ind,cr,plan,decisionws,swotws]:
        for cell in ws[1]:cell.font=Font(bold=True,color="FFFFFF");cell.fill=PatternFill("solid",fgColor=BLUE)
    for cell in dataws[1]:cell.font=Font(bold=True,color="FFFFFF");cell.fill=PatternFill("solid",fgColor=NAVY)
    out=io.BytesIO();wb.save(out);data=out.getvalue()
    if not data.startswith(b"PK"):raise RuntimeError("La salida XLSX no tiene una firma válida.")
    return data
