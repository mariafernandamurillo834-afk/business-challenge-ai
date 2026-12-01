import streamlit as st
import pandas as pd
from agentes.analista import resumir_datos
from agentes.auditor import revisar_datos
from agentes.estratega import generar_escenario
from agentes.evaluador import evaluar_respuestas, PREGUNTAS

st.set_page_config(page_title="BUSINESS CHALLENGE AI", page_icon="📊", layout="wide")

ROLES = {
    "Dirección general": "Tomas decisiones integrales y equilibras rentabilidad, clientes, equipo y crecimiento.",
    "Dirección financiera": "Priorizas liquidez, costos, presupuestos, márgenes y sostenibilidad financiera.",
    "Dirección de marketing": "Te enfocas en clientes, posicionamiento, ventas, canales y retorno de campañas.",
    "Dirección de operaciones": "Optimizas procesos, inventarios, productividad, calidad y tiempos de entrega.",
    "Dirección de talento humano": "Gestionas personas, clima laboral, competencias, desempeño y retención."
}

st.title("📊 BUSINESS CHALLENGE AI")
st.subheader("Simulador de decisiones empresariales")
st.write("Analiza los datos de una empresa, asume un rol directivo y resuelve un reto empresarial. Al final conocerás tu perfil de toma de decisiones.")

if "reto" not in st.session_state:
    st.session_state.reto = None
if "respuestas" not in st.session_state:
    st.session_state.respuestas = {}

with st.sidebar:
    st.header("Tu desafío")
    nombre = st.text_input("Nombre o alias", placeholder="Escribe tu nombre")
    rol = st.selectbox("Selecciona tu rol", list(ROLES.keys()))
    st.caption(ROLES[rol])
    st.divider()
    st.caption("Versión académica · Los resultados son simulados y tienen fines formativos.")

st.header("1. Carga los datos de la empresa")
archivo = st.file_uploader("Sube un archivo CSV o Excel (.xlsx)", type=["csv", "xlsx"])
df = None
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
        st.success(f"Archivo cargado: {archivo.name} · {df.shape[0]} filas y {df.shape[1]} columnas")
        st.dataframe(df.head(10), use_container_width=True)
        c1, c2, c3 = st.columns(3)
        c1.metric("Registros", f"{len(df):,}")
        c2.metric("Variables", len(df.columns))
        c3.metric("Datos vacíos", int(df.isna().sum().sum()))
        with st.expander("Ver análisis automático"):
            st.write(resumir_datos(df))
            alertas = revisar_datos(df)
            if alertas:
                st.warning("Observaciones de calidad de datos")
                for alerta in alertas:
                    st.write("• " + alerta)
            else:
                st.success("No se detectaron alertas básicas de calidad.")
    except Exception as exc:
        st.error(f"No fue posible leer el archivo: {exc}")
        df = None
else:
    st.info("Carga un archivo para que el simulador pueda analizar la información. Puedes usar datos de ventas, inventario, clientes, costos o personal.")

st.divider()
st.header("2. Genera el escenario empresarial")
if st.button("🎲 Generar mi desafío", type="primary", use_container_width=True):
    st.session_state.reto = generar_escenario(rol, None if df is None else df)
    st.session_state.respuestas = {}

if st.session_state.reto:
    reto = st.session_state.reto
    st.subheader(reto["titulo"])
    st.write(reto["contexto"])
    st.info("Tu misión: " + reto["mision"])
    st.write("**Indicadores para considerar:** " + reto["indicadores"])
    st.divider()
    st.header("3. Trivia de conocimientos empresariales")
    st.write("Responde las preguntas relacionadas con gestión, finanzas, mercadeo, operaciones y talento humano.")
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
            resultado = evaluar_respuestas(respuestas)
            st.session_state.resultado = resultado

    if "resultado" in st.session_state and st.session_state.respuestas:
        resultado = st.session_state.resultado
        st.divider()
        st.header("4. Resultado y perfil")
        st.metric("Puntaje de conocimientos", f"{resultado['puntaje']} / {resultado['total']}", f"{resultado['porcentaje']}%")
        st.subheader("Tu perfil de toma de decisiones")
        if resultado["porcentaje"] >= 80:
            st.success("Estratega empresarial: demuestras una base sólida para analizar y decidir.")
            perfil = "Estratega empresarial"
        elif resultado["porcentaje"] >= 60:
            st.info("Gestor analítico: tienes fundamentos y puedes fortalecer la evaluación de alternativas.")
            perfil = "Gestor analítico"
        else:
            st.warning("Líder en desarrollo: tienes una oportunidad clara para reforzar conceptos y justificar decisiones.")
            perfil = "Líder en desarrollo"
        st.write(f"**{nombre.strip() or 'Participante'}**, asumiste el rol de **{rol}**. Tu perfil es **{perfil}**.")
        st.subheader("Retroalimentación")
        for detalle in resultado["detalle"]:
            st.write(("✅ " if detalle["correcta"] else "❌ ") + detalle["pregunta"])
            if not detalle["correcta"]:
                st.caption("Respuesta correcta: " + detalle["respuesta_correcta"])
        st.subheader("Recomendación para tu escenario")
        st.write("Antes de decidir, define el problema, identifica la evidencia disponible, compara al menos dos alternativas, estima sus costos y riesgos, y establece un indicador para medir el resultado.")
        st.download_button("Descargar resultado en CSV", pd.DataFrame(resultado["detalle"]).to_csv(index=False).encode("utf-8-sig"), file_name="resultado_business_challenge.csv", mime="text/csv")
else:
    st.caption("Genera un desafío para comenzar. El escenario se asigna aleatoriamente y cambia entre partidas.")

st.divider()
st.caption("BUSINESS CHALLENGE AI · Herramienta educativa de simulación empresarial. No sustituye asesoría profesional ni constituye una predicción de resultados reales.")
