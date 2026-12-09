"""Detección y cálculo de KPIs empresariales desde datos disponibles."""
import re
import unicodedata
import pandas as pd

ALIASES = {
 "revenue":["ventas netas","ventas","ingresos","revenue","total ventas","facturacion"],
 "cost":["costo total","costos totales","costos","coste total","total cost"],
 "profit":["utilidad operacional","utilidad operativa","utilidad bruta","utilidad","beneficio","profit"],
 "units":["unidades","cantidad vendida","cantidad","units"],
 "price":["precio unitario","precio","unit price"],
 "customer":["cliente","id cliente","customer","codigo cliente"],
 "satisfaction":["satisfaccion","satisfacción","rating","calificacion","calificación"],
 "date":["fecha","date","periodo","mes"],
 "product":["producto","servicio","categoria","categoría","product"],
 "seller":["vendedor","asesor","seller","comercial"],
 "region":["region","región","ciudad","zona"],
 "channel":["canal de venta","canal","medio de venta"],
 "marketing_cost":["gasto marketing","inversion marketing","costo campaña","marketing spend","presupuesto marketing"],
 "fixed_cost":["costos fijos","costo fijo","fixed costs"],
 "variable_cost":["costos variables","costo variable","variable costs"],
 "employees":["empleados","numero empleados","número empleados","personal"],
 "absence":["ausentismo","dias ausencia","días ausencia"],
 "turnover":["rotacion","rotación","retiros","salidas"],
 "goal":["meta ventas","objetivo ventas","cuota"],
 "cashflow":["flujo de caja","cash flow"],
 "debt":["deuda","pasivo total","debt"],
 "assets":["activos","activo total","assets"],
 "campaign":["campaña","campaign"],
 "leads":["leads","prospectos"],
 "conversions":["conversiones","ventas convertidas"],
 "employees":["empleados","numero empleados","número empleados","personal promedio","promedio empleados"],
 "absence_days":["dias de ausencia","días de ausencia","horas ausentes"],
 "scheduled_days":["dias laborales programados","días laborales programados","dias programados"],
 "exits":["retiros","salidas de personal","empleados retirados"],
 "performance":["evaluacion desempeño","evaluación desempeño","calificacion desempeño","calificación desempeño","desempeño empleado"]
}
def normalize(s):
 s=unicodedata.normalize("NFKD",str(s)).encode("ascii","ignore").decode().lower()
 return re.sub(r"[^a-z0-9]+","",s)
def find_column(df,key):
 norms={normalize(c):c for c in df.columns}
 aliases=[normalize(a) for a in ALIASES.get(key,[])]
 for a in aliases:
  if a in norms:return norms[a]
 for n,c in norms.items():
  if any(a and (a in n or n in a) for a in aliases):return c
 return None
def numeric(df,col):
 return pd.to_numeric(df[col],errors="coerce") if col is not None else None
