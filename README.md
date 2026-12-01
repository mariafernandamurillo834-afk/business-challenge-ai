# BUSINESS CHALLENGE AI

Simulador educativo de decisiones empresariales desarrollado con Python y Streamlit.

## Funcionalidades
- Carga de archivos CSV y Excel (.xlsx).
- Vista previa, resumen descriptivo y revisión básica de calidad.
- Identificación de indicadores cuando reconoce columnas de ventas, costos, utilidad, unidades, canales y satisfacción.
- Generación de desafíos según los indicadores disponibles en el archivo.
- Selección de estrategias empresariales y simulación didáctica de sus posibles consecuencias.
- Trivia de conocimientos y perfil gerencial combinado.
- Descarga de un resumen de resultados.

## Ejecutar localmente
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Publicar en Streamlit Community Cloud
1. Entra a https://share.streamlit.io/
2. Conecta GitHub y selecciona este repositorio.
3. Selecciona la rama `main`.
4. Indica `app.py` como archivo principal.
5. Pulsa Deploy. Los nuevos commits en la rama conectada se despliegan automáticamente.

## Datos y límites de la simulación
La aplicación reconoce nombres de columnas habituales en español e inglés. Los indicadores que no puedan calcularse se muestran como no disponibles. Los impactos de cada decisión son supuestos pedagógicos para comparar alternativas; no son predicciones ni cambios sobre los datos originales.

Usa datos de prueba o anonimizados. No cargues información personal, confidencial o sensible. La herramienta es educativa y no sustituye asesoría profesional.
