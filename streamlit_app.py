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
st.caption("Inteligencia empresarial · Diagnóstico basado en datos · Simulación gerencial · Informes ejecutivos")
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
  tabs=st.tabs(["Dashboard ejecutivo","Gestión de datos","Diagnóstico","Simulador","Informe gerencial","Consultor analítico"])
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
   st.subheader("Campos reconocidos automáticamente")
   column_labels={"revenue":"Ingresos / ventas","cost":"Costos","profit":"Utilidad","units":"Unidades","price":"Precio unitario","customer":"Tipo de cliente","satisfaction":"Satisfacción","date":"Fecha","product":"Producto / servicio","region":"Ciudad / región","channel":"Canal de venta","seller":"Vendedor","employees":"Empleados","marketing_cost":"Costo de marketing"}
   recognized=[{"Indicador / campo":column_labels.get(key,key.replace("_"," ").capitalize()),"Columna detectada en el archivo":value} for key,value in k.get("columns",{}).items() if value]
   if recognized:
    st.dataframe(pd.DataFrame(recognized),hide_index=True,use_container_width=True)
   else:
    st.info("No se reconocieron automáticamente columnas estándar. Puedes revisar los nombres de las variables en la tabla de datos.")
  with tabs[2]:
   st.subheader("Diagnóstico por áreas · solo métricas con campos disponibles")
   areas={"Finanzas":["revenue","cost","profit","margin_pct","cashflow","break_even","debt_ratio_pct"],"Comercial":["customers","avg_ticket","units","growth_pct","conversion_pct"],"Marketing":["marketing_cost","cac"],"Operaciones":["units","cost"],"Talento humano":["employees_avg","absenteeism_pct","turnover_pct","productivity_per_employee","performance_mean"],"Experiencia cliente":["satisfaction_mean"]}
   for area,keys in areas.items():
    with st.expander(area,expanded=(area=="Finanzas")):
     available=[key for key in keys if k.get(key) is not None]
     if available:
      labels={"revenue":"Ingresos (COP)","cost":"Costos (COP)","profit":"Utilidad (COP)","margin_pct":"Margen (%)","cashflow":"Flujo de caja","break_even":"Punto de equilibrio","debt_ratio_pct":"Razón de deuda (%)","customers":"Clientes","avg_ticket":"Ticket promedio","units":"Unidades","growth_pct":"Variación (%)","conversion_pct":"Conversión (%)","marketing_cost":"Costo de marketing","cac":"Costo de adquisición (CAC)","employees_avg":"Empleados","absenteeism_pct":"Ausentismo (%)","turnover_pct":"Rotación (%)","productivity_per_employee":"Productividad por empleado","performance_mean":"Desempeño promedio","satisfaction_mean":"Satisfacción promedio"}
      metrics=pd.DataFrame([{"Indicador":labels.get(key,key.replace("_"," ").title()),"Resultado":k[key]} for key in available])
      st.dataframe(metrics,hide_index=True,use_container_width=True)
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
   st.subheader("Simulador gerencial de escenarios")
   # Normaliza encabezados para evitar fallos por acentos, espacios o variantes.
   import unicodedata
   def norm_text(value):
    value=str(value).strip().lower()
    return "".join(ch for ch in unicodedata.normalize("NFKD",value) if not unicodedata.combining(ch)).replace(" ","_")
   normalized={norm_text(col):col for col in df.columns}
   def pick_col(*aliases):
    for alias in aliases:
     if norm_text(alias) in normalized:return normalized[norm_text(alias)]
    return None
   cyber_cols={
    "severity":pick_col("Severidad","Nivel de severidad","Severity"),
    "cvss":pick_col("Puntuacion_CVSS","Puntuación CVSS","CVSS","CVSS Score"),
    "status":pick_col("Estado_Remediacion","Estado de remediación","Estado","Remediation Status"),
    "response":pick_col("Tiempo_Respuesta_Min","Tiempo de respuesta (min)","Tiempo respuesta","Response Time"),
    "vector":pick_col("Vector_Ataque","Vector de ataque","Attack Vector"),
    "date":pick_col("Fecha_Hora","Fecha","Fecha del incidente","Timestamp"),
    "department":pick_col("Departamento","Área","Area","Department"),
    "asset":pick_col("Activo_Afectado","Activo afectado","Asset"),
    "control":pick_col("Control_ISO27001","Control ISO 27001","Control")
   }
   cyber_ready=bool(cyber_cols["severity"] and (cyber_cols["status"] or cyber_cols["cvss"] or cyber_cols["vector"]))
   if cyber_ready:
    st.subheader("Simulador de gestión de incidentes de ciberseguridad")
    st.write("La línea base se calcula desde las columnas detectadas. Ajusta supuestos para explorar escenarios; las proyecciones son hipotéticas.")
    sev=df[cyber_cols["severity"]].astype(str).map(norm_text)
    high_terms={"critica","critical","alta","high"}
    critical_high=int(sev.isin(high_terms).sum())
    n=len(df)
    response=pd.to_numeric(df[cyber_cols["response"]],errors="coerce") if cyber_cols["response"] else pd.Series(dtype=float)
    cvss=pd.to_numeric(df[cyber_cols["cvss"]],errors="coerce") if cyber_cols["cvss"] else pd.Series(dtype=float)
    avg_response=float(response.mean()) if response.notna().any() else None
    avg_cvss=float(cvss.mean()) if cvss.notna().any() else None
    state=df[cyber_cols["status"]].astype(str).map(norm_text) if cyber_cols["status"] else pd.Series(dtype=str)
    closed_terms={"resuelto","resuelta","mitigado","mitigada","cerrado","cerrada","resolved","mitigated"}
    pending_terms={"pendiente_de_parche","pendiente","en_investigacion","investigacion","open","unresolved"}
    closed=int(state.isin(closed_terms).sum()) if len(state) else None
    closure_pct=closed/n*100 if n and closed is not None else None
    pending=int(state.isin(pending_terms).sum()) if len(state) else None
    vectors=df[cyber_cols["vector"]].astype(str).str.strip().value_counts() if cyber_cols["vector"] else pd.Series(dtype=int)
    top_vector=vectors.index[0] if not vectors.empty else "No disponible"
    b=st.columns(4)
    b[0].metric("Incidentes críticos/altos",f"{critical_high:,}",f"{critical_high/n*100:.1f}% del total" if n else None)
    b[1].metric("CVSS promedio",f"{avg_cvss:.2f}" if avg_cvss is not None else "No disponible")
    b[2].metric("Tiempo respuesta promedio",f"{avg_response:.1f} min" if avg_response is not None else "No disponible")
    b[3].metric("Remediados",f"{closure_pct:.1f}%" if closure_pct is not None else "No disponible")
    st.caption(f"Vector más frecuente: {top_vector}"+(f" ({int(vectors.iloc[0])} registros)." if not vectors.empty else ".")+(f" Pendientes / investigación: {pending}." if pending is not None else ""))
    if cyber_cols["department"]:
     st.markdown("#### Departamentos con más incidentes")
     st.bar_chart(df[cyber_cols["department"]].astype(str).value_counts().head(8))
    if cyber_cols["asset"]:
     st.markdown("#### Activos más afectados")
     st.bar_chart(df[cyber_cols["asset"]].astype(str).value_counts().head(8))
    if cyber_cols["control"]:
     st.markdown("#### Incidentes por control ISO 27001")
     st.bar_chart(df[cyber_cols["control"]].astype(str).value_counts().head(8))
    s1,s2,s3=st.columns(3)
    reduction=s1.slider("Supuesto: reducción de incidentes críticos/altos (%)",0,50,10,5,key="cyber_incident_reduction")
    response_improve=s2.slider("Supuesto: reducción del tiempo de respuesta (%)",0,60,20,5,key="cyber_response_improve")
    remediation_improve=s3.slider("Supuesto: mejora de remediación (puntos porcentuales)",0,30,10,5,key="cyber_remediation_improve")
    projected_incidents=max(0,round(critical_high*(1-reduction/100)))
    projected_response=avg_response*(1-response_improve/100) if avg_response is not None else None
    projected_closure=min(100,closure_pct+remediation_improve) if closure_pct is not None else None
    r=st.columns(3)
    r[0].metric("Incidentes proyectados",f"{projected_incidents:,}",delta=f"{projected_incidents-critical_high:+,} vs base",delta_color="inverse")
    r[1].metric("Tiempo respuesta proyectado",f"{projected_response:.1f} min" if projected_response is not None else "No disponible",delta=f"{projected_response-avg_response:.1f} min" if projected_response is not None and avg_response is not None else None,delta_color="inverse")
    r[2].metric("Remediación proyectada",f"{projected_closure:.1f}%" if projected_closure is not None else "No disponible",delta=f"+{projected_closure-closure_pct:.1f} pp" if projected_closure is not None else None)
    st.markdown("#### Orientación para la decisión")
    if reduction>=20 and response_improve>=20 and remediation_improve>=10:
     st.success(f"Escenario de intervención intensiva: priorizar los riesgos severos y reforzar respuesta y remediación. El vector de mayor frecuencia es {top_vector}. Validar recursos, responsables y capacidad antes de ejecutar.")
    elif reduction>0 or response_improve>0 or remediation_improve>0:
     st.info(f"Escenario gradual: revisar primero el vector más frecuente ({top_vector}), reducir el tiempo de respuesta y dar seguimiento a la remediación. Comparar posteriormente con métricas reales.")
    else:
     st.warning("Escenario sin cambios: las métricas permanecen en la línea base.")
    st.caption("Las proyecciones son supuestos aritméticos configurables, no predicciones ni causalidad demostrada. Solo se muestran métricas para columnas disponibles.")
   elif k["revenue"] is not None and k["cost"] is not None:
    base_revenue=k["revenue"];base_cost=k["cost"];base_profit=base_revenue-base_cost
    st.write(f"Base: ingresos {cop(base_revenue)} · costos {cop(base_cost)} · resultado simple ingresos-costos {cop(base_profit)}.")
    c1,c2,c3=st.columns(3)
    price_change=c1.slider("Cambio precio (%)",-20,20,0,key="finance_price_change")
    volume_change=c2.slider("Cambio volumen (%)",-50,50,0,key="finance_volume_change")
    cost_change=c3.slider("Cambio costos (%)",-30,50,0,key="finance_cost_change")
    revenue_proj=base_revenue*(1+price_change/100)*(1+volume_change/100)
    cost_proj=base_cost*(1+cost_change/100)*(1+volume_change/100)
    profit_proj=revenue_proj-cost_proj
    margin_proj=profit_proj/revenue_proj*100 if revenue_proj else None
    c4,c5,c6=st.columns(3);c4.metric("Ingresos proyectados",cop(revenue_proj));c5.metric("Resultado proyectado",cop(profit_proj));c6.metric("Margen proyectado",pct(margin_proj),delta=(margin_proj-k["margin_pct"]) if k["margin_pct"] is not None and margin_proj is not None else None)
    st.caption("Modelo financiero simplificado: precio y volumen modifican ingresos; costos cambian con volumen y supuesto porcentual. No es pronóstico de demanda.")
   else:
    st.info("El simulador necesita campos reconocibles. Para ciberseguridad: Severidad junto con Estado de remediación, CVSS o Vector de ataque. Para finanzas: ingresos/ventas y costos. Revisa los encabezados identificados en Gestión de datos.")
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
   st.subheader("Consultor analítico y chat sobre tu archivo")
   st.markdown("Puedes hacer preguntas puntuales sobre la base cargada. Las respuestas se generan con IA y deben apoyarse en los datos de la fuente.")
   api_key=st.secrets.get("OPENAI_API_KEY","")
   if not api_key:
    st.warning("Para activar el chat, configura OPENAI_API_KEY en Streamlit Cloud → Manage app → Settings → Secrets. El uso de la API puede generar cargos según tu cuenta y modelo.")
   question=st.text_area("Pregunta sobre el archivo",placeholder="Ej.: ¿Cuántos incidentes críticos siguen pendientes de remediación?",height=100,key="file_question")
   if st.button("Responder sobre el archivo",type="primary",key="answer_file_question",disabled=not bool(api_key and question.strip())):
    try:
     with st.spinner("Analizando la pregunta y la información del archivo…"):
      st.session_state["file_question_answer"]=answer_file_question(df,question,company,sector,period,api_key=api_key)
      st.session_state["file_question_prompt"]=question
    except Exception as qa_exc:
     st.error(f"No fue posible responder. Revisa la API key, los créditos y la conexión. Detalle: {qa_exc}")
   if st.session_state.get("file_question_answer"):
    st.markdown("#### Respuesta")
    st.markdown(st.session_state["file_question_answer"])
    st.caption("Respuesta generada con IA a partir del contexto de la fuente cargada. Verifica cifras relevantes antes de tomar decisiones.")
   st.divider()
   st.subheader("Diagnóstico analítico local")
   st.write("Este análisis adicional usa reglas deterministas de Python, sin llamadas externas.")
   if st.button("Generar diagnóstico analítico",type="secondary",key="generate_local_consult"):
    st.session_state["ai_consultation"]=generate_consultation(k,company,sector,period,df=df)
   if st.session_state.get("ai_consultation"):
    st.markdown(st.session_state["ai_consultation"])
    st.caption("Diagnóstico reproducible basado en los valores disponibles en el archivo.")

 except Exception as exc:
  st.error(f"No se pudo analizar el archivo. Verifique su formato y estructura. Detalle técnico: {exc}")
else:
 st.info("Carga un Excel/CSV o activa la base sintética y presiona «Analizar y generar informes». Se crearán automáticamente el Word ejecutivo y el Excel para descargar.")
