"""Generador reproducible de bases de práctica, claramente sintéticas."""
import numpy as np
import pandas as pd

def generate_demo(sector="Comercio", rows=360, seed=2026):
 rng=np.random.default_rng(seed)
 dates=pd.date_range("2026-01-01","2026-12-01",freq="D")
 product_map={
  "Comercio":["Producto A","Producto B","Producto C","Producto D","Producto E"],
  "Turismo y hotelería":["Habitación estándar","Habitación superior","Desayuno","Spa","Evento"],
  "Manufactura":["Línea manufacturada A","Línea manufacturada B","Línea manufacturada C"],
  "Servicios":["Servicio consultoría","Servicio soporte","Servicio capacitación","Servicio técnico"],
  "Educación":["Curso corto","Diplomado","Programa empresarial","Taller"],
  "Salud":["Consulta general","Servicio diagnóstico","Terapia","Procedimiento"],
  "Tecnología":["Licencia software","Implementación","Soporte","Servicio nube"],
  "Otro":["Oferta A","Oferta B","Oferta C"]
 }
 products=product_map.get(sector,product_map["Comercio"])
 n=int(rows); units=rng.integers(1,6,n)
 price=rng.choice([75000,120000,180000,250000,360000,480000],n).astype(float)*rng.uniform(.85,1.2,n)
 sales=units*price
 cost=sales*rng.uniform(.58,.84,n)
 profit=sales-cost
 df=pd.DataFrame({
  "Fecha":rng.choice(dates,n),
  "ID cliente":[f"CLI-{x:04d}" for x in rng.integers(1,max(40,n//2),n)],
  "Producto":rng.choice(products,n),
  "Vendedor":rng.choice(["Asesor 1","Asesor 2","Asesor 3","Asesor 4"],n),
  "Región":rng.choice(["Valle","Centro","Norte","Sur"],n),
  "Canal de venta":rng.choice(["Tienda","Web","WhatsApp","Aliado"],n,p=[.43,.25,.20,.12]),
  "Unidades":units,
  "Precio unitario":price.round(0),
  "Ventas netas":sales.round(0),
  "Costo total":cost.round(0),
  "Utilidad bruta":profit.round(0),
  "Satisfacción":np.clip(rng.normal(3.8,.55,n),1,5).round(1),
  "Gasto marketing":(sales*rng.uniform(.015,.055,n)).round(0),
  "Campaña":rng.choice(["Campaña 1","Campaña 2","Campaña 3"],n)
 })
 return df
