import io
import pandas as pd
from docx import Document
from openpyxl import load_workbook
from modules.report_generator import generate_word_report, generate_excel_report
from modules.kpi_engine import calculate_kpis

def sample():
    return pd.DataFrame({
        "Fecha":pd.date_range("2026-01-01",periods=1000,freq="D"),
        "Producto":["Artículo A","Artículo B"]*500,
        "Ventas netas":[1000.0,1500.0]*500,
        "Costo total":[700.0,900.0]*500,
        "ID cliente":[f"C{i%80:03}" for i in range(1000)],
        "Canal":["Tienda","Web"]*500,
        "Satisfacción":[4.0,3.5]*500
    })

def test_word_report_validates_and_contains_full_dataset():
    df=sample(); k=calculate_kpis(df)
    content=generate_word_report(df,"sample.xlsx","Empresa demo","Comercio","2026",k,[])
    assert content[:2]==b"PK"
    doc=Document(io.BytesIO(content))
    text="\n".join(p.text for p in doc.paragraphs)
    assert "1000" in text or "1,000" in text
    assert any("Conclusiones" in p.text for p in doc.paragraphs)

def test_excel_report_has_required_sheets_and_all_rows():
    df=sample(); k=calculate_kpis(df)
    content=generate_excel_report(df,"sample.xlsx","Empresa demo","Comercio","2026",k)
    assert content[:2]==b"PK"
    wb=load_workbook(io.BytesIO(content),data_only=False)
    assert "Datos originales" in wb.sheetnames
    assert "Datos procesados" in wb.sheetnames
    assert "Indicadores estadísticos" in wb.sheetnames
    assert "Conclusiones y recomendaciones" in wb.sheetnames
    assert wb["Datos originales"].max_row==1001
    assert any(len(ws._charts)>0 for ws in wb.worksheets)
