import io
from datetime import datetime
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Inches, Pt, RGBColor
from modules.kpi_engine import calculate_kpis, find_column, ALIASES, missing_requirements
from modules.data_validation import validate_data
from modules.quiz_engine import QUESTIONS, evaluate
from modules.ai_engine import generate_consultation
from modules.sample_data import generate_demo

st.set_page_config(page_title="BUSINESS CHALLENGE AI",page_icon="📊",layout="wide")
st.markdown("""<style>
.stApp{background:#F4F7FB;color:#10243A}.block-container{padding-top:1.4rem}
[data-testid="stMetric"]{background:#fff;border:1px solid #e2e8f0;padding:14px;border-radius:12px}
h1,h2,h3{color:#10243A}.stTabs [data-baseweb="tab"]{font-weight:600}
</style>""",unsafe_allow_html=True)

def cop(v): return "No disponible" if v is None else f"COP {v:,.0f}"
def pct(v): return "No disponible" if v is None else f"{v:.2f}%"
def fmt(v): return "No disponible" if v is None else f"{v:,.2f}"

def report_doc(df,name,company,sector,period,k,validation,ai_analysis=None):
 doc=Document(); sec=doc.sections[0]; sec.orientation=WD_ORIENT.LANDSCAPE; sec.page_width=Inches(11); sec.page_height=Inches(8.5); sec.top_margin=Inches(.4);sec.bottom_margin=Inches(.4);sec.left_margin=Inches(.4);sec.right_margin=Inches(.4)
 style=doc.styles["Normal"];style.font.name="Calibri";style.font.size=Pt(9);style.font.color.rgb=RGBColor(45,55,72)
 title=doc.add_heading("BUSINESS CHALLENGE AI",0);title.style.font.color.rgb=RGBColor(16,36,58)
 doc.add_heading("Informe de inteligencia empresarial y apoyo a decisiones",1)
 for line in [f"Empresa: {company}",f"Sector: {sector}",f"Periodo: {period}",f"Archivo fuente: {name}",f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}",f"Registros: {len(df):,} | Variables: {len(df.columns)}"]:
  doc.add_paragraph(line)
 doc.add_heading("1. Resumen ejecutivo",1)
 metrics=[("Ingresos",cop(k["revenue"])),("Costos identificados",cop(k["cost"])),("Utilidad calculada/identificada",cop(k["profit"])),("Margen sobre ingresos",pct(k["margin_pct"])),("Clientes únicos",fmt(k["customers"])),("Ticket promedio",cop(k["avg_ticket"])),("Crecimiento periodo vs periodo",pct(k["growth_pct"])),("Satisfacción promedio",fmt(k["satisfaction_mean"])),("Flujo de caja",cop(k["cashflow"])),("Razón deuda/activos",pct(k["debt_ratio_pct"])),("CAC (proxy gasto marketing/clientes)",cop(k["cac"])),("Punto equilibrio estimado",cop(k["break_even"]))]
 t=doc.add_table(rows=1,cols=2);t.style="Light Shading Accent 1";t.rows[0].cells[0].text="Indicador";t.rows[0].cells[1].text="Valor"
 for label,value in metrics:
  cells=t.add_row().cells;cells[0].text=label;cells[1].text=value
 doc.add_heading("2. Descripción y metodología",1)
 doc.add_paragraph("Los indicadores se calculan mediante reglas deterministas en Python, usando las columnas identificadas por alias. No se sustituyen datos ausentes por cero en las métricas; los indicadores que no cuentan con campos suficientes se presentan como no disponibles. Crecimiento compara los dos últimos periodos mensuales completos identificables en el archivo.")
 doc.add_paragraph("Variables detectadas: "+(", ".join(f"{key}: {value}" for key,value in k["columns"].items()) or "No se detectaron columnas con alias reconocidos."))
 doc.add_heading("3. Diagnóstico por áreas",1)
 groups={"Finanzas":["revenue","cost","profit","margin_pct","cashflow","break_even","debt_ratio_pct"],"Comercial":["customers","avg_ticket","units","growth_pct","conversion_pct"],"Marketing":["marketing_cost","cac"],"Experiencia cliente":["satisfaction_mean"],"Talento humano":["employees_avg","turnover_pct","absenteeism_pct","productivity_per_employee","performance_mean"],"Datos y operación":["records","variables","missing_cells","duplicate_rows"]}
 for group,keys in groups.items():
  doc.add_heading(group,2)
  available=[(key,k.get(key)) for key in keys if k.get(key) is not None]
  if available:
   for key,val in available:doc.add_paragraph(f"{key}: {val:,.2f}" if isinstance(val,(int,float)) else f"{key}: {val}",style="List Bullet")
  else:doc.add_paragraph("No hay campos suficientes para calcular indicadores en esta área.")
 doc.add_heading("4. Alertas de calidad de datos",1)
 if validation:
  for item in validation:doc.add_paragraph(item,style="List Bullet")
 else:doc.add_paragraph("No se encontraron alertas en las validaciones básicas.")
 doc.add_heading("5. Recomendaciones y decisión",1)
 if k.get("margin_pct") is not None and k["margin_pct"]<25:
  decision="Priorizar un análisis de estructura de costos y rentabilidad segmentada antes de promover crecimiento."
  actions=["Desglosar ingresos, costos y contribución por producto, canal, región y periodo, según columnas disponibles.","Validar costos unitarios, desperdicio y condiciones de proveedores; seleccionar los rubros cuantitativamente más relevantes.","Evitar descuentos amplios sin medir margen incremental; realizar prueba controlada con umbrales de éxito y salida."]
 elif k.get("satisfaction_mean") is not None and k["satisfaction_mean"]<3.5:
  decision="Priorizar la mejora de la experiencia y realizar análisis de causas de satisfacción baja."
  actions=["Cruzar satisfacción con incidencias, servicio, canal o producto si la base contiene esas variables.","Clasificar causas frecuentes, asignar responsables y probar acciones correctivas.","Revisar tendencia del indicador en un periodo comparable y no solo promedio general."]
 elif k.get("growth_pct") is not None and k["growth_pct"]<0:
  decision="Investigar la caída de ingresos periodo a periodo y focalizar acciones en los segmentos con mayor contribución a la variación."
  actions=["Comparar ingresos por categoría, canal, región y periodo si existen campos.","Validar que los periodos sean comparables y estén completos.","Priorizar un piloto comercial u operativo con meta cuantificada basada en el baseline."]
 elif k.get("margin_pct") is not None:
  decision="Promover crecimiento selectivo protegiendo margen, y validar oportunidades por segmentos antes de ampliar recursos."
  actions=["Identificar los productos/canales con mayor contribución si la información de segmentación existe.","Definir un piloto y medir ventas, utilidad y margen frente a línea base.","Revisar resultados por periodo antes de escalar presupuesto."]
 else:
  decision="Completar la información financiera y temporal requerida antes de recomendar una decisión de inversión o crecimiento."
  actions=["Asegurar que el dataset incluya ingresos y costos/utilidad con unidad y periodo definidos.","Documentar empresa, sector, periodo, origen y definiciones de variables.","Con la información adicional, calcular indicadores y revisar diagnóstico."]
 doc.add_paragraph("DECISIÓN GERENCIAL SUGERIDA: "+decision)
 for i,a in enumerate(actions,1):doc.add_paragraph(f"Prioridad {i}: {a}",style="List Number")
 doc.add_heading("6. Estadística descriptiva",1)
 num=df.select_dtypes(include="number")
 if not num.empty:
  desc=num.describe().transpose().round(3).reset_index()
  table=doc.add_table(rows=1,cols=len(desc.columns));table.style="Light Shading Accent 1"
  for j,col in enumerate(desc.columns):table.rows[0].cells[j].text=str(col)
  for _,row in desc.iterrows():
   cells=table.add_row().cells
   for j,val in enumerate(row):cells[j].text=str(val)
 else:doc.add_paragraph("No se encontraron columnas numéricas.")
 doc.add_heading("7. Gráficos del archivo",1)
 numeric_cols=list(num.columns)[:4]
 for col in numeric_cols:
  series=num[col].dropna()
  if series.empty:continue
  fig,ax=plt.subplots(figsize=(6.4,3.2));ax.hist(series,bins=16,edgecolor="white");ax.set_title(f"Distribución: {col}");ax.set_xlabel(str(col));ax.set_ylabel("Frecuencia");fig.tight_layout()
  img=io.BytesIO();fig.savefig(img,format="png",dpi=130);plt.close(fig);img.seek(0);doc.add_picture(img,width=Inches(5.8))
 cat=[c for c in df.columns if df[c].dtype=="object" and df[c].nunique()<=20]
 for col in cat[:3]:
  counts=df[col].astype(str).value_counts().head(12)
  fig,ax=plt.subplots(figsize=(6.4,3.2));counts.sort_values().plot(kind="barh",ax=ax);ax.set_title(f"Frecuencia: {col}");ax.set_xlabel("Registros");fig.tight_layout()
  img=io.BytesIO();fig.savefig(img,format="png",dpi=130);plt.close(fig);img.seek(0);doc.add_picture(img,width=Inches(5.8))
 doc.add_heading("8. Diccionario de datos y calidad",1)
 for col in df.columns:
  doc.add_paragraph(f"{col} | Tipo: {df[col].dtype} | Nulos: {int(df[col].isna().sum())} | Únicos: {int(df[col].nunique(dropna=True))}")
 if ai_analysis:
  doc.add_heading("9. Consultoría generativa basada en evidencia",1)
  for paragraph in ai_analysis.splitlines():
   if paragraph.strip():doc.add_paragraph(paragraph.strip())
 doc.add_heading("10. Apéndice: registros fuente",1)
 doc.add_paragraph(f"Se incluyen los {len(df):,} registros completos de la fuente analizada. El cálculo de indicadores utiliza la base íntegra; no se limita a una muestra.")
 appendix=df.astype(str)
 table=doc.add_table(rows=1,cols=len(df.columns));table.style="Table Grid"
 for j,col in enumerate(df.columns):
  table.rows[0].cells[j].text=str(col)
  for run in table.rows[0].cells[j].paragraphs[0].runs:run.font.size=Pt(6)
 for _,row in appendix.iterrows():
  cells=table.add_row().cells
  for j,val in enumerate(row):
   cells[j].text=str(val)[:250]
   for paragraph in cells[j].paragraphs:
    for run in paragraph.runs:run.font.size=Pt(6)
 doc.add_paragraph("La recomendación es una orientación analítica y no una predicción causal. Validar supuestos, contexto, materialidad y metas con la dirección.")
 out=io.BytesIO();doc.save(out);return out.getvalue()


