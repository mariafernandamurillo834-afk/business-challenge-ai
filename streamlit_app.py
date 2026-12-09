import io
import hashlib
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
from modules.report_generator import generate_word_report as report_doc, generate_excel_report as report_excel

st.set_page_config(page_title="BUSINESS CHALLENGE AI",page_icon="📊",layout="wide")
st.markdown("""<style>
.stApp{background:#F4F7FB;color:#10243A}.block-container{padding-top:1.4rem}
[data-testid="stMetric"]{background:#fff;border:1px solid #e2e8f0;padding:14px;border-radius:12px}
h1,h2,h3{color:#10243A}.stTabs [data-baseweb="tab"]{font-weight:600}
</style>""",unsafe_allow_html=True)

def cop(v): return "No disponible" if v is None else f"COP {v:,.0f}"
def pct(v): return "No disponible" if v is None else f"{v:.2f}%"
def fmt(v): return "No disponible" if v is None else f"{v:,.2f}"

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
 def start_analysis():
  st.session_state["run_analysis"]=True
 st.button("🔎 Analizar y generar informes",type="primary",use_container_width=True,on_click=start_analysis,disabled=not (uploaded or demo_selected))
if (uploaded or demo_selected) and st.session_state.get("run_analysis",False):
 try:
  if uploaded:
   source_name=uploaded.name
   df=pd.read_csv(uploaded,encoding="utf-8-sig") if uploaded.name.lower().endswith(".csv") else pd.read_excel(uploaded)
  else:
   source_name=f"BASE SINTÉTICA DE DEMOSTRACIÓN · {sector} · {demo_rows:,} registros"
   demo_data_signature=f"{sector}|{demo_rows}"
   if st.session_state.get("demo_data_signature")!=demo_data_signature:
    st.session_state["demo_df"]=generate_demo(sector,rows=demo_rows)
    st.session_state["demo_data_signature"]=demo_data_signature
   df=st.session_state["demo_df"]
   st.warning("Esta base es sintética; no representa respuestas ni registros reales.")
  st.success(f"Fuente activa: {source_name} | {len(df):,} filas × {len(df.columns)} columnas")
  k=calculate_kpis(df);issues=validate_data(df)
  if period=="Detectar desde archivo / no especificado":
   dcol=find_column(df,"date")
   if dcol:
    dates=pd.to_datetime(df[dcol],errors="coerce").dropna()
    if not dates.empty:period=f"{dates.min():%d/%m/%Y} a {dates.max():%d/%m/%Y}"
  # Generación automática de archivos; evita regenerar en cada interacción de Streamlit.
  if uploaded:
   report_signature=hashlib.sha256(uploaded.getvalue()).hexdigest()+f"|{company}|{sector}|{period}"
  else:
   report_signature=f"demo|{sector}|{demo_rows}|{company}|{period}"
  if st.session_state.get("report_signature")!=report_signature:
   st.session_state.pop("generated_word_report",None);st.session_state.pop("generated_excel_report",None)
   try:
    with st.spinner("Generando automáticamente los informes ejecutivos Word y Excel…"):
     st.session_state["generated_word_report"]=report_doc(df,source_name,company,sector,period,k,issues,st.session_state.get("ai_consultation"))
     st.session_state["generated_excel_report"]=report_excel(df,source_name,company,sector,period,k)
     st.session_state["report_signature"]=report_signature
     st.session_state["report_generation_error"]=None
   except Exception as report_exc:
    st.session_state["report_generation_error"]=str(report_exc)
  report_generation_error=st.session_state.get("report_generation_error")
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
   st.subheader("Informes ejecutivos listos para descargar")
   st.caption("Los documentos se generan automáticamente al cargar y analizar la fuente.")
   if report_generation_error:
    st.error("No se pudieron generar los informes automáticamente. Detalle técnico:")
    st.code(report_generation_error)
   else:
    word_data=st.session_state.get("generated_word_report")
    excel_data=st.session_state.get("generated_excel_report")
    if word_data:
     st.success("Informe Word ejecutivo generado.")
     st.download_button("⬇️ Descargar Informe_Ejecutivo.docx",data=word_data,file_name="Informe_Ejecutivo.docx",mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",type="primary",key="download_word_report")
    if excel_data:
     st.success("Análisis Excel organizado generado.")
     st.download_button("⬇️ Descargar Analisis_Empresarial.xlsx",data=excel_data,file_name="Analisis_Empresarial.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary",key="download_excel_report")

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
 st.info("Carga un Excel/CSV o activa la base sintética y presiona «Analizar y generar informes». Se crearán automáticamente el Word ejecutivo y el Excel para descargar.")
