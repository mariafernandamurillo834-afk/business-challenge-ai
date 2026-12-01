PREGUNTAS = [
    {
        "pregunta": "¿Qué estado financiero muestra los activos, pasivos y patrimonio en una fecha determinada?",
        "opciones": ["Estado de resultados", "Estado de situación financiera", "Flujo de caja", "Presupuesto de ventas"],
        "correcta": "Estado de situación financiera"
    },
    {
        "pregunta": "¿Qué indicador permite evaluar la capacidad de cubrir obligaciones de corto plazo?",
        "opciones": ["Liquidez corriente", "Rotación de personal", "Participación de mercado", "Margen neto"],
        "correcta": "Liquidez corriente"
    },
    {
        "pregunta": "¿Cuál es el propósito principal de segmentar un mercado?",
        "opciones": ["Aumentar todos los precios", "Dividir clientes en grupos con características similares", "Eliminar la competencia", "Reducir la calidad"],
        "correcta": "Dividir clientes en grupos con características similares"
    },
    {
        "pregunta": "¿Qué busca la gestión de inventarios?",
        "opciones": ["Acumular la mayor cantidad posible", "Equilibrar disponibilidad y costo de mantener existencias", "Evitar medir la demanda", "Comprar sin planificación"],
        "correcta": "Equilibrar disponibilidad y costo de mantener existencias"
    },
    {
        "pregunta": "¿Qué práctica contribuye a mejorar el desempeño del talento humano?",
        "opciones": ["Evitar la retroalimentación", "No definir responsabilidades", "Capacitar y evaluar con criterios claros", "Ignorar el clima laboral"],
        "correcta": "Capacitar y evaluar con criterios claros"
    },
    {
        "pregunta": "¿Qué representa el punto de equilibrio?",
        "opciones": ["El nivel de ventas donde ingresos y costos totales son iguales", "La máxima utilidad posible", "El total de activos", "El presupuesto de publicidad"],
        "correcta": "El nivel de endeudamiento"
    }
]

# Corrección del texto de la respuesta correcta para la pregunta de punto de equilibrio.
PREGUNTAS[-1]["correcta"] = "El nivel de ventas donde ingresos y costos totales son iguales"

def evaluar_respuestas(respuestas):
    detalle = []
    aciertos = 0
    for indice, pregunta in enumerate(PREGUNTAS):
        respuesta = respuestas.get(indice)
        correcta = respuesta == pregunta["correcta"]
        aciertos += int(correcta)
        detalle.append({
            "pregunta": pregunta["pregunta"],
            "tu_respuesta": respuesta,
            "respuesta_correcta": pregunta["correcta"],
            "correcta": correcta
        })
    total = len(PREGUNTAS)
    porcentaje = round(aciertos / total * 100)
    return {"puntaje": aciertos, "total": total, "porcentaje": porcentaje, "detalle": detalle}
