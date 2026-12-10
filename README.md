# BUSINESS CHALLENGE AI

Plataforma Streamlit para análisis empresarial basado en datos, indicadores, escenarios de decisión e identificación formativa de competencias gerenciales.

## Módulos funcionales
- **Dashboard ejecutivo:** KPIs disponibles, alertas orientativas y gráficos.
- **Gestión de datos:** CSV y Excel, vista previa, diccionario, alertas de calidad y descargas.
- **Diagnóstico por áreas:** finanzas, comercial, marketing, operaciones, talento humano y experiencia del cliente; calcula métricas solo cuando están disponibles las columnas requeridas.
- **Simulador:** sensibilidad de precio, volumen y costos sobre una línea base observada.
- **Informes automáticos:** Word ejecutivo y Excel con dashboard, datos, indicadores, conclusiones/recomendaciones y plan de acción.
- **Chat IA sobre el archivo:** responde preguntas puntuales fundamentadas en el contenido de la fuente cargada mediante OpenAI API (requiere configurar `OPENAI_API_KEY`; puede generar cargos según uso).\n- **Consultor analítico local:** interpretación determinista por reglas, sin llamadas externas.
- **Trivia de competencias:** scoring formativo por área, retroalimentación y descarga individual Word.

## Arquitectura
- `app.py`: entrypoint Streamlit.
- `streamlit_app.py`: interfaz y composición de vistas.
- `modules/kpi_engine.py`: normalización de variables y cálculos.
- `modules/ai_engine.py`: reglas deterministas para diagnóstico y recomendaciones.\n- `modules/file_qa.py`: chat de preguntas y respuestas sobre el dataset mediante OpenAI API.
- `modules/data_validation.py`: validación de calidad.
- `modules/report_generator.py`: creación de DOCX y XLSX.


## Ejecutar localmente
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Pruebas
```bash
pip install pytest
pytest -q
```

## Despliegue Streamlit Community Cloud
La app está configurada para ejecutarse desde `app.py`. Los commits en la rama conectada se despliegan automáticamente. Si hay errores, revisar Manage app → Logs.

## Interpretación y límites
Los indicadores dependen de las columnas encontradas por alias. Si falta la información requerida, el indicador se informa como no disponible; no se generan valores de sustitución. Los umbrales de margen 25% y satisfacción 3.5 son orientativos y no normas universales. El simulador es un análisis de sensibilidad determinista, no una predicción de demanda. Las interpretaciones y recomendaciones son descriptivas, no prueban causalidad. El perfil de competencias es formativo y no una certificación o evaluación laboral formal.

## Privacidad
Utiliza archivos autorizados y anonimizados. No cargues información personal sensible o confidencial.
