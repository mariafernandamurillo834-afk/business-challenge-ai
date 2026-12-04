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
        st.header("5. Reto Directivo: Decide y Gana")
        st.write("En lugar de responder preguntas teóricas, enfrenta situaciones reales de gestión. Elige una estrategia para cada caso y observa la retroalimentación sobre sus posibles impactos.")
        retos_decision = [
            {
                "titulo": "Ronda 1 · Rentabilidad bajo presión",
                "situacion": "Los costos aumentaron y el margen de utilidad está disminuyendo. ¿Qué harías primero?",
                "opciones": [
                    "Negociar con proveedores y revisar desperdicios sin afectar la calidad.",
                    "Aplicar descuentos generales para vender más unidades.",
                    "Aumentar todos los precios de inmediato."
                ],
                "puntos": [100, 35, 55],
                "feedback": [
                    "Decisión sólida: abordas los costos y la eficiencia de forma directa, cuidando la calidad y el margen.",
                    "Riesgo: los descuentos amplios pueden aumentar el volumen, pero presionar aún más la rentabilidad.",
                    "Riesgo: el aumento general puede proteger margen, pero afectar la demanda y la percepción de valor."
                ]
            },
            {
                "titulo": "Ronda 2 · Clientes insatisfechos",
                "situacion": "Las quejas por tiempos de atención aumentan y la satisfacción cae. ¿Qué estrategia implementarías?",
                "opciones": [
                    "Capacitar al equipo y medir tiempos de servicio y motivos de queja.",
                    "Ofrecer descuentos como compensación sin revisar el proceso.",
                    "Reducir personal para disminuir costos."
                ],
                "puntos": [100, 45, 20],
                "feedback": [
                    "Decisión sólida: trabajas sobre la causa del problema y estableces indicadores para verificar la mejora.",
                    "Riesgo: la promoción puede aliviar momentáneamente, pero no corrige la demora en la atención.",
                    "Riesgo: menos personal puede empeorar los tiempos y aumentar la insatisfacción."
                ]
            },
            {
                "titulo": "Ronda 3 · Inventario y demanda",
                "situacion": "Hay productos con baja rotación y capital inmovilizado en inventario. ¿Qué decisión tomarías?",
                "opciones": [
                    "Analizar la rotación y ajustar compras; promover selectivamente los productos de baja salida.",
                    "Comprar más unidades de todos los productos para evitar faltantes.",
                    "Liquidar todo el inventario con descuentos elevados."
                ],
                "puntos": [100, 25, 50],
                "feedback": [
                    "Decisión sólida: usas datos de rotación para equilibrar disponibilidad y capital de trabajo.",
                    "Riesgo: aumentar compras sin revisar la demanda puede elevar el exceso de inventario.",
                    "Riesgo: una liquidación general puede liberar inventario, pero reducir innecesariamente el margen."
                ]
            }
        ]
        with st.form("reto_directivo_form"):
            elecciones = []
            for i, reto_decision in enumerate(retos_decision):
                st.markdown(f"### {reto_decision['titulo']}")
                st.write(reto_decision["situacion"])
                elecciones.append(st.radio(
                    "Elige tu estrategia",
                    reto_decision["opciones"],
                    key=f"reto_directivo_{i}",
                    index=None
                ))
            enviado_reto = st.form_submit_button("Evaluar mis decisiones", type="primary", use_container_width=True)

        if enviado_reto:
            if any(eleccion is None for eleccion in elecciones):
                st.error("Selecciona una estrategia en cada ronda para recibir tu evaluación.")
            else:
                puntajes = []
                st.session_state.detalle_reto_directivo = []
                for reto_decision, eleccion in zip(retos_decision, elecciones):
                    idx = reto_decision["opciones"].index(eleccion)
                    puntaje = reto_decision["puntos"][idx]
                    puntajes.append(puntaje)
                    st.session_state.detalle_reto_directivo.append({
                        "situacion": reto_decision["titulo"],
                        "eleccion": eleccion,
                        "puntaje": puntaje,
                        "feedback": reto_decision["feedback"][idx]
                    })
                st.session_state.puntaje_reto_directivo = round(sum(puntajes) / len(puntajes))

        if "puntaje_reto_directivo" in st.session_state:
            puntaje_reto = st.session_state.puntaje_reto_directivo
            final_score = round((sim["score"] + puntaje_reto) / 2)
            st.divider()
            st.header("6. Evaluación de tu desempeño gerencial")
            st.metric("Puntaje integral", f"{final_score} / 100",
                      f"Decisión inicial {sim['score']}/100 · Reto directivo {puntaje_reto}/100")
            for detalle in st.session_state.detalle_reto_directivo:
                st.markdown(f"**{detalle['situacion']} · {detalle['puntaje']}/100**")
                st.write("Tu elección: " + detalle["eleccion"])
                st.info(detalle["feedback"])
            if final_score >= 85:
                perfil = "Líder estratégico"
                st.success("Líder estratégico: evalúas impactos y eliges estrategias sostenibles.")
            elif final_score >= 70:
                perfil = "Gestor analítico"
                st.info("Gestor analítico: reconoces alternativas y sus impactos empresariales.")
            elif final_score >= 55:
                perfil = "Gestor en desarrollo"
                st.warning("Gestor en desarrollo: puedes fortalecer el análisis de riesgos y consecuencias.")
            else:
                perfil = "Líder en formación"
                st.warning("Líder en formación: continúa practicando la evaluación de alternativas.")
            st.write(f"**{nombre.strip() or 'Participante'}**, tu rol fue **{rol}** y tu perfil es **{perfil}**.")
            reporte = pd.DataFrame([
                {"Indicador":"Perfil gerencial","Resultado":perfil},
                {"Indicador":"Puntaje integral","Resultado":final_score},
                {"Indicador":"Puntaje decisión inicial","Resultado":sim["score"]},
                {"Indicador":"Puntaje Reto Directivo","Resultado":puntaje_reto},
                {"Indicador":"Rol","Resultado":rol},
                {"Indicador":"Estrategia inicial","Resultado":decision["option"]["label"]},
                {"Indicador":"Justificación inicial","Resultado":decision["justificacion"]},
                *[
                    {"Indicador":detalle["situacion"],"Resultado":detalle["eleccion"] + " | " + str(detalle["puntaje"]) + "/100"}
                    for detalle in st.session_state.detalle_reto_directivo
                ]
            ])
            st.download_button("📥 Descargar informe de resultados (CSV)", reporte.to_csv(index=False).encode("utf-8-sig"),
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
