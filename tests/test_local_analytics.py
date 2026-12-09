from modules.ai_engine import generate_consultation

def test_rule_engine_uses_calculated_metrics_without_api():
    result=generate_consultation(
        {"revenue":1000.0,"cost":900.0,"profit":100.0,"margin_pct":10.0,
         "growth_pct":-5.0,"satisfaction_mean":3.0,"missing_cells":2,"duplicate_rows":1},
        company="Empresa prueba",sector="Comercio",period="2026"
    )
    assert "Empresa prueba" in result
    assert "10.00%" in result
    assert "variación de ingresos" in result
    assert "Revisar estructura de costos" in result
    assert "llamadas" not in result.lower() or "externas" in result.lower()

def test_rule_engine_discloses_insufficient_metrics():
    result=generate_consultation({},company="Datos limitados")
    assert "No se identificaron indicadores estándar disponibles" in result
    assert "No se atribuye causalidad" in result
