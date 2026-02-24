"""
Consulta de Demanda Comercial del SIN (Regulada y No Regulada)
Desde 2022 hasta la fecha
Por Agente - Horario y Diario

Autor:
    Daniela De la Rosa Leguia
Air-e
"""

from pydataxm import *  # type: ignore
import datetime as dt
import pandas as pd
import holidays
import pathlib
import requests
import time

# ==================== CONFIGURACION ====================
START_YEAR = 2025


METRICAS = {
    "DemaCome": "Comercial_Regulada",
    "DemaComeNoReg": "Comercial_No_Regulada"
}
# ======================================================

print("=" * 80)
print(f"CONSULTA DEMANDA COMERCIAL {START_YEAR}")
print("=" * 80)

# ==================== RUTAS ====================
base = pathlib.Path(r"c:\Users\a\Downloads\TrabajodeGrado")
output_dir = base / "VariacionDemandaComercial"
output_dir.mkdir(parents=True, exist_ok=True)

excel_out = output_dir / f"demanda_{START_YEAR}_REG_NO_REG.xlsx"

# ==================== FUNCION POST ROBUSTA ====================
def try_post(body, attempt=1, max_attempts=5):
    try:
        r = requests.post(
            "https://servapibi.xm.com.co/hourly",
            json=body,
            headers={"Connection": "close"},
            timeout=60
        )
        if r.status_code == 200:
            return r.json()
        else:
            print(f"HTTP {r.status_code}")
    except Exception:
        if attempt < max_attempts:
            time.sleep(2 ** attempt)
            return try_post(body, attempt + 1, max_attempts)
    return None

# ==================== DESCARGA ====================
lista_dfs = []
today = dt.date.today()
current_date = dt.date(START_YEAR, 1, 1)

while current_date <= today:

    if current_date.month == 12:
        end_of_period = min(dt.date(current_date.year, 12, 31), today)
    else:
        end_of_period = min(
            dt.date(current_date.year, current_date.month + 1, 1) - dt.timedelta(days=1),
            today
        )

    print(f"\n📅 {current_date} → {end_of_period}")

    for metric_id, metric_name in METRICAS.items():

        body = {
            "MetricId": metric_id,
            "StartDate": current_date.strftime("%Y-%m-%d"),
            "EndDate": end_of_period.strftime("%Y-%m-%d"),
            "Entity": "Agente",
            "Filter": []
        }

        data = try_post(body)

        if data:
            try:
                df_period = pd.json_normalize(
                    data["Items"],
                    "HourlyEntities",
                    "Date",
                    sep="_"
                )
                df_period["Tipo_Demanda"] = metric_name
                lista_dfs.append(df_period)
                print(f"   ✔ {metric_name}: {len(df_period)} filas")
            except Exception:
                print(f"   ❌ Error parseando {metric_name}")
        else:
            print(f"   ⚠️ Sin datos {metric_name}")

        time.sleep(1)

    current_date = end_of_period + dt.timedelta(days=1)

# ==================== CONSOLIDAR ====================
if not lista_dfs:
    raise SystemExit("No se descargaron datos")

df = pd.concat(lista_dfs, ignore_index=True)

# ==================== PROCESAMIENTO ====================
print("\nProcesando datos...")

df["Date"] = pd.to_datetime(df["Date"])
df["Mes"] = df["Date"].dt.strftime("%Y-%m")

# Demanda total (24 horas)
hour_cols = [c for c in df.columns if c.startswith("Values_Hour")]
df[hour_cols] = df[hour_cols].apply(pd.to_numeric, errors="coerce")
df["Demanda_Total"] = df[hour_cols].sum(axis=1)

# ==================== TIPO DE DIA ====================
years = df["Date"].dt.year.unique()
festivos = holidays.Colombia(years=years)

def tipo_dia(fecha):
    d = fecha.date()
    if fecha.weekday() < 5:
        return "Domingo y festivo" if d in festivos else "Comercial"
    elif fecha.weekday() == 5:
        return "Sábado"
    else:
        return "Domingo y festivo"

df["TipoDia"] = df["Date"].apply(tipo_dia)

# ==================== GUARDAR EXCEL ====================
df.to_excel(excel_out, index=False, sheet_name="Clasificación")

print(f"\n✓ Excel guardado en:\n{excel_out}")

# ==================== RESUMEN ====================
print("\n" + "=" * 80)
print("RESUMEN FINAL")
print("=" * 80)
print(f"Filas totales: {len(df)}")
print("\nTipo de Demanda:")
print(df["Tipo_Demanda"].value_counts())
print("\nTipo de Día:")
print(df["TipoDia"].value_counts())
print(f"\nRango fechas: {df['Date'].min()} → {df['Date'].max()}")
print("=" * 80)
