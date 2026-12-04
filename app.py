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
        st.header("5. Trivia de conocimientos empresariales")
        st.write("Responde las preguntas para completar tu evaluación gerencial.")
        with st.form("quiz_form"):
            respuestas = {}
            for i, pregunta in enumerate(PREGUNTAS):
                st.markdown(f"**{i+1}. {pregunta['pregunta']}**")
                respuestas[i] = st.radio("Selecciona una respuesta", pregunta["opciones"], key=f"q_{i}", index=None, label_visibility="collapsed")
            enviado = st.form_submit_button("Evaluar mis respuestas", type="primary", use_container_width=True)
        if enviado:
            if any(v is None for v in respuestas.values()):
                st.error("Responde todas las preguntas antes de evaluar.")
            else:
                st.session_state.respuestas = respuestas
                st.session_state.resultado = evaluar_respuestas(respuestas)

        if st.session_state.resultado:
            resultado = st.session_state.resultado
            final_score = round(resultado["porcentaje"] * 0.6 + sim["score"] * 0.4)
            st.divider()
            st.header("6. Tu perfil gerencial")
            st.metric("Puntaje integral", f"{final_score} / 100", f"Conocimientos {resultado['porcentaje']}% · Decisión {sim['score']}/100")
            if final_score >= 85:
                perfil = "Líder estratégico"
                st.success("Líder estratégico: integras conocimientos y decisiones orientadas a resultados.")
            elif final_score >= 70:
                perfil = "Gestor analítico"
                st.info("Gestor analítico: identificas alternativas y puedes fortalecer la evaluación de impactos.")
            elif final_score >= 55:
                perfil = "Gestor en desarrollo"
                st.warning("Gestor en desarrollo: tienes bases para decidir y oportunidades para profundizar el análisis.")
            else:
                perfil = "Líder en formación"
                st.warning("Líder en formación: necesitas reforzar conceptos y justificar mejor las decisiones.")
            st.write(f"**{nombre.strip() or 'Participante'}**, tu rol fue **{rol}** y tu perfil es **{perfil}**.")
            st.subheader("Retroalimentación de la trivia")
            for detalle in resultado["detalle"]:
                st.write(("✅ " if detalle["correcta"] else "❌ ") + detalle["pregunta"])
                if not detalle["correcta"]:
                    st.caption("Respuesta correcta: " + detalle["respuesta_correcta"])
            reporte = pd.DataFrame([
                {"Indicador":"Perfil gerencial","Resultado":perfil},
                {"Indicador":"Puntaje integral","Resultado":final_score},
                {"Indicador":"Puntaje de decisión","Resultado":sim["score"]},
                {"Indicador":"Puntaje de trivia","Resultado":resultado["porcentaje"]},
                {"Indicador":"Rol","Resultado":rol},
                {"Indicador":"Estrategia elegida","Resultado":decision["option"]["label"]},
                {"Indicador":"Justificación","Resultado":decision["justificacion"]},
            ])
            st.download_button("📥 Descargar informe de resultados (CSV)", reporte.to_csv(index=False).encode("utf-8-sig"),
                               file_name="informe_business_challenge.csv", mime="text/csv")
    else:
        st.caption("Primero aplica una decisión para desbloquear la simulación de consecuencias y la trivia.")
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
