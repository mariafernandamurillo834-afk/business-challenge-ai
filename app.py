import streamlit as st
import pandas as pd
import io
from datetime import datetime
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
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


def construir_informe_excel(df, archivo_nombre, rol, metrics, decision, hallazgos, acciones, kpis, enfoque):
    """Genera libro Excel con informe ejecutivo, diagnóstico, plan y datos fuente."""
    output = io.BytesIO()
    missing = df.isna().sum()
    total_cells = max(df.shape[0] * df.shape[1], 1)
    quality = pd.DataFrame({
        "Variable": df.columns.astype(str),
        "Tipo de dato": df.dtypes.astype(str).values,
        "Registros válidos": df.notna().sum().values,
        "Valores vacíos": missing.values,
        "Porcentaje vacío": (missing / max(len(df), 1) * 100).round(2).values,
        "Valores únicos": df.nunique(dropna=True).values
    })
    numeric = df.select_dtypes(include="number")
    stats = numeric.describe().transpose().reset_index().rename(columns={"index":"Variable"}).round(3) if not numeric.empty else pd.DataFrame({"Nota":["No se identificaron variables numéricas."]})
    executive = pd.DataFrame([
        ["Archivo analizado", archivo_nombre], ["Fecha del informe", datetime.now().strftime("%d/%m/%Y %H:%M")],
        ["Perfil gerencial", rol], ["Registros", len(df)], ["Variables", len(df.columns)],
        ["Completitud global (%)", round((1-df.isna().sum().sum()/total_cells)*100,2)],
        ["Ventas agregadas", metrics.get("sales")], ["Utilidad bruta", metrics.get("profit")],
        ["Margen bruto (%)", metrics.get("margin")], ["Satisfacción promedio", metrics.get("satisfaction")],
        ["Decisión recomendada", decision], ["Orientación del cargo", enfoque]
    ], columns=["Elemento","Resultado"])
    findings = pd.DataFrame({"Hallazgo": hallazgos or ["No se identificaron hallazgos específicos."]})
    action_plan = pd.DataFrame({"Prioridad":range(1,len(acciones)+1),"Acción recomendada":acciones,
        "Responsable (completar)":["Por asignar"]*len(acciones),"Fecha objetivo (completar)":["Por definir"]*len(acciones),"Estado":["Pendiente"]*len(acciones)})
    kpi_sheet = pd.DataFrame({"Indicador KPI":kpis,"Valor actual (completar)":["Por medir"]*len(kpis),
        "Meta (completar)":["Por definir"]*len(kpis),"Frecuencia":["Semanal/mensual"]*len(kpis)})
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        sheets = {
            "Resumen ejecutivo":executive, "Hallazgos":findings, "Plan de acción":action_plan,
            "Indicadores KPI":kpi_sheet, "Calidad de datos":quality,
            "Estadística descriptiva":stats, "Datos originales":df
        }
        for name, data in sheets.items():
            data.to_excel(writer, sheet_name=name, index=False, startrow=2)
        for name, ws in writer.book._sheets and [(s,writer.book[s]) for s in sheets]:
            ws["A1"] = "BUSINESS CHALLENGE AI | " + name.upper()
            ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
            ws["A1"].fill = PatternFill("solid", fgColor="243B53")
            ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=max(ws.max_column,2))
            ws.row_dimensions[1].height=26
            for cell in ws[3]:
                cell.font = Font(bold=True,color="FFFFFF")
                cell.fill = PatternFill("solid",fgColor="486581")
                cell.alignment = Alignment(wrap_text=True,vertical="center")
            ws.freeze_panes="A4"
            if ws.max_row >= 3:
                ws.auto_filter.ref=f"A3:{get_column_letter(ws.max_column)}{ws.max_row}"
            for col in range(1,ws.max_column+1):
                letter=get_column_letter(col)
                width=min(max(max((len(str(x.value)) for x in ws[letter] if x.value is not None),default=10)+2,14),55)
                ws.column_dimensions[letter].width=width
                for cell in ws[letter]:
                    cell.alignment=Alignment(vertical="top",wrap_text=True)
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
    excel_informe = construir_informe_excel(df, archivo.name, rol, metrics, decision, hallazgos, acciones, kpis, enfoque)
    st.download_button("📥 Descargar informe gerencial completo (Excel)", excel_informe,
                       file_name="Informe_Gerencial_BUSINESS_CHALLENGE_AI.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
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
st.caption("BUSINESS CHALLENGE AI · Herramienta académica de análisis y orientación de decisiones empresariales. Las recomendaciones son estimaciones orientativas y no sustituyen la evaluación profesional.")
