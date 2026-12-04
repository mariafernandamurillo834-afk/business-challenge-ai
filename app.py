import streamlit as st
import pandas as pd
from agentes.analista import resumir_datos
from agentes.auditor import revisar_datos
from agentes.simulador import analizar_empresa, crear_reto, simular_consecuencia
from agentes.evaluador import evaluar_respuestas, PREGUNTAS
from agentes.asistente import responder_duda

st.set_page_config(page_title="BUSINESS CHALLENGE AI", page_icon="📊", layout="wide")

ROLES = {
    "Dirección general": "Equilibras rentabilidad, clientes, equipo y crecimiento.",
    "Dirección financiera": "Priorizas liquidez, costos, presupuestos, márgenes y sostenibilidad financiera.",
    "Dirección de marketing": "Te enfocas en clientes, posicionamiento, ventas, canales y retorno de campañas.",
    "Dirección de operaciones": "Optimizas procesos, inventarios, productividad, calidad y tiempos de entrega.",
    "Dirección de talento humano": "Gestionas personas, clima laboral, competencias, desempeño y retención."
}

def moneda(valor):
    return "No disponible" if valor is None else f"COP {valor:,.0f}"

def mostrar_metricas(metrics, sufijo=""):
    cols = st.columns(4)
    items = [
        ("Ventas", moneda(metrics.get("sales" + sufijo))),
        ("Utilidad bruta", moneda(metrics.get("profit" + sufijo))),
        ("Margen bruto", "No disponible" if metrics.get("margin" + sufijo) is None else f"{metrics.get('margin' + sufijo):.1f}%"),
        ("Satisfacción", "No disponible" if metrics.get("satisfaction" + sufijo) is None else f"{metrics.get('satisfaction' + sufijo):.2f}/5"),
    ]
    for col, (label, value) in zip(cols, items):
        col.metric(label, value)

st.title("📊 BUSINESS CHALLENGE AI")
st.subheader("Simulador de decisiones empresariales")
st.write("Analiza información empresarial, asume un cargo directivo, decide ante un reto y observa las consecuencias estimadas de tu estrategia.")

if "reto" not in st.session_state:
    st.session_state.reto = None
if "decision_result" not in st.session_state:
    st.session_state.decision_result = None
if "respuestas" not in st.session_state:
    st.session_state.respuestas = {}
if "resultado" not in st.session_state:
    st.session_state.resultado = None

with st.sidebar:
    st.header("Tu desafío")
    nombre = st.text_input("Nombre o alias", placeholder="Escribe tu nombre")
    rol = st.selectbox("Selecciona tu rol", list(ROLES.keys()))
    st.caption(ROLES[rol])
    st.divider()
    st.caption("Simulación educativa. Las consecuencias son estimaciones ilustrativas, no predicciones ni resultados contables reales.")

st.header("1. Carga los datos de la empresa")
archivo = st.file_uploader("Sube un archivo CSV o Excel (.xlsx)", type=["csv", "xlsx"])
df = None
metrics = None

if archivo is not None:
    try:
        if archivo.name.lower().endswith(".csv"):
            try:
                df = pd.read_csv(archivo)
            except UnicodeDecodeError:
                archivo.seek(0)
                df = pd.read_csv(archivo, encoding="latin-1")
        else:
            df = pd.read_excel(archivo)
        metrics = analizar_empresa(df)
        st.success(f"Archivo cargado: {archivo.name} · {df.shape[0]} filas y {df.shape[1]} columnas")
        st.dataframe(df.head(10), use_container_width=True)
        c1, c2, c3 = st.columns(3)
        c1.metric("Registros", f"{len(df):,}")
        c2.metric("Variables", len(df.columns))
        c3.metric("Datos vacíos", int(df.isna().sum().sum()))
        with st.expander("Ver diagnóstico automático de los datos", expanded=True):
            st.write("**Indicadores calculados a partir de las columnas reconocidas**")
            mostrar_metricas(metrics)
            if metrics["recognized"]:
                st.caption("Columnas utilizadas: " + ", ".join(sorted(set(metrics["recognized"]))))
            else:
                st.warning("No se reconocieron columnas suficientes para calcular ventas, costos o utilidad. El simulador aún puede crear un reto general, pero sus consecuencias tendrán menos indicadores.")
            with st.expander("Resumen estadístico y calidad de datos"):
                st.write(resumir_datos(df))
                alertas = revisar_datos(df)
                if alertas:
                    for alerta in alertas:
                        st.write("• " + alerta)
                else:
                    st.success("No se detectaron alertas básicas de calidad.")
    except Exception as exc:
        st.error(f"No fue posible leer el archivo: {exc}")
        df = None
        metrics = None
else:
    st.info("Carga un archivo para analizar ventas, inventario, clientes, costos o personal.")

st.divider()
st.header("2. Diagnóstico y escenario empresarial")
if st.button("🎲 Generar mi desafío", type="primary", use_container_width=True, disabled=df is None):
    st.session_state.reto = crear_reto(df, rol)
    st.session_state.decision_result = None
    st.session_state.resultado = None
    st.session_state.respuestas = {}