def report_excel(df,name,company,sector,period,k):
 from openpyxl import Workbook
 from openpyxl.styles import Font, PatternFill, Alignment
 from openpyxl.chart import BarChart, Reference, PieChart
 from openpyxl.utils import get_column_letter
 from openpyxl.worksheet.table import Table, TableStyleInfo
 wb=Workbook()
 ws=wb.active;ws.title="Resumen ejecutivo"
 ws.append(["BUSINESS CHALLENGE AI · INFORME EMPRESARIAL"])
 ws.append(["Empresa",company]);ws.append(["Sector",sector]);ws.append(["Periodo",period]);ws.append(["Fuente",name]);ws.append(["Registros analizados",len(df)]);ws.append(["Variables",len(df.columns)])
 ws.append([]);ws.append(["Indicador","Resultado"])
 metrics=[("Ingresos",k.get("revenue")),("Costos",k.get("cost")),("Utilidad",k.get("profit")),("Margen (%)",k.get("margin_pct")),("Clientes",k.get("customers")),("Ticket promedio",k.get("avg_ticket")),("Crecimiento (%)",k.get("growth_pct")),("Satisfacción promedio",k.get("satisfaction_mean"))]
 for label,value in metrics:ws.append([label,value if value is not None else "No disponible"])
 ws.freeze_panes="A9";ws.column_dimensions["A"].width=32;ws.column_dimensions["B"].width=28
 for cell in ws[1]:
  cell.font=Font(bold=True,size=16,color="FFFFFF");cell.fill=PatternFill("solid",fgColor="10243A")
 for cell in ws[8]:
  cell.font=Font(bold=True,color="FFFFFF");cell.fill=PatternFill("solid",fgColor="2563EB")
 chart=BarChart();chart.type="bar";chart.style=10;chart.title="Indicadores financieros (COP)";chart.y_axis.title="Indicador";chart.x_axis.title="Valor"
 data=Reference(ws,min_col=2,min_row=9,max_row=12);cats=Reference(ws,min_col=1,min_row=9,max_row=12);chart.add_data(data,titles_from_data=False);chart.set_categories(cats);chart.height=8;chart.width=16;ws.add_chart(chart,"D2")
 num=df.select_dtypes(include="number")
 desc=num.describe().transpose().round(3).reset_index() if not num.empty else pd.DataFrame(columns=["Variable"])
 sd=wb.create_sheet("Estadística descriptiva")
 for row in [desc.columns.tolist()]+desc.values.tolist():sd.append([str(x) for x in row])
 sd.freeze_panes="A2";sd.auto_filter.ref=sd.dimensions
 dataws=wb.create_sheet("Base completa")
 for row in [df.columns.tolist()]+df.astype(object).where(pd.notna(df),None).values.tolist():dataws.append(row)
 dataws.freeze_panes="A2";dataws.auto_filter.ref=dataws.dimensions
 for idx,col in enumerate(df.columns,1):
  dataws.column_dimensions[get_column_letter(idx)].width=min(max(len(str(col))+3,12),28)
 if len(df.columns)<=50 and len(df)>0:
  tab=Table(displayName="BaseEmpresarial",ref=dataws.dimensions);tab.tableStyleInfo=TableStyleInfo(name="TableStyleMedium2",showRowStripes=True,showColumnStripes=False);dataws.add_table(tab)
 catcols=[col for col in df.columns if df[col].dtype=="object" and 1<df[col].nunique(dropna=True)<=15]
 if catcols:
  ccol=catcols[0];counts=df[ccol].fillna("Sin dato").astype(str).value_counts().head(12)
  cws=wb.create_sheet("Segmentación")
  cws.append(["Categoría", "Cantidad", "Campo analizado: "+str(ccol)])
  for label,count in counts.items():cws.append([label,int(count)])
  pie=PieChart();pie.title="Distribución por "+str(ccol);pie.add_data(Reference(cws,min_col=2,min_row=1,max_row=cws.max_row),titles_from_data=True);pie.set_categories(Reference(cws,min_col=1,min_row=2,max_row=cws.max_row));pie.height=9;pie.width=15;cws.add_chart(pie,"E2")
  cws.column_dimensions["A"].width=30;cws.column_dimensions["B"].width=18
 for sheet in wb.worksheets:
  sheet.sheet_view.showGridLines=False
  for row in sheet.iter_rows():
   for cell in row:cell.alignment=Alignment(vertical="center")
 out=io.BytesIO();wb.save(out);return out.getvalue()

