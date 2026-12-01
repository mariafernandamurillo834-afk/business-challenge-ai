import random

ESCENARIOS = [
    {
        "titulo": "Caída de ventas y presión competitiva",
        "contexto": "La empresa registra una disminución de ventas durante los últimos dos periodos y un competidor lanzó una oferta agresiva.",
        "mision": "Proponer una respuesta que recupere ventas sin destruir el margen de rentabilidad.",
        "indicadores": "Ventas, margen bruto, tasa de conversión, recompra y costo de adquisición."
    },
    {
        "titulo": "Aumento de costos operativos",
        "contexto": "Los costos de operación aumentaron y la gerencia necesita proteger la rentabilidad sin deteriorar la calidad.",
        "mision": "Identificar eficiencias y priorizar acciones para controlar costos.",
        "indicadores": "Costo unitario, margen operativo, productividad, desperdicio y nivel de servicio."
    },
    {
        "titulo": "Inventario con baja rotación",
        "contexto": "Una parte del inventario permanece almacenada por más tiempo del esperado y compromete capital de trabajo.",
        "mision": "Diseñar una estrategia para mejorar la rotación y evitar quiebres de stock.",
        "indicadores": "Rotación, días de inventario, nivel de agotados, ventas y capital de trabajo."
    },
    {
        "titulo": "Rotación de personal y servicio al cliente",
        "contexto": "La empresa observa ausentismo y rotación de colaboradores, con posibles efectos en la experiencia del cliente.",
        "mision": "Proponer acciones para fortalecer el equipo y sostener la calidad del servicio.",
        "indicadores": "Rotación, ausentismo, satisfacción, productividad y tiempo de atención."
    },
    {
        "titulo": "Lanzamiento de un nuevo producto",
        "contexto": "La organización estudia lanzar un producto, pero cuenta con presupuesto limitado y necesita validar la demanda.",
        "mision": "Definir cómo probar el mercado y asignar recursos con criterios medibles.",
        "indicadores": "Demanda, margen de contribución, conversión, costo de campaña y satisfacción."
    }
]

def generar_escenario(rol, df=None):
    """Selecciona un escenario educativo y adapta el énfasis al rol elegido."""
    escenario = random.choice(ESCENARIOS).copy()
    escenario["contexto"] += f" Tu perspectiva principal será la de {rol.lower()}."
    if df is not None:
        escenario["contexto"] += f" Para sustentar tu decisión cuentas con un archivo de {len(df)} registros y {len(df.columns)} variables."
    return escenario
