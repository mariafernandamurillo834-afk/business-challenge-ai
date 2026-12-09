import pandas as pd
from modules.kpi_engine import calculate_kpis
from modules.data_validation import validate_data
from modules.quiz_engine import QUESTIONS, evaluate

def test_financial_kpis_calculate_from_source_values():
 df=pd.DataFrame({"Ventas netas":[100,200],"Costo total":[60,100],"ID cliente":["A","B"]})
 k=calculate_kpis(df)
 assert k["revenue"]==300
 assert k["cost"]==160
 assert k["profit"]==140
 assert round(k["margin_pct"],2)==46.67
 assert k["customers"]==2

def test_missing_fields_are_not_reported_as_zero():
 df=pd.DataFrame({"Nombre":["A","B"]})
 k=calculate_kpis(df)
 assert k["revenue"] is None
 assert k["margin_pct"] is None
 assert k["cashflow"] is None

def test_validation_flags_nulls_and_duplicates():
 df=pd.DataFrame({"ventas":[10,None,10]})
 alerts=validate_data(df)
 assert any("nulos" in x for x in alerts)
 assert any("duplicadas" in x for x in alerts)

def test_quiz_performance_and_profile_are_scored():
 answers={i:item["correct"] for i,item in enumerate(QUESTIONS)}
 result=evaluate(answers)
 assert result["score"]==len(QUESTIONS)
 assert result["percent"]==100
 assert result["profile"]=="Líder gerencial"
