# CONTROL HORARIO

Aplicación Streamlit para procesar reportes de marcaciones ZKTeco de múltiples empleados con horarios individuales por día de la semana.

## Despliegue
- Repositorio: `mariafernandamurillo834-afk/business-challenge-ai`
- Archivo principal para esta app: `control_horario/app.py`
- Dependencias: `control_horario/requirements.txt`

Al crear la app en Streamlit Community Cloud, selecciona la rama `main` y el archivo principal `control_horario/app.py`.

## Uso
1. Carga el reporte de ZKTeco (.xlsx, .xls o .csv).
2. Configura cada estado como Inicio, Fin o Sin asignar.
3. Crea/edita la plantilla de horarios por empleado y día.
4. Carga la plantilla en la pestaña de procesamiento.
5. Calcula y revisa las jornadas, novedades y el resumen mensual.
6. Descarga el informe en Excel.

## Criterios
- Usa el ID de ZKTeco para asociar a cada empleado.
- No inventa marcaciones faltantes.
- Los estados no configurados requieren revisión.
- Los intervalos válidos se suman; los días incompletos quedan marcados para revisión.
- Las diferencias contra la programación son informativas y no constituyen liquidación legal de horas extras, recargos o nómina.

## Privacidad
Usa datos de prueba o anonimizados durante las pruebas. No publiques reportes con información personal de empleados en un repositorio público.
