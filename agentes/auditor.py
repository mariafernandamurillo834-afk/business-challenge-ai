def revisar_datos(df):
    """Identifica alertas sencillas de calidad, sin modificar los datos."""
    alertas = []
    if df.empty:
        alertas.append("El archivo no contiene registros.")
    if df.columns.duplicated().any():
        alertas.append("Hay nombres de columnas duplicados.")
    vacios = df.isna().sum()
    for columna, cantidad in vacios.items():
        if cantidad:
            porcentaje = cantidad / max(len(df), 1) * 100
            alertas.append(f"La columna '{columna}' tiene {cantidad} valores vacíos ({porcentaje:.1f}%).")
    duplicados = int(df.duplicated().sum())
    if duplicados:
        alertas.append(f"Se encontraron {duplicados} filas duplicadas.")
    return alertas
