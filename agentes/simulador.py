import pandas as pd
import unicodedata
import re

def _norm(value):
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "", value)

ALIASES = {
    "sales": ["ventasnetascop", "ventasnetas", "ventas", "ingresos", "totalventas", "revenue"],
    "units": ["unidades", "cantidad", "units", "cantidadvendida"],
    "price": ["preciounitariocop", "preciounitario", "precio"],
    "unit_cost": ["costounitariocop", "costounitario"],
    "total_cost": ["costototalcop", "costototal", "costos"],
    "profit": ["utilidadbrutacop", "utilidadbruta", "utilidad", "beneficio", "profit"],
    "channel": ["canal", "canalventa", "medio"],
    "satisfaction": ["satisfaccion1a5", "satisfaccion", "calificacion", "rating"],
}

def _find_column(df, key):
    normalized = {_norm(c): c for c in df.columns}
    for alias in ALIASES[key]:
        if alias in normalized:
            return normalized[alias]
    for normalized_name, original in normalized.items():
        if any(alias in normalized_name for alias in ALIASES[key]):
            return original
    return None

def analizar_empresa(df):
    """Calcula indicadores a partir de columnas reconocidas e informa sus límites."""
    result = {"rows": int(len(df)), "columns": int(len(df.columns)), "missing": int(df.isna().sum().sum()),
              "sales": None, "cost": None, "profit": None, "margin": None,
              "units": None, "satisfaction": None, "channel_concentration": None,
              "top_channel": None, "recognized": []}
    sales_col, units_col, price_col = _find_column(df, "sales"), _find_column(df, "units"), _find_column(df, "price")
    cost_col, unit_cost_col = _find_column(df, "total_cost"), _find_column(df, "unit_cost")
    profit_col, satisfaction_col, channel_col = _find_column(df, "profit"), _find_column(df, "satisfaction"), _find_column(df, "channel")
    if sales_col:
        result["sales"] = float(pd.to_numeric(df[sales_col], errors="coerce").fillna(0).sum())
        result["recognized"].append(str(sales_col))
    elif units_col and price_col:
        result["sales"] = float((pd.to_numeric(df[units_col], errors="coerce").fillna(0) * pd.to_numeric(df[price_col], errors="coerce").fillna(0)).sum())
        result["recognized"].extend([str(units_col), str(price_col)])
    if cost_col:
        result["cost"] = float(pd.to_numeric(df[cost_col], errors="coerce").fillna(0).sum())
        result["recognized"].append(str(cost_col))
    elif units_col and unit_cost_col:
        result["cost"] = float((pd.to_numeric(df[units_col], errors="coerce").fillna(0) * pd.to_numeric(df[unit_cost_col], errors="coerce").fillna(0)).sum())
        result["recognized"].extend([str(units_col), str(unit_cost_col)])
    if profit_col:
        result["profit"] = float(pd.to_numeric(df[profit_col], errors="coerce").fillna(0).sum())
        result["recognized"].append(str(profit_col))
    elif result["sales"] is not None and result["cost"] is not None:
        result["profit"] = result["sales"] - result["cost"]
    if result["sales"] and result["profit"] is not None:
        result["margin"] = result["profit"] / result["sales"] * 100
    if units_col:
        result["units"] = float(pd.to_numeric(df[units_col], errors="coerce").fillna(0).sum())
        result["recognized"].append(str(units_col))
    if satisfaction_col:
        values = pd.to_numeric(df[satisfaction_col], errors="coerce").dropna()
        if not values.empty:
            result["satisfaction"] = float(values.mean())
            result["recognized"].append(str(satisfaction_col))
    if channel_col and sales_col:
        grouped = df.assign(_sales=pd.to_numeric(df[sales_col], errors="coerce").fillna(0)).groupby(channel_col)["_sales"].sum()
        if result["sales"] and not grouped.empty:
            result["channel_concentration"] = float(grouped.max() / result["sales"])
            result["top_channel"] = str(grouped.idxmax())
            result["recognized"].append(str(channel_col))
    return result

