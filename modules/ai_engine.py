"""Consultor generativo: interpreta KPIs ya calculados; no recalcula ni inventa cifras."""
import json
from openai import OpenAI

def generate_consultation(kpis, company, sector, period, model="gpt-6.2-sol", api_key=None):
 if not api_key:
  raise RuntimeError("Falta configurar OPENAI_API_KEY en Streamlit Secrets.")
 evidence={"company":company,"sector":sector,"period":period,"calculated_kpis":kpis}
 instructions=("Actúa como consultor gerencial y analista de Business Intelligence. "
 "Analiza únicamente la evidencia numérica y variables del JSON recibido. "
 "No inventes cantidades, porcentajes, tendencias, causas confirmadas ni datos que no aparezcan. "
 "Separa claramente: hallazgos observados, hipótesis de causas que deben validarse, recomendaciones ordenadas por impacto/urgencia/viabilidad, "
 "acciones de corto plazo, responsables sugeridos, horizonte temporal e indicadores de seguimiento. "
 "Si un KPI es null, indica que no está disponible y qué campo se necesita. "
 "Explicita límites y no afirmes causalidad. Responde en español con títulos y lenguaje ejecutivo.")
 client=OpenAI(api_key=api_key,timeout=45.0,max_retries=1)
 response=client.responses.create(model=model,instructions=instructions,input=json.dumps(evidence,ensure_ascii=False,default=str))
 result=response.output_text
 if not result or not result.strip():raise RuntimeError("El modelo no devolvió contenido textual.")
 return result.strip()
