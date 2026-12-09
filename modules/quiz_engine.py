"""Motor de trivia empresarial con scoring por competencias, formativo."""
QUESTIONS=[
 {"area":"Finanzas","difficulty":"Intermedio","q":"El margen bruto cae mientras las ventas aumentan. ¿Qué examinar primero?","opts":["Reducir indiscriminadamente personal","Desglosar costo y contribución por producto/canal","Aumentar descuentos sin revisión"],"correct":1,"why":"El análisis segmentado ayuda a identificar dónde se deteriora la contribución."},
 {"area":"Marketing","difficulty":"Intermedio","q":"Una campaña registra gasto, pero no se conoce el ingreso atribuible. ¿Qué falta para calcular ROI?","opts":["Solo el número de likes","Ingresos atribuibles y costos de campaña","El nombre del responsable"],"correct":1,"why":"ROI necesita beneficio/retorno atribuible y la inversión/costo de campaña."},
 {"area":"Ventas","difficulty":"Básico","q":"El equipo está por debajo de la meta. ¿Cuál es la respuesta inicial más informativa?","opts":["Comparar conversión, ticket, volumen y segmentos frente a la meta","Cambiar todos los precios inmediatamente","Culpar al equipo"],"correct":0,"why":"Diagnosticar componentes de la brecha permite seleccionar una intervención adecuada."},
 {"area":"Liderazgo","difficulty":"Intermedio","q":"Un equipo está desmotivado y el desempeño cae. ¿Qué conviene hacer?","opts":["Escuchar, diagnosticar obstáculos y pactar objetivos con seguimiento","Sancionar de inmediato a todo el equipo","Ignorar la situación"],"correct":0,"why":"La retroalimentación y el diagnóstico de barreras preceden a una acción de gestión responsable."},
 {"area":"Talento humano","difficulty":"Intermedio","q":"Para calcular rotación del personal, ¿qué conjunto es necesario?","opts":["Ventas totales solamente","Retiros y promedio de empleados durante un periodo definido","Satisfacción de clientes"],"correct":1,"why":"La tasa requiere salidas y población laboral promedio dentro de un periodo."},
 {"area":"Operaciones","difficulty":"Intermedio","q":"Las entregas se retrasan. ¿Qué enfoque es más útil?","opts":["Mapear proceso, medir tiempos y ubicar cuellos de botella","Añadir costos sin medir","Cambiar el proceso completo sin evidencia"],"correct":0,"why":"La medición del flujo identifica causas operativas antes de diseñar mejoras."},
 {"area":"Estrategia","difficulty":"Avanzado","q":"Una iniciativa promete alto crecimiento pero usa presupuesto limitado. ¿Cómo validarla?","opts":["Escalar de inmediato","Diseñar piloto, supuestos, métricas y criterio de salida","Ignorar los riesgos"],"correct":1,"why":"Un piloto reduce incertidumbre y permite decidir con evidencia."},
 {"area":"Decisiones","difficulty":"Avanzado","q":"Los datos tienen valores faltantes relevantes. ¿Qué debe hacer quien decide?","opts":["Tratar faltantes como cero sin analizar","Declarar limitaciones, validar fuente y analizar sensibilidad","Ocultar las celdas"],"correct":1,"why":"La calidad y las limitaciones de la evidencia deben transparentarse."}
]
PROFILES=[
 (0.85,"Líder gerencial","Integra perspectivas y muestra decisiones fundamentadas."),
 (0.65,"Analista estratégico","Interpreta alternativas y criterios, con oportunidades de profundización."),
 (0.40,"Gestor operativo","Se orienta a ejecutar acciones; fortalece la evaluación estratégica."),
 (0.00,"Analista en formación","Puede desarrollar fundamentos mediante práctica y retroalimentación.")
]
def evaluate(answers):
 details=[]; scores={}
 correct=0
 for i,question in enumerate(QUESTIONS):
  chosen=answers.get(i)
  ok=chosen==question["correct"]
  correct+=int(ok)
  scores[question["area"]]=scores.get(question["area"],0)+int(ok)
  details.append({"question":question["q"],"area":question["area"],"chosen":chosen,"correct_index":question["correct"],"is_correct":ok,"explanation":question["why"],"difficulty":question["difficulty"]})
 percent=correct/len(QUESTIONS)
 profile=next(label for threshold,label,_ in PROFILES if percent>=threshold)
 description=next(desc for threshold,label,desc in PROFILES if label==profile)
 strengths=[area for area,score in scores.items() if score>=1]
 weak=[area for area,score in scores.items() if score==0]
 return {"score":correct,"total":len(QUESTIONS),"percent":round(percent*100),"profile":profile,"description":description,"details":details,"competency_scores":scores,"strengths":strengths,"improvement_areas":weak}
