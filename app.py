import streamlit as st
import pandas as pd
import io
from datetime import datetime
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from docx import Document
from docx.shared import Inches, Pt, RGBColor
import matplotlib.pyplot as plt
from agentes.analista import resumir_datos
from agentes.auditor import revisar_datos
from agentes.simulador import analizar_empresa
from agentes.asistente import responder_duda

st.set_page_config(page_title="BUSINESS CHALLENGE AI", page_icon="📊", layout="wide")

ROLES = {
    "Dirección general": "Equilibra rentabilidad, clientes, equipo y crecimiento.",
    "Dirección financiera": "Prioriza liquidez, costos, márgenes y sostenibilidad financiera.",
    "Dirección de marketing": "Se enfoca en clientes, ventas, canales y retorno de campañas.",
    "Dirección de operaciones": "Optimiza procesos, inventarios, productividad y calidad.",
    "Dirección de talento humano": "Gestiona personas, competencias, desempeño y retención."
}

def moneda(valor):
    return "No disponible" if valor is None else f"COP {valor:,.0f}"

def mostrar_metricas(metrics):
    cols = st.columns(4)
    items = [
        ("Ventas", moneda(metrics.get("sales"))),
        ("Utilidad bruta", moneda(metrics.get("profit"))),
        ("Margen bruto", "No disponible" if metrics.get("margin") is None else f"{metrics['margin']:.1f}%"),
        ("Satisfacción", "No disponible" if metrics.get("satisfaction") is None else f"{metrics['satisfaction']:.2f}/5"),
    ]
    for col, (label, value) in zip(cols, items):
        col.metric(label, value)

