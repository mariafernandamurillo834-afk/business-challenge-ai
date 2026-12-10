"""Asistente de preguntas sobre datasets usando cálculos locales. Sin APIs ni costos por consulta."""
import re
import unicodedata
import pandas as pd

def _norm(value):
    value=str(value).lower().strip()
    value="".join(ch for ch in unicodedata.normalize("NFKD",value) if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+"," ",value).strip()

def answer_file_question(df, question, company="Empresa analizada", sector="No especificado", period="No especificado", **kwargs):
    if not isinstance(df,pd.DataFrame) or df.empty:
        return "El archivo no contiene registros para analizar."
    q=_norm(question or "")
    if not q:return "Escribe una pregunta concreta sobre el archivo."
    rows=len(df)
    # Match the column most closely to terms appearing in the question.
    normalized={col:_norm(col) for col in df.columns}
    qwords=set(q.split())
    scored=[]
    aliases={"severidad":{"severidad","severity","critico","critica","alto","alta","riesgo"},"cvss":{"cvss","vulnerabilidad","puntuacion"},"estado remediacion":{"remediacion","remediado","resuelto","pendiente","parche"},"tiempo respuesta":{"respuesta","tiempo","minutos"},"vector ataque":{"vector","ataque"},"departamento":{"departamento","area","equipo"},"activo afectado":{"activo","sistema","servidor"},"control iso":{"control","iso","27001"}}
    for col,name in normalized.items():
        words=set(name.split())
        score=len(words&qwords)*3
        if name and name in q:score+=8
        for key,alias_words in aliases.items():
            if key in name:score+=len(alias_words&qwords)*2
        scored.append((score,col))
    scored.sort(key=lambda x:x[0],reverse=True)
    best_score,best_col=scored[0] if scored else (0,None)
    numeric=pd.to_numeric(df[best_col],errors="coerce") if best_col is not None else pd.Series(dtype=float)
    asks_count=any(word in q.split() for word in ["cuantos","cuantas","cantidad","total","numero","conteo","count"])
    asks_average=any(word in q for word in ["promedio","media","average","mean"])
    asks_sum=any(word in q for word in ["suma","sumatoria","total de","sumar"])
    asks_max=any(word in q for word in ["maximo","mayor","mas alto","mas alta","highest"])
    asks_min=any(word in q for word in ["minimo","menor","mas bajo","mas baja","lowest"])
    asks_distinct=any(word in q for word in ["unicos","distintos","diferentes","categorias","valores posibles"])
    asks_rate=any(word in q for word in ["porcentaje","proporcion","tasa"])
    if best_col is not None and best_score>=3:
        series=df[best_col]
        if asks_average and numeric.notna().any():
            return f"En la columna «{best_col}», el promedio calculado sobre {numeric.notna().sum():,} valores numéricos válidos es {numeric.mean():,.2f}."
        if asks_sum and numeric.notna().any():
            return f"La suma de «{best_col}» es {numeric.sum():,.2f}, calculada sobre {numeric.notna().sum():,} valores numéricos válidos."
        if asks_max and numeric.notna().any():
            idx=numeric.idxmax();return f"El valor máximo de «{best_col}» es {numeric.loc[idx]:,.2f} (registro índice {idx})."
        if asks_min and numeric.notna().any():
            idx=numeric.idxmin();return f"El valor mínimo de «{best_col}» es {numeric.loc[idx]:,.2f} (registro índice {idx})."
        if asks_distinct:
            vals=series.dropna().astype(str).unique().tolist()
            return f"«{best_col}» tiene {len(vals):,} valores distintos. Valores: "+", ".join(vals[:30])+("…" if len(vals)>30 else ".")
        if asks_count or asks_rate or series.dtype=="object":
            counts=series.astype(str).value_counts(dropna=False)
            if len(counts):
                value,count=counts.index[0],int(counts.iloc[0])
                if asks_rate:return f"En «{best_col}», la categoría más frecuente es «{value}»: {count:,} registros ({count/rows*100:.2f}% del total de {rows:,})."
                return f"En «{best_col}», la categoría más frecuente es «{value}» con {count:,} registros. Total de filas analizadas: {rows:,}."
    # Generic high-level overview and direct counts based on categorical values mentioned in question.
    matches=[]
    for col in df.columns:
        vals=df[col].dropna().astype(str).unique()
        for value in vals:
            v=_norm(value)
            q_expanded=q.replace("criticos","critico").replace("criticas","critica").replace("altos","alto").replace("altas","alta").replace("resueltos","resuelto").replace("resueltas","resuelta")
            if len(v)>=3 and (v in q_expanded or v.replace("critica","critico") in q_expanded):
                matches.append((col,value))
    if matches:
        mask=pd.Series(True,index=df.index)
        explanations=[]
        for col,value in matches[:3]:
            mask &= df[col].astype(str).map(_norm)==_norm(value)
            explanations.append(f"{col} = «{value}»")
        count=int(mask.sum())
        if asks_rate:return f"Los registros que cumplen "+", ".join(explanations)+f" son {count:,} de {rows:,} ({count/rows*100:.2f}%)."
        return f"Se encontraron {count:,} registros que cumplen "+", ".join(explanations)+f" (base total: {rows:,} filas)."
    if any(word in q for word in ["describe","resumen","que contiene","describe la base","informacion del archivo","cuantos registros","dimensiones"]):
        return f"La fuente «{company}» contiene {rows:,} filas y {len(df.columns):,} columnas. Campos: "+", ".join(map(str,df.columns))+". Puedo calcular promedio, suma, máximo, mínimo, frecuencias y conteos si preguntas por una columna concreta."
    if best_col is not None and best_score>=1:
        return f"Identifiqué la columna más cercana a tu pregunta: «{best_col}», pero la consulta no especifica una operación clara. Puedes preguntar por su promedio, suma, máximo, mínimo, valores distintos o frecuencia."
    return "No puedo determinar con precisión qué cálculo necesitas a partir de esta pregunta y los encabezados disponibles. Para evitar inventar una respuesta, menciona el campo y la operación, por ejemplo: «¿Cuántos registros tienen Severidad crítica?» o «¿Cuál es el promedio de Tiempo de respuesta?»."
