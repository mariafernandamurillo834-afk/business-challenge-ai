"""Validaciones no destructivas para archivos empresariales."""
import pandas as pd
def validate_data(df):
 issues=[]
 if df is None: return ["No se ha cargado una base."]
 if df.empty: issues.append("El archivo no contiene filas.")
 if len(df.columns)==0: issues.append("El archivo no contiene columnas.")
 if df.columns.duplicated().any(): issues.append("Existen nombres de columnas duplicados.")
 dup=int(df.duplicated().sum())
 if dup: issues.append(f"Hay {dup} filas completamente duplicadas.")
 nulls=df.isna().sum()
 for col,n in nulls.items():
  if n: issues.append(f"{col}: {int(n)} valores nulos ({n/max(len(df),1)*100:.1f}%).")
 for col in df.select_dtypes(include="object").columns:
  series=df[col].dropna().astype(str)
  if series.str.strip().eq("").any(): issues.append(f"{col}: contiene cadenas vacías.")
 return issues