st.title("📊 BUSINESS CHALLENGE AI")
st.caption("Inteligencia empresarial · Diagnóstico basado en datos · Simulación gerencial · Competencias")
with st.sidebar:
 st.header("Configuración de análisis")
 company=st.text_input("Empresa / alias", "Empresa analizada")
 sector=st.selectbox("Sector económico",["No especificado","Comercio","Servicios","Manufactura","Turismo y hotelería","Educación","Salud","Tecnología","Otro"])
 period=st.text_input("Periodo analizado","Detectar desde archivo / no especificado")
 uploaded=st.file_uploader("Carga Excel (.xlsx) o CSV",type=["xlsx","csv"])
 demo_selected=st.checkbox("Generar base empresarial sintética",value=False)
 demo_rows=st.select_slider("Número de registros de demostración",options=[100,250,500,1000],value=1000,disabled=not demo_selected)
 st.caption("Utiliza datos autorizados y anonimizados. No cargues información personal sensible.")
if uploaded or demo_selected:
 try:
  if uploaded:
   source_name=uploaded.name
   df=pd.read_csv(uploaded,encoding="utf-8-sig") if uploaded.name.lower().endswith(".csv") else pd.read_excel(uploaded)
  else:
   source_name=f"BASE SINTÉTICA DE DEMOSTRACIÓN · {sector} · {demo_rows:,} registros"
   df=generate_demo(sector,rows=demo_rows)
   st.warning("Esta base es sintética; no representa respuestas ni registros reales.")
  st.success(f"Fuente activa: {source_name} | {len(df):,} filas × {len(df.columns)} columnas")
  k=calculate_kpis(df);issues=validate_data(df)
  if period=="Detectar desde archivo / no especificado":
   dcol=find_column(df,"date")
   if dcol:
    dates=pd.to_datetime(df[dcol],errors="coerce").dropna()
    if not dates.empty:period=f"{dates.min():%d/%m/%Y} a {dates.max():%d/%m/%Y}"
  tabs=st.tabs(["Dashboard ejecutivo","Gestión de datos","Diagnóstico","Simulador","Informe gerencial","Trivia y competencias","Consultor IA"])
  with tabs[0]:
   st.subheader(f"Dashboard · {company} · {sector} · {period}")
   metric_specs=[("Ingresos",cop(k["revenue"])),("Costos",cop(k["cost"])),("Utilidad",cop(k["profit"])),("Margen",pct(k["margin_pct"])),("Clientes",fmt(k["customers"])),("Crecimiento",pct(k["growth_pct"])),("Ticket promedio",cop(k["avg_ticket"])),("Satisfacción",fmt(k["satisfaction_mean"]))]
   rows=[st.columns(4),st.columns(4)]
   for i,(label,value) in enumerate(metric_specs):rows[i//4][i%4].metric(label,value)
   alerts=[]
   if k["margin_pct"] is not None and k["margin_pct"]<25:alerts.append("Margen calculado bajo el umbral orientativo de 25%: analizar estructura de costos.")
   if k["satisfaction_mean"] is not None and k["satisfaction_mean"]<3.5:alerts.append("Satisfacción promedio bajo 3.5: investigar causas en clientes.")
   if k["growth_pct"] is not None and k["growth_pct"]<0:alerts.append("Ingresos disminuyeron frente al periodo mensual anterior comparable.")
   if issues:alerts.append(f"Calidad de datos: {len(issues)} alerta(s).")
   if alerts:
    for alert in alerts:st.warning(alert)
   else:st.info("No se activaron alertas de los umbrales orientativos disponibles. Esto no equivale a certificar que el negocio esté sin riesgos.")
   st.subheader("Evolución y distribución")
   datecol=find_column(df,"date");salescol=find_column(df,"revenue")
   if datecol and salescol:
    chart=pd.DataFrame({"period":pd.to_datetime(df[datecol],errors="coerce"),"revenue":pd.to_numeric(df[salescol],errors="coerce")}).dropna()
    if not chart.empty:st.line_chart(chart.groupby(chart.period.dt.to_period("M").astype(str)).revenue.sum())
   else:st.caption("No hay columnas fecha e ingresos reconocibles para una serie temporal.")
   num=df.select_dtypes(include="number")
   if not num.empty:st.bar_chart(num.sum(numeric_only=True).head(8))
   st.markdown("**Resumen ejecutivo calculado:** "+(f"El archivo presenta ingresos de {cop(k['revenue'])}, utilidad {cop(k['profit'])} y margen {pct(k['margin_pct'])}." if k["revenue"] is not None else "No se detectaron ingresos con alias compatibles; revise las variables en Gestión de datos."))
  with tabs[1]:
   st.subheader("Calidad, variables y fuente de datos")
   st.dataframe(df.head(30),use_container_width=True)
   st.write(f"Dimensión: {df.shape}; duplicados completos: {k['duplicate_rows']}; celdas vacías: {k['missing_cells']}.")
   st.write(pd.DataFrame({"Variable":df.columns.astype(str),"Tipo":df.dtypes.astype(str),"Nulos":df.isna().sum().values,"Únicos":df.nunique(dropna=True).values}))
   if issues:
    for issue in issues:st.warning(issue)
   else:st.success("Validaciones básicas superadas.")
   st.download_button("Descargar base procesada (CSV)",df.to_csv(index=False).encode("utf-8-sig"),"base_procesada.csv","text/csv")
   excel=io.BytesIO()
   with pd.ExcelWriter(excel,engine="openpyxl") as writer:df.to_excel(writer,index=False,sheet_name="Datos procesados")
   st.download_button("Descargar base completa (Excel)",excel.getvalue(),"base_procesada.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
   st.subheader("Indicadores y variables reconocidas")
   st.json(k["columns"])
  with tabs[2]:
   st.subheader("Diagnóstico por áreas · solo métricas con campos disponibles")
   areas={"Finanzas":["revenue","cost","profit","margin_pct","cashflow","break_even","debt_ratio_pct"],"Comercial":["customers","avg_ticket","units","growth_pct","conversion_pct"],"Marketing":["marketing_cost","cac"],"Operaciones":["units","cost"],"Talento humano":["employees_avg","absenteeism_pct","turnover_pct","productivity_per_employee","performance_mean"],"Experiencia cliente":["satisfaction_mean"]}
   for area,keys in areas.items():
    with st.expander(area,expanded=(area=="Finanzas")):
     available=[key for key in keys if k.get(key) is not None]
     if available:
      st.write({key:k[key] for key in available})
     else:
      st.info("No se calculan indicadores en esta área: faltan variables requeridas. Consulte la lista de campos que serían necesarios.")
   st.subheader("Resultados comerciales por segmento (cuando los campos existen)")
   for segment in ["product","seller","region","channel"]:
    segment_data=k.get(f"sales_by_{segment}")
    if segment_data:
     st.write(f"Ventas agregadas por {segment}:")
     st.dataframe(pd.DataFrame(list(segment_data.items()),columns=["Segmento","Ventas"]),use_container_width=True)
    else:
     st.caption(f"No se calcula ventas por {segment}: falta una columna de segmento reconocible o ventas.")
   missing=missing_requirements(df)
   st.subheader("Información adicional necesaria")
   if missing:
    for metric,fields in missing.items():st.write(f"**{metric}:** requiere {', '.join(fields)}.")
   else:st.success("Las variables identificadas cubren las reglas de disponibilidad revisadas.")
  with tabs[3]:
   st.subheader("Simulador de escenarios financieros (supuestos explícitos)")
   if k["revenue"] is not None and k["cost"] is not None:
    base_revenue=k["revenue"];base_cost=k["cost"];base_profit=base_revenue-base_cost
    st.write(f"Base: ingresos {cop(base_revenue)} · costos {cop(base_cost)} · resultado simple ingresos-costos {cop(base_profit)}.")
    c1,c2,c3=st.columns(3)
    price_change=c1.slider("Cambio precio (%)",-20,20,0)
    volume_change=c2.slider("Cambio volumen (%)",-50,50,0)
    cost_change=c3.slider("Cambio costos (%)",-30,50,0)
    revenue_proj=base_revenue*(1+price_change/100)*(1+volume_change/100)
    cost_proj=base_cost*(1+cost_change/100)*(1+volume_change/100)
    profit_proj=revenue_proj-cost_proj
    margin_proj=profit_proj/revenue_proj*100 if revenue_proj else None
    c4,c5,c6=st.columns(3);c4.metric("Ingresos proyectados",cop(revenue_proj));c5.metric("Resultado proyectado",cop(profit_proj));c6.metric("Margen proyectado",pct(margin_proj),delta=(margin_proj-k["margin_pct"]) if k["margin_pct"] is not None and margin_proj is not None else None)
    st.caption("Modelo simplificado: precio y volumen modifican ingresos; costos cambian con el volumen y el supuesto porcentual. No es pronóstico de demanda.")
   else:st.info("Para simular, la base necesita columnas reconocibles de ingresos y costos totales. No se inventa una línea base.")
  with tabs[4]:
   st.subheader("Informe gerencial descargable en Word")
   st.write("Genera un documento estructurado con resumen ejecutivo, indicadores, análisis por áreas, decisión recomendada, acciones priorizadas, estadísticas, gráficos y apéndice con los registros fuente.")
   report_key="generated_word_report"
   if st.button("📝 Generar informe Word completo",type="primary",key="build_word_report"):
    with st.spinner(f"Construyendo informe con {len(df):,} registros y gráficos. Esto puede tardar un momento…"):
     try:
      word=report_doc(df,source_name,company,sector,period,k,issues,st.session_state.get("ai_consultation"))
      st.session_state[report_key]=word
      st.session_state["generated_word_filename"]="Informe_BUSINESS_CHALLENGE_AI.docx"
      st.success("Informe Word generado correctamente. Ya puedes descargarlo.")
     except Exception as report_exc:
      st.session_state.pop(report_key,None)
      st.error("No se pudo generar el documento Word.")
      st.exception(report_exc)
   if st.session_state.get(report_key):
    st.download_button("⬇️ Descargar informe gerencial Word (.docx)",data=st.session_state[report_key],file_name=st.session_state.get("generated_word_filename","Informe_BUSINESS_CHALLENGE_AI.docx"),mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",type="primary",key="download_word_report")
   st.divider()
   st.subheader("Informe analítico en Excel con gráficos editables")
   st.caption("Incluye resumen ejecutivo con gráfico financiero, estadística descriptiva, segmentación gráfica y la base completa en una hoja.")
   excel_key="generated_excel_report"
   if st.button("📊 Generar informe Excel completo",key="build_excel_report"):
    with st.spinner("Construyendo libro Excel, gráficos y base íntegra…"):
     try:
      xlsx=report_excel(df,source_name,company,sector,period,k)
      st.session_state[excel_key]=xlsx
      st.success("Libro Excel generado correctamente.")
     except Exception as excel_exc:
      st.session_state.pop(excel_key,None)
      st.error("No se pudo generar el informe Excel.")
      st.exception(excel_exc)
   if st.session_state.get(excel_key):
    st.download_button("⬇️ Descargar informe analítico Excel (.xlsx)",data=st.session_state[excel_key],file_name="Informe_BUSINESS_CHALLENGE_AI.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary",key="download_excel_report")

  with tabs[5]:
   st.subheader("Trivia empresarial y perfil de competencias")
   participant=st.text_input("Nombre del participante",key="participant_name")
   with st.form("quiz_form"):
    answers={}
    for i,item in enumerate(QUESTIONS):
     st.markdown(f"**Caso {i+1} · {item['area']} · {item['difficulty']}**\n\n{item['q']}")
     answers[i]=st.radio(f"Selecciona una respuesta · {i+1}",item["opts"],index=None,key=f"quiz_{i}")
    submitted=st.form_submit_button("Calcular perfil y desempeño")
   if submitted:
    if any(v is None for v in answers.values()):st.error("Responde todos los casos para obtener evaluación.")
    else:
     index_answers={i:next(j for j,opt in enumerate(item["opts"]) if opt==answers[i]) for i,item in enumerate(QUESTIONS)}
     result=evaluate(index_answers)
     st.metric("Puntaje",f"{result['score']}/{result['total']} · {result['percent']}%")
     st.subheader(result["profile"]);st.info(result["description"])
     st.write("Competencias destacadas: "+(", ".join(result["strengths"]) or "Aún no identificadas"))
     st.write("Competencias a desarrollar: "+(", ".join(result["improvement_areas"]) or "Sin áreas en cero; profundizar para elevar nivel"))
     st.write("Desempeño orientativo: "+("alto" if result["percent"]>=85 else "medio" if result["percent"]>=60 else "en desarrollo"))
     st.subheader("Retroalimentación por pregunta")
     for detail,item in zip(result["details"],QUESTIONS):
      st.markdown(f"**{detail['area']} — {'Correcta' if detail['is_correct'] else 'Revisar'}**")
      st.write(detail["explanation"])
     quizdoc=Document();quizdoc.add_heading("Evaluación individual · BUSINESS CHALLENGE AI",0);quizdoc.add_paragraph(f"Participante: {participant or 'Sin nombre'}");quizdoc.add_paragraph(f"Resultado: {result['score']}/{result['total']} ({result['percent']}%)");quizdoc.add_heading(result["profile"],1);quizdoc.add_paragraph(result["description"]);quizdoc.add_paragraph("Competencias fuertes: "+", ".join(result["strengths"]));quizdoc.add_paragraph("Áreas de mejora: "+", ".join(result["improvement_areas"]))
     for detail in result["details"]:
      quizdoc.add_heading(detail["area"],2);quizdoc.add_paragraph(detail["question"]);quizdoc.add_paragraph("Correcta: "+str(detail["is_correct"]));quizdoc.add_paragraph(detail["explanation"])
     qout=io.BytesIO();quizdoc.save(qout)
     st.download_button("Descargar evaluación individual Word",qout.getvalue(),"Evaluacion_Competencias.docx","application/vnd.openxmlformats-officedocument.wordprocessingml.document")
  with tabs[6]:
   st.subheader("Consultor gerencial con IA generativa")
   st.write("El modelo interpreta los indicadores ya calculados por Python. Separa hallazgos observados de hipótesis y recomienda acciones priorizadas sin crear cifras nuevas.")
   api_key=st.secrets.get("OPENAI_API_KEY") if "OPENAI_API_KEY" in st.secrets else None
   if not api_key:
    st.warning("La integración está preparada, pero falta configurar una clave de API en Streamlit Cloud.")
    st.markdown("En Streamlit Cloud: Manage app → Settings → Secrets, agrega:")
    st.code('OPENAI_API_KEY = "tu_clave_API"',language="toml")
    st.caption("La clave debe mantenerse en Secrets, no en GitHub ni en el código fuente.")
   else:
    if st.button("Generar diagnóstico consultor IA",type="primary",key="generate_ai_consult"):
     with st.spinner("La IA está analizando los KPIs disponibles…"):
      try:
       st.session_state["ai_consultation"]=generate_consultation(k,company,sector,period,api_key=api_key)
      except Exception as ai_exc:
       st.error(f"No se pudo completar la consulta IA. Revisa API key, cuota y conexión. Detalle: {ai_exc}")
    if st.session_state.get("ai_consultation"):
     st.markdown(st.session_state["ai_consultation"])
     st.caption("Este análisis se incorpora al informe Word si descargas el informe después de generarlo.")

 except Exception as exc:
  st.error(f"No se pudo analizar el archivo. Verifique su formato y estructura. Detalle técnico: {exc}")
else:
 st.info("Carga un Excel/CSV o activa la base sintética de demostración para analizar, evaluar y descargar el informe Word.")