def generar_recomendacion(metrics, rol):
    hallazgos, acciones, kpis = [], [], []
    margin = metrics.get("margin")
    satisfaction = metrics.get("satisfaction")
    concentration = metrics.get("channel_concentration")
    sales = metrics.get("sales")
    profit = metrics.get("profit")

    if margin is not None and margin < 35:
        decision = "Priorizar la recuperación del margen de rentabilidad antes de impulsar las ventas."
        hallazgos.append(f"El margen bruto es de {margin:.1f}%, lo que indica presión sobre la rentabilidad.")
        acciones += [
            "Desglosar la rentabilidad por producto, categoría o línea para detectar los artículos con menor contribución.",
            "Revisar costos de proveedores, desperdicios y gastos operativos; negociar primero los rubros de mayor impacto.",
            "Evitar descuentos generalizados. Si se requieren promociones, aplicarlas de forma selectiva y medir su margen."
        ]
        kpis += ["Margen bruto (%)", "Utilidad por producto/categoría", "Costo unitario"]
    elif satisfaction is not None and satisfaction < 3.7:
        decision = "Priorizar la mejora de la experiencia del cliente y corregir las causas de insatisfacción."
        hallazgos.append(f"La satisfacción promedio es {satisfaction:.2f}/5, por debajo del umbral de referencia.")
        acciones += [
            "Clasificar quejas y comentarios para reconocer las causas más repetidas.",
            "Definir acciones correctivas en atención, tiempos de respuesta o cumplimiento, con responsables y fechas.",
            "Capacitar al equipo en los puntos críticos y revisar periódicamente la satisfacción."
        ]
        kpis += ["Satisfacción promedio", "Número de quejas", "Tiempo de atención/respuesta"]
    elif concentration is not None and concentration > 0.65:
        decision = f"Reducir gradualmente la dependencia del canal {metrics.get('top_channel')} y diversificar las fuentes de venta."
        hallazgos.append(f"El canal {metrics.get('top_channel')} concentra {concentration*100:.1f}% de las ventas.")
        acciones += [
            "Mantener el canal principal mientras se prueban uno o dos canales alternativos.",
            "Asignar un presupuesto piloto y definir previamente metas de conversión y retorno.",
            "Comparar resultados por canal y ampliar únicamente las iniciativas con desempeño comprobado."
        ]
        kpis += ["Participación de ventas por canal", "Conversión por canal", "Retorno de campañas"]
    elif margin is not None and margin >= 35:
        decision = "Impulsar un crecimiento rentable, enfocando recursos en productos y canales de mejor desempeño."
        hallazgos.append(f"El margen bruto observado es {margin:.1f}%; debe protegerse mientras se busca crecer.")
        acciones += [
            "Identificar productos, segmentos o canales con mayor contribución a ventas y utilidad.",
            "Concentrar iniciativas comerciales en esos segmentos con metas y presupuesto controlados.",
            "Evaluar los resultados periódicamente y evitar que el crecimiento reduzca el margen."
        ]
        kpis += ["Ventas netas", "Margen bruto", "Utilidad bruta"]
    elif sales is not None and profit is not None:
        decision = "Profundizar el análisis de costos y rentabilidad por segmento antes de comprometer recursos en una estrategia de crecimiento."
        hallazgos.append("Se identificaron ventas y utilidad, pero no se cuenta con un margen suficiente para establecer una prioridad concluyente.")
        acciones += [
            "Validar la consistencia de los registros de ventas, costos y utilidad.",
            "Desagregar los resultados por producto, periodo, canal o segmento.",
            "Con base en ese análisis, priorizar la oportunidad de mayor impacto y menor riesgo."
        ]
        kpis += ["Ventas", "Utilidad bruta", "Margen por segmento"]
    else:
        decision = "Antes de recomendar una inversión o cambio estratégico, completar la información clave de la empresa."
        hallazgos.append("El archivo no contiene suficientes indicadores reconocibles para sustentar una decisión específica.")
        acciones += [
            "Incluir columnas de ventas/ingresos y costos o utilidad, preferiblemente por periodo o producto.",
            "Si el objetivo es clientes, incorporar satisfacción, quejas o datos de recompra; para canales, ventas por canal.",
            "Revisar los nombres de las columnas y la calidad de los registros, y volver a cargar la base."
        ]
        kpis += ["Completitud de la base", "Ventas", "Costos/utilidad"]

    enfoques = {
        "Dirección general": "Valida que la decisión esté alineada con los objetivos generales y balancee rentabilidad, clientes y crecimiento.",
        "Dirección financiera": "Antes de ejecutarla, cuantifica presupuesto, impacto en costos, margen y flujo de caja.",
        "Dirección de marketing": "Segmenta la iniciativa, define el público y mide conversión y retorno de inversión.",
        "Dirección de operaciones": "Identifica procesos, recursos, responsables y posibles cuellos de botella para ejecutar la acción.",
        "Dirección de talento humano": "Determina las competencias necesarias, capacitación, responsables y comunicación con el equipo."
    }
    return decision, hallazgos, acciones, kpis, enfoques.get(rol, "")