if st.session_state.reto:
    reto = st.session_state.reto
    st.subheader(reto["titulo"])
    st.write(reto["contexto"])
    st.info("**Tu misión:** " + reto["mision"])
    st.caption(f"Rol asignado: {reto['rol']}. Analiza los indicadores y elige una alternativa.")
    st.divider()
    st.header("3. Toma una decisión")
    st.write("Selecciona una estrategia. El simulador estimará su posible efecto sobre los indicadores disponibles.")
    with st.form("decision_form"):
        choice_labels = {op["id"]: op["label"] for op in reto["opciones"]}
        selected_id = st.radio("¿Qué decisión tomarías?", list(choice_labels.keys()),
                               format_func=lambda x: choice_labels[x])
        justificacion = st.text_area("Justifica brevemente tu decisión", placeholder="Explica por qué eliges esta alternativa y qué riesgo tendrías en cuenta.")
        submitted = st.form_submit_button("Aplicar decisión y simular consecuencias", type="primary", use_container_width=True)
    if submitted:
        selected = next(op for op in reto["opciones"] if op["id"] == selected_id)
        st.session_state.decision_result = {
            "option": selected,
            "justificacion": justificacion,
            "simulation": simular_consecuencia(reto["indicadores"], selected)
        }
        st.session_state.resultado = None

    if st.session_state.decision_result:
        decision = st.session_state.decision_result
        sim = decision["simulation"]
        st.divider()
        st.header("4. Consecuencias estimadas de tu decisión")
        st.write("**Estrategia elegida:** " + decision["option"]["label"])
        st.write(decision["option"]["why"])
        before = {"sales":sim["sales_before"],"profit":sim["profit_before"],"margin":sim["margin_before"],"satisfaction":sim["satisfaction_before"]}
        after = {"sales":sim["sales_after"],"profit":sim["profit_after"],"margin":sim["margin_after"],"satisfaction":sim["satisfaction_after"]}
        left, right = st.columns(2)
        with left:
            st.markdown("**Situación inicial**")
            mostrar_metricas(before)
        with right:
            st.markdown("**Escenario proyectado**")
            mostrar_metricas(after)
        st.metric("Puntaje de la decisión", f"{sim['score']} / 100")
        if decision["justificacion"].strip():
            st.markdown("**Tu justificación**")
            st.write(decision["justificacion"])
        st.warning("Las variaciones son supuestos pedagógicos del simulador para comparar alternativas. No son predicciones de mercado ni cambios reales en los datos originales.")

        st.divider()
        st.header("5. Orientación gerencial: guía para actuar")
        st.write("Este módulo no es un cuestionario. Te acompaña con una ruta de análisis y recomendaciones para interpretar el escenario, definir prioridades y dar seguimiento a los resultados.")

        st.subheader("Paso 1 · Comprende el diagnóstico")
        if metrics.get("margin") is not None and metrics["margin"] < 35:
            st.warning(f"Prioridad identificada: rentabilidad. El margen bruto actual es {metrics['margin']:.1f}%. Conviene revisar estructura de costos, desperdicios y rentabilidad por producto antes de impulsar descuentos.")
            orientacion = [
                "Analiza qué productos o líneas aportan menor margen.",
                "Revisa costos de proveedores, desperdicios y gastos operativos controlables.",
                "Evalúa ajustes selectivos y evita promociones generales que reduzcan el margen."
            ]
            indicadores_seguimiento = ["Margen bruto", "Costo por unidad", "Utilidad por producto"]
        elif metrics.get("satisfaction") is not None and metrics["satisfaction"] < 3.7:
            st.warning(f"Prioridad identificada: experiencia del cliente. La satisfacción promedio es {metrics['satisfaction']:.2f}/5. Es recomendable revisar las causas de inconformidad antes de usar descuentos como respuesta.")
            orientacion = [
                "Identifica los motivos recurrentes de quejas y los puntos de fricción del servicio.",
                "Define acciones de capacitación y mejora de procesos con responsables.",
                "Establece seguimiento a tiempos de atención y satisfacción."
            ]
            indicadores_seguimiento = ["Satisfacción del cliente", "Tiempo de atención", "Número de quejas"]
        elif metrics.get("channel_concentration") is not None and metrics["channel_concentration"] > 0.65:
            st.warning(f"Prioridad identificada: diversificación comercial. El canal {metrics['top_channel']} concentra {metrics['channel_concentration']*100:.1f}% de las ventas.")
            orientacion = [
                "Mantén el canal líder, pero identifica alternativas con potencial.",
                "Realiza pruebas de bajo presupuesto en canales adicionales.",
                "Compara resultados y retorno antes de escalar las campañas."
            ]
            indicadores_seguimiento = ["Ventas por canal", "Conversión", "Retorno de campañas"]
        else:
            st.success("Prioridad identificada: crecimiento sostenible. La orientación es aumentar resultados sin descuidar margen ni experiencia del cliente.")
            orientacion = [
                "Identifica productos, segmentos o canales con mejor desempeño.",
                "Enfoca recursos en iniciativas medibles y con presupuesto controlado.",
                "Equilibra crecimiento de ventas, rentabilidad y satisfacción."
            ]
            indicadores_seguimiento = ["Ventas netas", "Margen bruto", "Satisfacción del cliente"]

        st.subheader("Paso 2 · Ruta de acción recomendada")
        for i, accion in enumerate(orientacion, start=1):
            st.markdown(f"{i}. {accion}")

        st.subheader("Paso 3 · Enfoque según tu cargo")
        enfoques_rol = {
            "Dirección general": "Alinea la acción con los objetivos globales y equilibra rentabilidad, clientes, equipo y crecimiento.",
            "Dirección financiera": "Valida el presupuesto, el efecto en costos, el margen, el flujo de caja y la sostenibilidad financiera.",
            "Dirección de marketing": "Segmenta el público, selecciona canales apropiados y mide conversión y retorno de la inversión.",
            "Dirección de operaciones": "Revisa procesos, inventario, productividad, calidad y tiempos para ejecutar la mejora.",
            "Dirección de talento humano": "Define competencias, capacitación, responsables, comunicación y seguimiento del desempeño."
        }
        st.info(enfoques_rol.get(rol, "Analiza los indicadores y coordina la implementación de la estrategia."))

        st.subheader("Paso 4 · Indicadores para hacer seguimiento")
        st.write("Monitorea estos indicadores durante la ejecución para verificar si la estrategia está dando resultado:")
        st.markdown("\n".join([f"- {indicador}" for indicador in indicadores_seguimiento]))
        st.caption("La guía se construye con los indicadores que el sistema logra reconocer en la base cargada. Las recomendaciones son orientativas y deben validarse con el contexto real del negocio.")

        st.divider()
        st.header("6. Evaluación de tu decisión")
        puntaje = sim["score"]
        st.metric("Puntaje de la decisión aplicada", f"{puntaje} / 100")
        if puntaje >= 85:
            perfil = "Líder estratégico"
            st.success("Tu decisión presenta un enfoque estratégico favorable, con atención a la sostenibilidad de los resultados.")
        elif puntaje >= 70:
            perfil = "Gestor analítico"
            st.info("Tu decisión tiene una orientación positiva. Fortalece el seguimiento de riesgos y resultados.")
        elif puntaje >= 55:
            perfil = "Gestor en desarrollo"
            st.warning("La decisión puede aportar, pero conviene revisar sus efectos secundarios y alternativas.")
        else:
            perfil = "Líder en formación"
            st.warning("La decisión implica riesgos importantes. Revisa la guía de acción y prioriza medidas que atiendan la causa del escenario.")
        st.write(f"**{nombre.strip() or 'Participante'}**, tu rol fue **{rol}**. Perfil orientativo: **{perfil}**.")

        reporte = pd.DataFrame([
            {"Indicador":"Perfil gerencial orientativo","Resultado":perfil},
            {"Indicador":"Puntaje de decisión","Resultado":puntaje},
            {"Indicador":"Rol","Resultado":rol},
            {"Indicador":"Estrategia aplicada","Resultado":decision["option"]["label"]},
            {"Indicador":"Justificación registrada","Resultado":decision["justificacion"]},
            {"Indicador":"Prioridad del diagnóstico","Resultado":reto["tipo"]},
            *[{"Indicador":f"Recomendación {i+1}","Resultado":accion} for i, accion in enumerate(orientacion)],
            *[{"Indicador":"KPI de seguimiento","Resultado":kpi} for kpi in indicadores_seguimiento]
        ])
        st.download_button("📥 Descargar guía e informe gerencial (CSV)", reporte.to_csv(index=False).encode("utf-8-sig"),
                          file_name="informe_business_challenge.csv", mime="text/csv")
    else:
        st.caption("Primero aplica una decisión para desbloquear las consecuencias estimadas y el Reto Directivo.")
else:
    st.caption("Carga un archivo y genera el desafío para comenzar. El reto se adapta a los indicadores que el sistema pueda reconocer.")


st.divider()
st.header("💬 7. Asistente gratuito de dudas")
st.caption("Resuelve preguntas frecuentes sobre el simulador y los indicadores. Funciona sin API Key ni servicios de pago.")
if "chat_dudas" not in st.session_state:
    st.session_state.chat_dudas = []
for mensaje in st.session_state.chat_dudas:
    with st.chat_message(mensaje["role"]):
        st.markdown(mensaje["content"])
pregunta_chat = st.chat_input("Escribe tu duda sobre el simulador...", key="chat_dudas_input")
if pregunta_chat:
    st.session_state.chat_dudas.append({"role": "user", "content": pregunta_chat})
    respuesta_chat = responder_duda(pregunta_chat, df=df, metrics=metrics, rol=rol)
    st.session_state.chat_dudas.append({"role": "assistant", "content": respuesta_chat})
    st.rerun()

st.divider()
st.caption("BUSINESS CHALLENGE AI · Simulador académico de decisiones empresariales. Los impactos proyectados son escenarios didácticos y no constituyen asesoría profesional.")
