"""Motor analítico local: reglas KPI, tendencias descriptivas y detección estadística de valores atípicos."""
import pandas as pd
from scipy.stats import zscore
from modules.kpi_engine import find_column

def generate_consultation(kpis, company="Empresa analizada", sector="No especificado", period="No especificado", df=None, **kwargs):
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
    lines.append("\\n### Tipo de información / área identificada")
    area_labels={"revenue":"Finanzas y comercial","cost":"Finanzas","profit":"Finanzas","customers":"Comercial / clientes","satisfaction_mean":"Experiencia del cliente","employees_avg":"Talento humano","absenteeism_pct":"Talento humano","turnover_pct":"Talento humano","marketing_cost":"Marketing"}
    active=[label for key,label in area_labels.items() if kpis.get(key) is not None]
    lines.append("- Áreas detectadas por disponibilidad de indicadores: "+(", ".join(dict.fromkeys(active)) if active else "No clasificable con los campos reconocidos; revisar nombres y definición de columnas."))
    anomaly_items=[]
    if isinstance(df,pd.DataFrame):
        numeric_cols=df.select_dtypes(include="number")
        for col in numeric_cols.columns[:12]:
            series=pd.to_numeric(numeric_cols[col],errors="coerce").dropna()
            if len(series)>=10 and series.std(ddof=0)>0:
                scores=zscore(series, nan_policy="omit")
                count=int((abs(scores)>3).sum())
                if count:
                    anomaly_items.append((str(col),count,len(series)))
        if anomaly_items:
            lines.append("\\n### Valores atípicos (detección estadística exploratoria)")
            for col,count,total in anomaly_items[:4]:
                lines.append(f"- «{col}»: {count} observación(es) con |z-score| > 3 entre {total} valores numéricos válidos. Son puntos para revisión, no errores confirmados.")
                recommendations.append((f"Verificar los registros atípicos detectados en «{col}» contra la fuente y el contexto operacional.", "Media"))
        datecol=find_column(df,"date"); salescol=find_column(df,"revenue")
        if datecol and salescol:
            tmp=pd.DataFrame({"fecha":pd.to_datetime(df[datecol],errors="coerce"),"valor":pd.to_numeric(df[salescol],errors="coerce")}).dropna()
            monthly=tmp.groupby(tmp.fecha.dt.to_period("M").astype(str)).valor.sum().sort_index()
            if len(monthly)>=3:
                lines.append("\\n### Tendencia temporal observada")
                first=float(monthly.iloc[0]);last=float(monthly.iloc[-1])
                variation=((last/first)-1)*100 if first else None
                lines.append(f"- La serie mensual tiene {len(monthly)} periodos; entre el primer y último periodo agregado la variación es "+(f"{variation:.2f}%" if variation is not None else "no calculable (base inicial igual a cero)")+". No se interpreta como causalidad.")
                if variation is not None and variation<0:
                    recommendations.append(("Revisar los periodos y segmentos que explican la reducción observada en la serie mensual.", "Alta"))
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
