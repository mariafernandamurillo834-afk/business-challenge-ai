# BUSINESS CHALLENGE AI

Plataforma Streamlit educativa para analítica empresarial, diagnóstico de indicadores, escenarios de decisión e identificación formativa de competencias gerenciales.

## Módulos funcionales
- **Dashboard ejecutivo:** métricas financieras/comerciales disponibles, alertas orientativas y gráficos.
- **Gestión de datos:** CSV y Excel, vista previa, diccionario de variables, alertas de nulos/duplicados, descargas de CSV y Excel procesados.
- **Diagnóstico por áreas:** finanzas, comercial, marketing, operaciones, talento humano y experiencia del cliente; indicadores solo cuando las columnas requeridas existen.
- **Simulador:** análisis de sensibilidad de precio, volumen y costos sobre una línea base observada.
- **Informe gerencial Word:** KPIs, metodología, diagnóstico por áreas, decisión sugerida, recomendaciones, estadísticas, gráficos, diccionario de datos y apéndice tabular limitado. El Excel procesado contiene todos los registros.
- **Trivia de competencias:** casos situacionales con scoring por área, retroalimentación, perfil formativo y descarga individual Word.

## Arquitectura
- `app.py`: entrypoint compatible con el deployment Streamlit Cloud actual.
- `streamlit_app.py`: UI y composición de tabs.
- `modules/kpi_engine.py`: normalización de variables y cálculos.
- `modules/data_validation.py`: validación de calidad.
- `modules/quiz_engine.py`: trivia y perfil de competencias.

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

## Publicar en Streamlit Community Cloud
La app se mantiene apuntando a `app.py`. Los commits a la rama conectada se despliegan automáticamente. Si el despliegue no se actualiza, revisar Manage app → Logs para el error real y reiniciar/reboot.

## Interpretación y límites
Los indicadores dependen de las columnas encontradas por alias; si la información requerida no está presente se muestra como no disponible. El umbral de margen 25% y satisfacción 3.5 usado en alertas es orientativo, no una norma universal del sector. El simulador es una sensibilidad determinista, no una predicción de demanda. Trivia/perfil es formativo, no una certificación ni evaluación laboral formal. La consultoría generativa OpenAI es opcional y requiere configurar `OPENAI_API_KEY` en Streamlit Cloud → Manage app → Settings → Secrets (por ejemplo, `OPENAI_API_KEY = "tu_clave"`). La clave no se almacena en el repositorio. Sin clave, las métricas, diagnósticos por reglas y reportes deterministas continúan disponibles. Las cifras se calculan en Python; el modelo solo interpreta la evidencia enviada.

## Privacidad
Utiliza archivos autorizados y anonimizados. No cargues información personal sensible o confidencial.
