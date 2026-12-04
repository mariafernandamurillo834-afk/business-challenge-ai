import re
import unicodedata


def _normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9 ]+", " ", texto.lower()).strip()


def _cop(valor):
    return "No disponible" if valor is None else f"COP {valor:,.0f}"


def responder_duda(pregunta, df=None, metrics=None, rol=None):
    """Asistente académico sin API ni servicios de pago; responde mediante reglas y FAQ."""
    q = _normalizar(pregunta)
    m = metrics or {}

    if any(x in q for x in ["hola", "buenas", "buenos dias", "buenas tardes", "buenas noches"]):
        return "¡Hola! 👋 Soy el asistente gratuito de BUSINESS CHALLENGE AI. Puedo explicarte el simulador, sus indicadores y los datos que cargaste. Pregúntame, por ejemplo: «¿qué son las ventas?» o «¿cómo funciona el reto?»."

    if any(x in q for x in ["objetivo", "para que sirve", "proposito"]):
        return "El objetivo del simulador es practicar la toma de decisiones empresariales. Analizas datos, asumes un rol directivo, eliges una estrategia y observas consecuencias estimadas; luego respondes una trivia y recibes un perfil gerencial. Es una herramienta educativa, no una predicción real."

    if any(x in q for x in ["como funciona", "como se usa", "paso a paso", "como realizar", "como hacer la simulacion"]):
        return "Puedes usarlo así:\n1. Escribe tu nombre o alias y selecciona un rol.\n2. Carga un archivo CSV o Excel (.xlsx) con datos empresariales.\n3. Revisa la vista previa, los indicadores y el diagnóstico de calidad.\n4. Pulsa «Generar mi desafío».\n5. Lee el contexto y la misión del reto.\n6. Elige una estrategia y justifica tu decisión.\n7. Aplica la decisión para ver el escenario estimado.\n8. Responde la trivia y consulta tu perfil gerencial.\n9. Descarga el informe de resultados."

    if any(x in q for x in ["rol", "cargo directivo", "direccion general", "marketing", "financiera", "operaciones", "talento humano"]):
        return "Los roles disponibles son Dirección general, Dirección financiera, Dirección de marketing, Dirección de operaciones y Dirección de talento humano. Cada rol representa una perspectiva diferente para analizar el reto y priorizar decisiones."

    if any(x in q for x in ["ventas", "ingresos", "revenue"]):
        return "Ventas representan el valor monetario de los productos o servicios vendidos. " + (f"En el archivo cargado, las ventas reconocidas suman {_cop(m.get('sales'))}." if m.get("sales") is not None else "Todavía no se calcularon: carga datos con una columna de ventas o con unidades y precio unitario.")

    if any(x in q for x in ["utilidad", "beneficio", "ganancia", "profit"]):
        return "La utilidad bruta es la diferencia entre ventas y costos reconocidos (o la suma de la columna de utilidad si existe). " + (f"En tu archivo se calcula como {_cop(m.get('profit'))}." if m.get("profit") is not None else "No está disponible con las columnas reconocidas.")

    if any(x in q for x in ["margen", "rentabilidad"]):
        return "El margen bruto indica qué porcentaje de las ventas queda como utilidad bruta: utilidad bruta ÷ ventas × 100. " + (f"El margen calculado para el archivo es {m.get('margin'):.1f}%." if m.get("margin") is not None else "No se pudo calcular porque faltan ventas o utilidad/costos reconocibles.")

    if any(x in q for x in ["satisfaccion", "clientes", "calificacion"]):
        return "La satisfacción del cliente es una medida de la experiencia percibida, usualmente en una escala de 1 a 5 en este simulador. " + (f"El promedio de tu archivo es {m.get('satisfaction'):.2f}/5." if m.get("satisfaction") is not None else "No se encontró una columna de satisfacción reconocible.")

    if any(x in q for x in ["canal", "medio de venta"]):
        if m.get("top_channel") is not None and m.get("channel_concentration") is not None:
            return f"El canal con mayor participación registrada es {m.get('top_channel')}, que concentra {m.get('channel_concentration')*100:.1f}% de las ventas. El simulador usa este dato para detectar posible dependencia de un canal."
        return "Los canales son medios por los que la empresa vende (por ejemplo, tienda, WhatsApp o Instagram). Para analizarlos, el archivo debe incluir columnas de canal y ventas."

    if any(x in q for x in ["archivo", "datos", "base de datos", "registros", "filas", "columnas"]):
        if df is not None:
            return f"Tu archivo cargado contiene {len(df):,} registros y {len(df.columns)} variables. Columnas: " + ", ".join(map(str, df.columns)) + f". Hay {int(df.isna().sum().sum()):,} celdas vacías."
        return "Puedes cargar un archivo CSV o Excel (.xlsx). Para esta actividad sirven datos de ventas, inventario, clientes, costos o personal. El simulador muestra registros, variables y celdas vacías."

    if any(x in q for x in ["reto", "escenario", "desafio"]):
        return "El reto empresarial se genera a partir de los indicadores que el sistema logra reconocer en tu archivo. Puede enfocarse en rentabilidad, satisfacción de clientes, dependencia de canales o crecimiento. Luego comparas alternativas de decisión."

    if any(x in q for x in ["puntaje", "perfil", "evaluacion", "trivia"]):
        return "El perfil gerencial combina el puntaje de la decisión (40%) y el resultado de la trivia de conocimientos (60%). Al finalizar, el sistema presenta el perfil y permite descargar un informe CSV."

    if any(x in q for x in ["gratis", "costo", "pago", "valor", "api"]):
        return "Este asistente funciona mediante reglas locales dentro de la aplicación: no usa una API externa, no necesita API Key ni genera cobros por uso. Su alcance es responder preguntas frecuentes y explicar indicadores conocidos; no tiene la capacidad generativa abierta de un modelo de lenguaje."

    return "Puedo ayudarte con dudas sobre el objetivo y los pasos del simulador, roles directivos, ventas, utilidad, margen, satisfacción, canales, archivo de datos, retos y evaluación. Como este asistente es gratuito y funciona con respuestas programadas, no comprende preguntas fuera de esos temas como lo haría una IA generativa. Intenta formular tu duda con uno de esos temas."
