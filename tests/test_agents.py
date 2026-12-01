import pandas as pd
from agentes.auditor import revisar_datos
from agentes.estratega import generar_escenario
from agentes.evaluador import PREGUNTAS, evaluar_respuestas

def test_auditor_detecta_vacios():
    df = pd.DataFrame({"ventas": [10, None, 12]})
    assert any("vacíos" in alerta for alerta in revisar_datos(df))

def test_escenario_tiene_campos():
    escenario = generar_escenario("Dirección general")
    assert {"titulo", "contexto", "mision", "indicadores"} <= set(escenario)

def test_evaluador_califica_respuestas_correctas():
    respuestas = {i: pregunta["correcta"] for i, pregunta in enumerate(PREGUNTAS)}
    resultado = evaluar_respuestas(respuestas)
    assert resultado["puntaje"] == resultado["total"]
    assert resultado["porcentaje"] == 100
