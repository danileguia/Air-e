"""
Consulta de Demanda Comercial del SIN (Regulada y No Regulada)
Desde 2017 hasta la fecha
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
import re
import ssl
import urllib3

# Deshabilitar advertencias de SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ==================== CONFIGURACION ====================
START_YEAR = 2017

METRICAS = {
    "DemaCome": "Comercial_Regulada",
    "DemaComeNoReg": "Comercial_No_Regulada"
}
# ======================================================

print("=" * 80)
print("CONSULTA DEMANDA COMERCIAL CSV HISTÓRICO")
print("=" * 80)

# ==================== RUTAS ====================
base = pathlib.Path(r"c:\Users\a\Downloads\TrabajodeGrado")
output_dir = base / "VariacionDemandaComercial"
output_dir.mkdir(parents=True, exist_ok=True)

csv_out_a2 = output_dir / "A2_Archi_variable_Dic_2025_Actual.csv"
csv_out_definitivos = output_dir / "A_definitivos.csv"

# ==================== CONFIGURAR FECHA DE INICIO ====================
# Descarga desde noviembre 2025 hasta actual
# A1 (fijo): Datos históricos hasta octubre 2025 (ya no se usará)
# A2 (variable): Noviembre 2025 hasta actual (se actualiza continuamente)
start_date = dt.date(2025, 11, 1)
print(f"📌 Fecha de inicio: {start_date} (noviembre 2025)")
print(f"📊 Archivo: A2 - Datos variables desde noviembre 2025 hasta actual")
print(f"📊 Archivo: A_definitivo - Datos definitivos")

# XM tiene rezago de 2 días en los datos
today = dt.date.today() - dt.timedelta(days=2)
print(f"📅 Fecha límite (XM rezago -2 días): {today}")

if start_date > today:
    raise SystemExit("✔ No hay datos nuevos para descargar")

# ==================== FUNCION POST ROBUSTA ====================
def try_post(body, attempt=1, max_attempts=5):
    try:
        r = requests.post(
            "https://servapibi.xm.com.co/hourly",
            json=body,
            headers={"Connection": "close"},
            timeout=60,
            verify=False  # Deshabilitar verificación SSL
        )
        if r.status_code == 200:
            return r.json()
    except Exception as e:
        if attempt < max_attempts:
            time.sleep(2 ** attempt)
            return try_post(body, attempt + 1, max_attempts)
    return None

# ==================== DESCARGA ====================
lista_dfs = []
current_date = start_date

while current_date <= today:

    end_of_period = min(
        (current_date.replace(day=1) + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1),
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

        if data and len(data.get("Items", [])) > 0:
            df_period = pd.json_normalize(
                data["Items"],
                "HourlyEntities",
                "Date",
                sep="_"
            )
            if len(df_period) > 0:
                df_period["Tipo_Demanda"] = metric_name
                lista_dfs.append(df_period)
                print(f"   ✔ {metric_name}: {len(df_period)} filas")
            else:
                print(f"   ⚠️ Sin datos {metric_name}")
        else:
            print(f"   ⚠️ Sin datos {metric_name}")

        time.sleep(1)

    current_date = end_of_period + dt.timedelta(days=1)

if not lista_dfs:
    raise SystemExit("No se descargaron datos nuevos")

df_new = pd.concat(lista_dfs, ignore_index=True)

# ==================== PROCESAMIENTO ====================
print("\nProcesando datos...")

df_new["Date"] = pd.to_datetime(df_new["Date"])
df_new["Mes"] = df_new["Date"].dt.strftime("%Y-%m")

hour_cols = [c for c in df_new.columns if c.startswith("Values_Hour")]
df_new[hour_cols] = df_new[hour_cols].apply(pd.to_numeric, errors="coerce")
df_new["Demanda_Total"] = df_new[hour_cols].sum(axis=1)

years = df_new["Date"].dt.year.unique()
festivos = holidays.Colombia(years=years)

def tipo_dia(fecha):
    d = fecha.date()
    if fecha.weekday() < 5:
        return "Domingo y festivo" if d in festivos else "Comercial"
    elif fecha.weekday() == 5:
        return "Sábado"
    else:
        return "Domingo y festivo"

df_new["TipoDia"] = df_new["Date"].apply(tipo_dia)

# ==================== GUARDAR CSV (FORMATO EUROPEO) ====================
# Guardar en A2_Archi_variable_Dic_2025_Actual.csv
if csv_out_a2.exists():
    df_new.to_csv(
        csv_out_a2,
        mode="a",
        index=False,
        header=False,
        sep=";",        # separador de columnas
        decimal=",",    # separador decimal
        encoding="utf-8"
    )
else:
    df_new.to_csv(
        csv_out_a2,
        index=False,
        sep=";",        # separador de columnas
        decimal=",",    # separador decimal
        encoding="utf-8"
    )

# Guardar en A_definitivos.csv
if csv_out_definitivos.exists():
    df_new.to_csv(
        csv_out_definitivos,
        mode="a",
        index=False,
        header=False,
        sep=";",        # separador de columnas
        decimal=",",    # separador decimal
        encoding="utf-8"
    )
else:
    df_new.to_csv(
        csv_out_definitivos,
        index=False,
        sep=";",        # separador de columnas
        decimal=",",    # separador decimal
        encoding="utf-8"
    )



# ==================== RESUMEN FINAL ====================
print("RESUMEN FINAL")
print("=" * 80)
print(f"Nuevas filas agregadas: {len(df_new)}")
print(f"Rango nuevo: {df_new['Date'].min()} → {df_new['Date'].max()}")
print(f"\n✓ A2 actualizado: {csv_out_a2}")
print(f"✓ A_definitivos actualizado: {csv_out_definitivos}")


