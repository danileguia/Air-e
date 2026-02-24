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

# ==================== CONFIGURACION ====================
START_YEAR = 2017

METRICAS = {
    "DemaCome": "Comercial_Regulada",
    "DemaComeNoReg": "Comercial_No_Regulada"
}
# ======================================================

print("=" * 80)
print("CONSULTA DEMANDA COMERCIAL - ACTUALIZACIÓN INCREMENTAL CSV")
print("=" * 80)

# ==================== RUTAS ====================
base = pathlib.Path(r"c:\Users\a\Downloads\TrabajodeGrado")
output_dir = base / "VariacionDemandaComercial"
output_dir.mkdir(parents=True, exist_ok=True)

csv_out = output_dir / "demanda_historica_2017_actual.csv"
log_out = output_dir / "log_actualizacion.txt"

# ==================== OBTENER ÚLTIMA FECHA DEL CSV ====================
def obtener_ultima_fecha_csv(path_csv):
    if not path_csv.exists():
        return None

    df = pd.read_csv(
        path_csv,
        usecols=["Date"],
        parse_dates=["Date"]
    )
    return df["Date"].max().date()

ultima_fecha = obtener_ultima_fecha_csv(csv_out)

if ultima_fecha:
    start_date = ultima_fecha + dt.timedelta(days=1)
    print(f"📌 Última fecha en CSV: {ultima_fecha}")
else:
    start_date = dt.date(START_YEAR, 1, 1)
    print("📌 No existe CSV histórico. Descarga completa.")

today = dt.date.today()

if start_date > today:
    raise SystemExit("✔ No hay datos nuevos para descargar")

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
    except Exception:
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

        if data:
            df_period = pd.json_normalize(
                data["Items"],
                "HourlyEntities",
                "Date",
                sep="_"
            )
            df_period["Tipo_Demanda"] = metric_name
            lista_dfs.append(df_period)
            print(f"   ✔ {metric_name}: {len(df_period)} filas")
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

# ==================== GUARDAR CSV (INCREMENTAL) ====================
if csv_out.exists():
    df_new.to_csv(csv_out, mode="a", index=False, header=False, encoding="utf-8")
else:
    df_new.to_csv(csv_out, index=False, encoding="utf-8")

# ==================== LOG TXT ====================
with open(log_out, "a", encoding="utf-8") as f:
    f.write("\n" + "=" * 80 + "\n")
    f.write(f"ACTUALIZACIÓN: {dt.datetime.now()}\n")
    f.write(f"RANGO NUEVO: {df_new['Date'].min()} → {df_new['Date'].max()}\n")
    f.write(f"FILAS NUEVAS: {len(df_new)}\n")
    f.write("=" * 80 + "\n")

# ==================== RESUMEN ====================
print("\n" + "=" * 80)
print("RESUMEN FINAL")
print("=" * 80)
print(f"Nuevas filas agregadas: {len(df_new)}")
print(f"Rango nuevo: {df_new['Date'].min()} → {df_new['Date'].max()}")
print(f"\n✓ CSV actualizado: {csv_out}")
print(f"✓ Log actualizado: {log_out}")
print("=" * 80)
