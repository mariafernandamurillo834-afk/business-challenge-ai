def resumir_datos(df):
    """Devuelve un resumen descriptivo básico del conjunto de datos."""
    resumen = {
        "Dimensiones": f"{df.shape[0]} filas y {df.shape[1]} columnas",
        "Columnas": ", ".join(map(str, df.columns)),
        "Tipos de datos": df.dtypes.astype(str).to_dict(),
        "Valores vacíos por columna": df.isna().sum().to_dict(),
    }
    numericas = df.select_dtypes(include="number")
    if not numericas.empty:
        resumen["Estadísticas de variables numéricas"] = numericas.describe().round(2)
    return resumen