def calculate_kpis(df):
 k={"records":int(len(df)),"variables":int(len(df.columns)),"missing_cells":int(df.isna().sum().sum()),"duplicate_rows":int(df.duplicated().sum()),"columns":{}}
 found={key:find_column(df,key) for key in ALIASES}
 k["columns"]={key:str(col) for key,col in found.items() if col is not None}
 sales=numeric(df,found["revenue"])
 units=numeric(df,found["units"])
 price=numeric(df,found["price"])
 if sales is None and units is not None and price is not None:sales=units*price
 costs=numeric(df,found["cost"])
 profit=numeric(df,found["profit"])
 if profit is None and sales is not None and costs is not None:profit=sales-costs
 def sumv(s):return float(s.sum()) if s is not None and s.notna().any() else None
 k["revenue"]=sumv(sales); k["cost"]=sumv(costs); k["profit"]=sumv(profit)
 k["margin_pct"]=100*k["profit"]/k["revenue"] if k["profit"] is not None and k["revenue"] not in (None,0) else None
 k["units"]=sumv(units)
 cust=found["customer"]
 k["customers"]=int(df[cust].nunique()) if cust else None
 k["satisfaction_mean"]=float(numeric(df,found["satisfaction"]).mean()) if found["satisfaction"] and numeric(df,found["satisfaction"]).notna().any() else None
 k["cashflow"]=sumv(numeric(df,found["cashflow"]))
 k["debt"]=sumv(numeric(df,found["debt"]))
 k["assets"]=sumv(numeric(df,found["assets"]))
 k["debt_ratio_pct"]=100*k["debt"]/k["assets"] if k["debt"] is not None and k["assets"] not in (None,0) else None
 k["marketing_cost"]=sumv(numeric(df,found["marketing_cost"]))
 k["cac"]=k["marketing_cost"]/k["customers"] if k["marketing_cost"] is not None and k["customers"] else None
 k["avg_ticket"]=k["revenue"]/k["customers"] if k["revenue"] is not None and k["customers"] else None
 k["growth_pct"]=None
 datecol=found["date"]
 if sales is not None and datecol:
  tmp=pd.DataFrame({"date":pd.to_datetime(df[datecol],errors="coerce"),"sales":sales}).dropna().sort_values("date")
  monthly=tmp.groupby(tmp.date.dt.to_period("M")).sales.sum()
  if len(monthly)>=2 and monthly.iloc[-2]!=0:k["growth_pct"]=float((monthly.iloc[-1]/monthly.iloc[-2]-1)*100)
 k["break_even"]=None
 fixed=numeric(df,found["fixed_cost"]); variable=numeric(df,found["variable_cost"])
 if fixed is not None and variable is not None and k["revenue"] not in (None,0):
  fixed_total=float(fixed.sum()); var_total=float(variable.sum()); contrib=(k["revenue"]-var_total)/k["revenue"]
  if contrib>0:k["break_even"]=fixed_total/contrib
 employees=numeric(df,found["employees"]); exits=numeric(df,found["exits"])
 absdays=numeric(df,found["absence_days"]); scheduled=numeric(df,found["scheduled_days"])
 k["employees_avg"]=float(employees.mean()) if employees is not None and employees.notna().any() else None
 k["turnover_pct"]=float(exits.sum()/employees.mean()*100) if exits is not None and employees is not None and employees.mean()>0 else None
 k["absenteeism_pct"]=float(absdays.sum()/scheduled.sum()*100) if absdays is not None and scheduled is not None and scheduled.sum()>0 else None
 k["productivity_per_employee"]=k["revenue"]/k["employees_avg"] if k["revenue"] is not None and k["employees_avg"] else None
 perf=numeric(df,found["performance"])
 k["performance_mean"]=float(perf.mean()) if perf is not None and perf.notna().any() else None
 k["conversion_pct"]=float(numeric(df,found["conversions"]).sum()/numeric(df,found["leads"]).sum()*100) if found["conversions"] and found["leads"] and numeric(df,found["leads"]).sum()>0 else None
 # Segment summaries are calculated only when the segment and sales fields are found.
 for segment in ["product","seller","region","channel"]:
  segcol=found[segment]
  if segcol is not None and sales is not None:
   tmp=pd.DataFrame({"segment":df[segcol].astype(str),"sales":sales})
   k[f"sales_by_{segment}"]=tmp.groupby("segment",dropna=False).sales.sum().sort_values(ascending=False).head(12).to_dict()
  else:k[f"sales_by_{segment}"]=None
 return k
def missing_requirements(df):
 req={"Flujo de caja":["flujo de caja"],"Punto de equilibrio":["costos fijos","costos variables","ventas"],"Endeudamiento":["deuda","activos"],"ROI de marketing":["inversión en marketing","ingreso atribuible a campañas"],"Rotación de talento humano":["cantidad de empleados","retiros durante periodo"],"Ausentismo":["días de ausencia","días laborales programados"],"Conversión comercial":["leads o prospectos","conversiones"]}
 have={normalize(c) for c in df.columns}
 return {metric:needed for metric,needed in req.items() if not all(any(normalize(n) in h or h in normalize(n) for h in have) for n in needed)}
