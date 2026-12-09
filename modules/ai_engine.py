"""Consultor analítico determinista basado exclusivamente en KPIs calculados localmente."""

def generate_consultation(kpis, company="Empresa analizada", sector="No especificado", period="No especificado", **kwargs):
    lines=[f"## Diagnóstico analítico · {company}",f"Sector: {sector} · Periodo: {period}","", "### Hallazgos calculados"]
    found=0
    def show(label,key,unit=""):
        nonlocal found
        value=kpis.get(key)
        if value is not None:
            lines.append(f"- **{label}:** {value:,.2f}{unit}. Resultado calculado desde la fuente cargada.")
            found+=1
    show("Ingresos","revenue"," COP");show("Costos","cost"," COP");show("Utilidad","profit"," COP");show("Margen","margin_pct","%")
    show("Crecimiento","growth_pct","%");show("Satisfacción promedio","satisfaction_mean");show("Conversión","conversion_pct","%");show("Ausentismo","absenteeism_pct","%");show("Rotación","turnover_pct","%")
    lines.append("\n### Interpretación mediante reglas")
    recommendations=[]
    margin=kpis.get("margin_pct")
    if margin is not None:
        if margin<0: lines.append("- El margen es negativo: el costo identificado supera los ingresos/utilidad según la métrica disponible.");recommendations.append(("Revisar composición de costos y definición de utilidad sobre los registros fuente.","Alta"))
        elif margin<25: lines.append("- El margen está por debajo del umbral orientativo interno de 25%; no constituye una referencia universal del sector.");recommendations.append(("Desglosar margen por producto, canal o segmento disponible para localizar variaciones.","Alta"))
        else:lines.append("- El margen calculado es igual o superior al umbral orientativo de 25%; monitorear su evolución por periodo comparable.")
    growth=kpis.get("growth_pct")
    if growth is not None:
        if growth<0:lines.append("- La variación de ingresos entre periodos comparados es negativa.");recommendations.append(("Comparar las categorías y canales disponibles entre los periodos que contribuyen a la caída.","Alta"))
        else:lines.append("- La variación de ingresos calculada no es negativa entre los periodos comparados.")
    satisfaction=kpis.get("satisfaction_mean")
    if satisfaction is not None:
        if satisfaction<3.5:lines.append("- La satisfacción media es inferior a 3.5 en la escala observada (umbral orientativo). ");recommendations.append(("Segmentar las respuestas de satisfacción por atributos disponibles y validar los focos de menor puntuación.","Alta"))
        else:lines.append("- La satisfacción media es 3.5 o superior en la escala observada.")
    if kpis.get("missing_cells",0):
        lines.append(f"- Se contabilizan {kpis['missing_cells']:,} celdas vacías en el conjunto.");recommendations.append(("Revisar los campos con mayor porcentaje de valores ausentes antes de profundizar el diagnóstico.","Media"))
    if kpis.get("duplicate_rows",0):
        lines.append(f"- Se detectan {kpis['duplicate_rows']:,} filas duplicadas exactas.");recommendations.append(("Verificar duplicados contra la clave de negocio antes de depurar registros.","Media"))
    if found==0:lines.append("- No se identificaron indicadores estándar disponibles. No hay evidencia suficiente para conclusiones de negocio; revisar nombres y significado de columnas.")
    lines.append("\n### Recomendaciones y acciones")
    if not recommendations:recommendations.append(("Definir línea base de los indicadores disponibles y observarlos en periodos comparables.","Media"))
    for idx,(action,priority) in enumerate(recommendations[:5],1):lines.append(f"{idx}. {action} **Prioridad:** {priority}. **Seguimiento:** indicador fuente relacionado, comparado con la línea base.")
    lines.append("\n### Límites del análisis\nLos hallazgos son descriptivos y se derivan de los KPI suministrados. No se atribuye causalidad ni se completan datos faltantes mediante estimaciones.")
    return "\n".join(lines)