def crear_reto(df, rol):
    m = analizar_empresa(df)
    if m["margin"] is not None and m["margin"] < 35:
        tipo, title = "rentabilidad", "Defender el margen de rentabilidad"
        context = f"El margen bruto calculado con el archivo es {m['margin']:.1f}%. La empresa debe mejorar su rentabilidad sin perder clientes."
        mission = "Elige una medida para recuperar margen y explica cómo evitarías perjudicar las ventas."
        options = [
            {"id":"pricing","label":"Revisar precios y ajustar selectivamente los productos de menor margen","sales":-0.02,"margin":0.035,"satisfaction":-0.05,"score":95,"why":"Protege el margen con un ajuste moderado y selectivo."},
            {"id":"operations","label":"Negociar con proveedores y reducir desperdicios operativos","sales":0.00,"margin":0.04,"satisfaction":0.00,"score":100,"why":"Ataca el costo sin depender de subir precios."},
            {"id":"discount","label":"Lanzar descuentos generales para aumentar volumen","sales":0.10,"margin":-0.055,"satisfaction":0.03,"score":35,"why":"Puede aumentar volumen, pero agrava la presión sobre el margen."}
        ]
    elif m["satisfaction"] is not None and m["satisfaction"] < 3.7:
        tipo, title = "clientes", "Recuperar la satisfacción de los clientes"
        context = f"La satisfacción promedio observada es {m['satisfaction']:.2f} sobre 5. La experiencia del cliente requiere atención."
        mission = "Selecciona una intervención que mejore la experiencia sin comprometer la sostenibilidad financiera."
        options = [
            {"id":"service","label":"Capacitar al equipo y establecer seguimiento de quejas y tiempos de respuesta","sales":0.035,"margin":-0.008,"satisfaction":0.45,"score":100,"why":"Mejora la experiencia y puede fortalecer recompra."},
            {"id":"discount","label":"Ofrecer descuentos masivos para compensar las inconformidades","sales":0.06,"margin":-0.04,"satisfaction":0.08,"score":45,"why":"El descuento no resuelve necesariamente la causa del problema."},
            {"id":"operations","label":"Rediseñar el proceso de entrega y atención de pedidos","sales":0.025,"margin":0.005,"satisfaction":0.30,"score":90,"why":"Corrige fricciones operativas que afectan la experiencia."}
        ]
    elif m["channel_concentration"] is not None and m["channel_concentration"] > 0.65:
        tipo, title = "canales", "Reducir la dependencia de un canal de ventas"
        context = f"El canal {m['top_channel']} concentra {m['channel_concentration']*100:.1f}% de las ventas registradas. La empresa está expuesta a depender demasiado de un solo canal."
        mission = "Diversifica la captación de clientes sin abandonar el canal que hoy funciona."
        options = [
            {"id":"marketing","label":"Probar campañas pequeñas en dos canales alternativos y medir conversiones","sales":0.07,"margin":-0.015,"satisfaction":0.05,"score":100,"why":"Diversifica con pruebas medibles y presupuesto controlado."},
            {"id":"discount","label":"Concentrar más descuentos en el canal que ya lidera","sales":0.08,"margin":-0.04,"satisfaction":0.02,"score":35,"why":"Puede elevar ventas a corto plazo, pero mantiene la dependencia."},
            {"id":"partnership","label":"Crear alianzas comerciales y un programa de referidos","sales":0.045,"margin":-0.008,"satisfaction":0.08,"score":90,"why":"Abre fuentes adicionales de clientes con inversión moderada."}
        ]
    else:
        tipo, title = "crecimiento", "Acelerar el crecimiento rentable"
        sales_text = f"\u0024{m['sales']:,.0f}" if m["sales"] is not None else "no disponible"
        margin_text = f"{m['margin']:.1f}%" if m["margin"] is not None else "no disponible"
        context = f"El archivo registra ventas por {sales_text} y un margen bruto de {margin_text}. La empresa busca crecer sin sacrificar su rentabilidad."
        mission = "Selecciona una estrategia de crecimiento y evalúa el equilibrio entre ventas, margen y satisfacción."
        options = [
            {"id":"marketing","label":"Invertir en campañas segmentadas y medir el retorno por canal","sales":0.08,"margin":-0.012,"satisfaction":0.08,"score":100,"why":"Impulsa ventas con medición y segmentación."},
            {"id":"discount","label":"Aplicar descuentos amplios para aumentar rápidamente el volumen","sales":0.12,"margin":-0.045,"satisfaction":0.02,"score":55,"why":"Aumenta volumen, pero reduce margen y puede acostumbrar al cliente a promociones."},
            {"id":"service","label":"Mejorar la experiencia posventa y activar recompra y referidos","sales":0.045,"margin":-0.008,"satisfaction":0.30,"score":90,"why":"Busca crecimiento más sostenible mediante fidelización."}
        ]
    return {"tipo":tipo,"titulo":title,"contexto":context,"mision":mission,"rol":rol,"indicadores":m,"opciones":options}

def simular_consecuencia(metrics, option):
    sales, profit = metrics.get("sales"), metrics.get("profit")
    margin, satisfaction = metrics.get("margin"), metrics.get("satisfaction")
    result = {"sales_before":sales,"profit_before":profit,"margin_before":margin,"satisfaction_before":satisfaction,
              "sales_after":None,"profit_after":None,"margin_after":None,"satisfaction_after":None}
    if sales is not None:
        new_sales = sales * (1 + option["sales"])
        old_margin_rate = (margin or 0) / 100
        new_margin_rate = max(0, min(0.95, old_margin_rate + option["margin"]))
        new_profit = new_sales * new_margin_rate
        result.update({"sales_after":new_sales,"profit_after":new_profit,"margin_after":new_margin_rate*100})
    if satisfaction is not None:
        result["satisfaction_after"] = max(1, min(5, satisfaction + option["satisfaction"]))
    result.update({"score":option["score"],"explanation":option["why"],"sales_change_pct":option["sales"]*100})
    return result