def construir_informe_word(df, archivo_nombre, rol, metrics, decision, hallazgos, acciones, kpis, enfoque):
    """Crea un informe Word estructurado con análisis y recomendaciones."""
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    normal.font.color.rgb = RGBColor(45, 55, 72)
    title = doc.add_heading("INFORME DE ANÁLISIS GERENCIAL", 0)
    title.style.font.color.rgb = RGBColor(36, 59, 83)
    doc.add_paragraph("BUSINESS CHALLENGE AI | Diagnóstico y recomendaciones de mejora")
    doc.add_paragraph(f"Archivo analizado: {archivo_nombre}")
    doc.add_paragraph(f"Fecha de generación: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    doc.add_paragraph(f"Enfoque gerencial: {rol}")

    doc.add_heading("1. Resumen ejecutivo", level=1)
    table = doc.add_table(rows=0, cols=2)
    table.style = "Light Shading Accent 1"
    overview = [
        ("Registros analizados", f"{len(df):,}"),
        ("Variables", str(len(df.columns))),
        ("Valores vacíos", f"{int(df.isna().sum().sum()):,}"),
        ("Completitud de la base", f"{(1-df.isna().sum().sum()/max(df.shape[0]*df.shape[1],1))*100:.2f}%"),
        ("Ventas agregadas", moneda(metrics.get("sales"))),
        ("Utilidad bruta", moneda(metrics.get("profit"))),
        ("Margen bruto", "No reconocido" if metrics.get("margin") is None else f"{metrics['margin']:.2f}%"),
        ("Satisfacción promedio", "No reconocida" if metrics.get("satisfaction") is None else f"{metrics['satisfaction']:.2f}/5")
    ]
    for key, value in overview:
        cells = table.add_row().cells
        cells[0].text, cells[1].text = key, value

    doc.add_heading("2. Diagnóstico y hallazgos", level=1)
    if hallazgos:
        for item in hallazgos:
            doc.add_paragraph(item, style="List Bullet")
    else:
        doc.add_paragraph("No se identificaron hallazgos específicos a partir de los indicadores reconocidos.")
    doc.add_paragraph("El diagnóstico se basa en las columnas y métricas disponibles en el archivo. Las variables que no pudieron reconocerse se consideran no disponibles, no como valores iguales a cero.")

    doc.add_heading("3. Decisión gerencial recomendada", level=1)
    p = doc.add_paragraph()
    run = p.add_run(decision)
    run.bold = True
    run.font.color.rgb = RGBColor(36, 59, 83)
    doc.add_paragraph("Razonamiento: la decisión prioriza el hallazgo de mayor relevancia identificado en los datos disponibles. Debe contrastarse con el contexto operativo y estratégico real de la organización.")

    doc.add_heading("RECOMENDACIÓN PARA ESTE ANÁLISIS", level=1)
    recomendacion_puntual = "Se recomienda a la empresa: " + decision
    if acciones:
        recomendacion_puntual += " Como primer paso concreto, " + acciones[0].rstrip(".") + "."
    if kpis:
        recomendacion_puntual += " El avance debe revisarse mediante el indicador: " + str(kpis[0]) + "."
    rec_paragraph = doc.add_paragraph()
    rec_run = rec_paragraph.add_run(recomendacion_puntual)
    rec_run.bold = True
    rec_run.font.color.rgb = RGBColor(36, 59, 83)

    doc.add_heading("4. Recomendaciones de mejora y plan de acción", level=1)
    for idx, action in enumerate(acciones, start=1):
        doc.add_heading(f"Recomendación {idx}", level=2)
        doc.add_paragraph(action)
        doc.add_paragraph("Responsable sugerido: por asignar | Plazo: definir según urgencia | Resultado esperado: atender la causa identificada y verificar el impacto.")

    doc.add_heading("5. Enfoque según el perfil gerencial", level=1)
    doc.add_paragraph(enfoque)

    doc.add_heading("6. Indicadores para seguimiento (KPI)", level=1)
    kt = doc.add_table(rows=1, cols=4)
    kt.style = "Light Shading Accent 1"
    headers = ["Indicador", "Valor actual", "Meta", "Frecuencia"]
    for i, h in enumerate(headers):
        kt.rows[0].cells[i].text = h
    for kpi in kpis:
        cells = kt.add_row().cells
        cells[0].text = str(kpi)
        cells[1].text = "Completar"
        cells[2].text = "Definir"
        cells[3].text = "Semanal o mensual"

    doc.add_heading("7. Gráficos para interpretación de resultados", level=1)
    # Gráficos construidos directamente desde la base cargada.
    chart_buffers = []
    numeric_chart_cols = list(df.select_dtypes(include="number").columns)[:3]
    for col_name in numeric_chart_cols:
        series = pd.to_numeric(df[col_name], errors="coerce").dropna()
        if series.empty:
            continue
        fig, ax = plt.subplots(figsize=(7.2, 3.6))
        ax.hist(series, bins=18, edgecolor="white")
        ax.set_title(f"Distribución de {col_name}")
        ax.set_xlabel(str(col_name))
        ax.set_ylabel("Frecuencia de registros")
        fig.tight_layout()
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", dpi=150)
        plt.close(fig)
        buffer.seek(0)
        chart_buffers.append((f"Distribución de {col_name}", buffer))
    categorical_cols = [col for col in df.columns if df[col].dtype == "object" or str(df[col].dtype) == "category"]
    if categorical_cols:
        cat_col = categorical_cols[0]
        counts = df[cat_col].astype(str).value_counts().head(10)
        if not counts.empty:
            fig, ax = plt.subplots(figsize=(7.2, 3.6))
            counts.sort_values().plot(kind="barh", ax=ax)
            ax.set_title(f"Frecuencia por {cat_col} (Top 10)")
            ax.set_xlabel("Cantidad de registros")
            ax.set_ylabel(str(cat_col))
            fig.tight_layout()
            buffer = io.BytesIO()
            fig.savefig(buffer, format="png", dpi=150)
            plt.close(fig)
            buffer.seek(0)
            chart_buffers.append((f"Distribución categórica: {cat_col}", buffer))
    if chart_buffers:
        for chart_title, chart_buffer in chart_buffers:
            doc.add_heading(chart_title, level=2)
            doc.add_picture(chart_buffer, width=Inches(6.2))
            doc.add_paragraph("Interpretación: observar la concentración, dispersión o frecuencia de los registros para identificar patrones, diferencias y posibles áreas de revisión.")
    else:
        doc.add_paragraph("No se pudieron construir gráficos con las variables disponibles en esta base.")

    doc.add_heading("8. Calidad y limitaciones de la información", level=1)
    doc.add_paragraph(f"La base contiene {len(df):,} registros y {len(df.columns)} columnas. Se encontraron {int(df.isna().sum().sum()):,} celdas vacías.")
    numeric = df.select_dtypes(include="number")
    if not numeric.empty:
        doc.add_paragraph("Resumen descriptivo de las variables numéricas:")
        stat_table = doc.add_table(rows=1, cols=6)
        stat_table.style = "Light Shading Accent 1"
        for i, header in enumerate(["Variable", "Media", "Desv. estándar", "Mínimo", "Mediana", "Máximo"]):
            stat_table.rows[0].cells[i].text = header
        desc = numeric.describe().transpose()
        for variable, row in desc.iterrows():
            cells = stat_table.add_row().cells
            vals = [str(variable), row.get("mean"), row.get("std"), row.get("min"), row.get("50%"), row.get("max")]
            for i, val in enumerate(vals):
                cells[i].text = "—" if pd.isna(val) else (f"{val:,.2f}" if isinstance(val,(int,float)) else str(val))
    doc.add_paragraph("Nota: las recomendaciones constituyen orientación gerencial de carácter académico. No representan una predicción ni sustituyen la validación por responsables de la empresa.")
    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output.getvalue()


st.title("📊 BUSINESS CHALLENGE AI")
st.subheader("Analizador y orientador de decisiones empresariales")
st.write("Carga la base de datos de una empresa y el sistema te entregará automáticamente un diagnóstico, una decisión gerencial recomendada y un plan de acción sustentado en los indicadores disponibles.")

with st.sidebar:
    st.header("Perfil gerencial")
    nombre = st.text_input("Nombre o alias", placeholder="Escribe tu nombre")
    rol = st.selectbox("Enfoque de análisis", list(ROLES.keys()))
    st.caption(ROLES[rol])
    st.divider()
    st.caption("La recomendación es una orientación académica basada en los datos reconocidos; valida el contexto antes de implementarla.")

st.header("1. Carga la base de datos")
archivo = st.file_uploader("Sube un archivo CSV o Excel (.xlsx)", type=["csv", "xlsx"])
df, metrics = None, None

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
        st.success(f"Base cargada: {archivo.name} · {df.shape[0]:,} registros y {df.shape[1]} variables")
        c1, c2, c3 = st.columns(3)
        c1.metric("Registros", f"{len(df):,}")
        c2.metric("Variables", len(df.columns))
        c3.metric("Datos vacíos", int(df.isna().sum().sum()))
        with st.expander("Vista previa de la base", expanded=False):
            st.dataframe(df.head(10), use_container_width=True)
        with st.expander("Indicadores calculados", expanded=True):
            mostrar_metricas(metrics)
            if metrics.get("recognized"):
                st.caption("Variables identificadas: " + ", ".join(sorted(set(metrics["recognized"]))))
            else:
                st.warning("No se reconocieron variables clave. Consulta la estructura de la base y los nombres de sus columnas.")
        with st.expander("Resumen estadístico y revisión de calidad"):
            st.write(resumir_datos(df))
            alertas = revisar_datos(df)
            if alertas:
                for alerta in alertas:
                    st.write("• " + alerta)
            else:
                st.success("No se detectaron alertas básicas de calidad.")
    except Exception as exc:
        st.error(f"No fue posible leer el archivo: {exc}")
        df, metrics = None, None

if df is not None and metrics is not None:
    st.divider()
    st.header("2. Decisión gerencial recomendada")
    decision, hallazgos, acciones, kpis, enfoque = generar_recomendacion(metrics, rol)
    st.success("**Decisión sugerida:** " + decision)
    st.subheader("¿Qué muestra la información?")
    for hallazgo in hallazgos:
        st.markdown(f"- {hallazgo}")
    st.subheader("Análisis gerencial")
    st.write("La recomendación se prioriza a partir de los indicadores que el sistema logró identificar. La decisión busca atender primero el riesgo u oportunidad más relevante detectado, en lugar de aplicar acciones generales sin evidencia.")
    st.subheader("3. Plan de acción: qué debería hacer la empresa")
    for i, accion in enumerate(acciones, start=1):
        st.markdown(f"**{i}.** {accion}")
    st.subheader("Enfoque desde el cargo seleccionado")
    st.info(enfoque)
    st.subheader("Indicadores para evaluar si la decisión funciona")
    st.markdown("\n".join([f"- {kpi}" for kpi in kpis]))
    st.caption("Sugerencia de gestión: asignar un responsable y una fecha de revisión a cada acción; comparar los indicadores antes y después de implementarla.")

    informe = pd.DataFrame([
        {"Sección":"Archivo analizado","Detalle":archivo.name},
        {"Sección":"Perfil gerencial","Detalle":rol},
        {"Sección":"Decisión recomendada","Detalle":decision},
        *[{"Sección":"Hallazgo","Detalle":x} for x in hallazgos],
        *[{"Sección":f"Acción recomendada {i+1}","Detalle":x} for i,x in enumerate(acciones)],
        {"Sección":"Enfoque del cargo","Detalle":enfoque},
        *[{"Sección":"KPI de seguimiento","Detalle":x} for x in kpis]
    ])
    word_informe = construir_informe_word(df, archivo.name, rol, metrics, decision, hallazgos, acciones, kpis, enfoque)
    st.download_button("📥 Descargar informe gerencial y recomendaciones (Word)", word_informe,
                       file_name="Informe_Gerencial_BUSINESS_CHALLENGE_AI.docx",
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                       type="primary", use_container_width=True)
elif archivo is None:
    st.info("Cuando cargues la base, aquí aparecerá directamente la decisión recomendada y el análisis de qué debería hacer la empresa.")

st.divider()
st.header("💬 4. Asistente de dudas")
st.caption("Resuelve preguntas frecuentes sobre el simulador y sus indicadores. Funciona sin API Key ni servicios de pago.")
if "chat_dudas" not in st.session_state:
    st.session_state.chat_dudas = []
for mensaje in st.session_state.chat_dudas:
    with st.chat_message(mensaje["role"]):
        st.markdown(mensaje["content"])
pregunta_chat = st.chat_input("Escribe tu duda sobre el análisis...", key="chat_dudas_input")
if pregunta_chat:
    st.session_state.chat_dudas.append({"role":"user","content":pregunta_chat})
    respuesta_chat = responder_duda(pregunta_chat, df=df, metrics=metrics, rol=rol)
    st.session_state.chat_dudas.append({"role":"assistant","content":respuesta_chat})
    st.rerun()

st.divider()
st.header("🎯 5. Trivia gerencial: evalúa tu toma de decisiones")
st.write("Responde cinco situaciones empresariales. Al finalizar, el simulador estimará tu fortaleza gerencial predominante y tu nivel de desempeño según las respuestas.")
TRIVIA = [
    {"q":"La empresa presenta un margen bruto bajo. ¿Qué decisión tomarías primero?","choices":["Aplicar descuentos generales para vender más","Desglosar costos y rentabilidad por producto y revisar costos críticos","Aumentar publicidad sin analizar costos"],"correct":1,"area":"Finanzas"},
    {"q":"La satisfacción del cliente está disminuyendo. ¿Cuál es la mejor respuesta inicial?","choices":["Aplicar un descuento masivo","Ignorar comentarios aislados","Analizar quejas recurrentes y corregir causas del servicio"],"correct":2,"area":"Experiencia del cliente"},
    {"q":"El 80% de las ventas depende de un solo canal. ¿Qué harías?","choices":["Probar canales alternativos con presupuesto piloto y medir conversión","Abandonar inmediatamente el canal principal","Invertir todo el presupuesto en el canal dominante"],"correct":0,"area":"Marketing y estrategia"},
    {"q":"Se presentan demoras repetidas en la operación. ¿Cómo actuarías?","choices":["Pedir al equipo que trabaje más rápido sin revisar el proceso","Mapear el proceso, ubicar cuellos de botella y medir tiempos","Cambiar todo el personal de inmediato"],"correct":1,"area":"Operaciones"},
    {"q":"Un equipo no alcanza sus metas y muestra desmotivación. ¿Qué priorizarías?","choices":["Sancionar al equipo sin investigar","Aumentar metas para presionar","Escuchar al equipo, identificar brechas y acordar capacitación y seguimiento"],"correct":2,"area":"Liderazgo y talento humano"}
]
with st.form("trivia_gerencial_form"):
    trivia_answers = []
    for idx, item in enumerate(TRIVIA):
        st.markdown(f"**Pregunta {idx+1}.** {item['q']}")
        trivia_answers.append(st.radio(f"Respuesta {idx+1}", item["choices"], key=f"trivia_ans_{idx}", index=None))
    trivia_submit = st.form_submit_button("Evaluar mi desempeño")
if trivia_submit:
    if any(answer is None for answer in trivia_answers):
        st.warning("Responde todas las preguntas para obtener tu evaluación.")
    else:
        points = sum(answer == item["choices"][item["correct"]] for answer, item in zip(trivia_answers, TRIVIA))
        percent = points * 20
        area_points = {}
        for answer, item in zip(trivia_answers, TRIVIA):
            if answer == item["choices"][item["correct"]]:
                area_points[item["area"]] = area_points.get(item["area"], 0) + 1
        profile_map = {
            "Finanzas":"Perfil predominante: Analista financiero",
            "Experiencia del cliente":"Perfil predominante: Gestor de experiencia y clientes",
            "Marketing y estrategia":"Perfil predominante: Estratega comercial y marketing",
            "Operaciones":"Perfil predominante: Gestor de operaciones",
            "Liderazgo y talento humano":"Perfil predominante: Líder de equipos y talento humano"
        }
        if area_points:
            leading_area = max(area_points, key=area_points.get)
            profile = profile_map[leading_area]
        else:
            profile = "Perfil en desarrollo: requiere fortalecer criterios de decisión gerencial"
        if percent >= 80:
            performance = "Desempeño alto"
            interpretation = "Demuestra buen criterio para priorizar, analizar causas y decidir con orientación a resultados."
        elif percent >= 60:
            performance = "Desempeño medio"
            interpretation = "Presenta fundamentos gerenciales; conviene fortalecer análisis de datos, evaluación de alternativas y seguimiento."
        else:
            performance = "Desempeño por fortalecer"
            interpretation = "Se recomienda practicar decisiones basadas en evidencia, análisis de causas y evaluación de riesgos."
        st.metric("Resultado de la trivia", f"{points}/5 · {percent}%")
        st.subheader(profile)
        st.info(f"**{performance}.** {interpretation}")
        st.caption("La asignación de perfil y desempeño es una evaluación orientativa de esta trivia, no una certificación ni una evaluación laboral formal.")

st.divider()
st.caption("BUSINESS CHALLENGE AI · Herramienta académica de análisis y orientación de decisiones empresariales. Las recomendaciones son estimaciones orientativas y no sustituyen la evaluación profesional.")
