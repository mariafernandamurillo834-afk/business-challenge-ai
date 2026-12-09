"""Contenido de apoyo y aprendizaje empresarial; no aplica cuestionarios ni califica usuarios."""
SUPPORT_TOPICS={
    "Finanzas": "Apoya la lectura de ingresos, costos, utilidad y margen. Revisa si los costos crecen más rápido que las ventas; compara por producto o canal cuando existan esos datos. No concluyas rentabilidad sin validar la definición de costos e ingresos.",
    "Marketing": "Orienta la evaluación de campañas. Distingue alcance, interacción, leads, conversiones, ingresos atribuibles y costo. Para calcular ROI hacen falta retorno atribuible e inversión; likes por sí solos no demuestran ventas.",
    "Ventas": "Ayuda a interpretar metas, conversión, ticket promedio, volumen y comportamiento por segmento. Ante una brecha de ventas, analiza los componentes y el periodo comparable antes de proponer cambios de precio.",
    "Talento humano": "Apoya el seguimiento de dotación, ausentismo, rotación, productividad y clima, si esos datos existen. Trata los indicadores como señales de gestión y evita conclusiones sobre personas sin contexto.",
    "Operaciones": "Brinda una guía para tiempos, calidad, unidades, costos y cuellos de botella. Primero mide el proceso y localiza la etapa con mayor demora o reproceso antes de rediseñarlo.",
    "Liderazgo": "Promueve escucha activa, claridad de objetivos, retroalimentación constructiva y acuerdos de seguimiento. Identifica barreras de trabajo y acompaña al equipo con acciones concretas.",
    "Estrategia": "Apoya la definición de objetivos, supuestos, riesgos y métricas de seguimiento. Cuando hay incertidumbre, propone un piloto con criterio de éxito y de salida antes de escalar.",
    "Experiencia del cliente": "Ayuda a interpretar satisfacción, quejas, tiempos de atención y recurrencia. Segmenta por atributos disponibles y valida con evidencia las posibles causas de la experiencia."
}
def get_support(topic):
    return SUPPORT_TOPICS.get(topic, "Selecciona un tema para consultar orientación empresarial.")
