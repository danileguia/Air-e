import datetime as dt
import pandas as pd
import pathlib
import requests
import time
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

print("=" * 80)
print("CONSULTA VARIABLES XM - DIARIAS (FORMATO COLUMNAS)")
print("=" * 80)

# ==================== RUTAS ====================
# ==================== RUTAS (PORTABLES) ====================
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
output_dir = BASE_DIR 
output_dir.mkdir(parents=True, exist_ok=True)

csv_out = output_dir / "Variables_XM_Diarias_2006_Actual.csv"


# ==================== VARIABLES XM ====================
METRICAS = {
    "PorcApor": ("Sistema", "Aportes %"),
    "PorcVoluUtilDiar": ("Sistema", "Volumen Util Diario %"),
    "AporEner": ("Sistema", "Aportes Energia"),
    "VertEner": ("Embalse", "Vertimientos Energia"),
    "AporEnerMediHist": ("Sistema", "Aportes Media Historica Energia")
}

# ==================== FECHAS (REZAGO XM) ====================
END_DATE = dt.date.today() - dt.timedelta(days=1)
print(f"📅 Fecha límite XM (rezago -1 días): {END_DATE}")

if csv_out.exists():
    df_old = pd.read_csv(csv_out, sep=";", decimal=",")
    df_old["Date"] = pd.to_datetime(df_old["Date"])
    START_DATE = df_old["Date"].max().date() + dt.timedelta(days=1)

    print(f"📌 Última fecha guardada: {df_old['Date'].max().date()}")
    print(f"📌 Nueva consulta desde: {START_DATE}")
else:
    START_DATE = dt.date(2006, 1, 1)
    print("📌 CSV no existe → descarga inicial desde 2006-01-01")

if START_DATE > END_DATE:
    print("✔ No hay datos nuevos por actualizar")
    raise SystemExit

# ==================== POST ROBUSTO ====================
def try_post(body, attempt=1, max_attempts=5):
    try:
        r = requests.post(
            "https://servapibi.xm.com.co/daily",
            json=body,
            headers={"Connection": "close"},
            timeout=60,
            verify=False
        )
        if r.status_code == 200:
            return r.json()
    except:
        if attempt < max_attempts:
            time.sleep(2 ** attempt)
            return try_post(body, attempt + 1)
    return None

# ==================== DESCARGA ====================
lista_dfs = []
current_date = START_DATE

while current_date <= END_DATE:

    print(f"\n📅 Consultando día: {current_date}")

    for metric_id, (entity, nombre) in METRICAS.items():

        body = {
            "MetricId": metric_id,
            "StartDate": current_date.strftime("%Y-%m-%d"),
            "EndDate": current_date.strftime("%Y-%m-%d"),
            "Entity": entity,
            "Filter": []
        }

        data = try_post(body)

        if data and data.get("Items"):
            df = pd.json_normalize(
                data["Items"],
                record_path="DailyEntities",
                meta=["Date"]
            )
            df["Variable"] = nombre
            lista_dfs.append(df)
            print(f"   ✔ {nombre}")
        else:
            print(f"   ⚠️ Sin datos: {nombre}")

        time.sleep(0.7)

    current_date += dt.timedelta(days=1)

if not lista_dfs:
    print("✔ No se encontraron datos nuevos")
    raise SystemExit

# ==================== CONSOLIDAR ====================
df_new = pd.concat(lista_dfs, ignore_index=True)
df_new["Date"] = pd.to_datetime(df_new["Date"])

# ======= PIVOTAR (VARIABLES A COLUMNAS) =======
df_pivot = df_new.pivot_table(
    index="Date",
    columns="Variable",
    values="Value",
    aggfunc="first"
).reset_index()

df_pivot.sort_values("Date", inplace=True)

# ==================== GUARDAR CSV ====================
if csv_out.exists():
    df_pivot.to_csv(
        csv_out,
        mode="a",
        header=False,
        index=False,
        sep=";",
        decimal=",",
        encoding="utf-8"
    )
else:
    df_pivot.to_csv(
        csv_out,
        index=False,
        sep=";",
        decimal=",",
        encoding="utf-8"
    )

# ==================== RESUMEN ====================
print("\n" + "=" * 80)
print("✔ ACTUALIZACIÓN COMPLETA (FORMATO COLUMNAS)")
print(f"Nuevos días agregados: {len(df_pivot)}")
print(f"Rango agregado: {df_pivot['Date'].min().date()} → {df_pivot['Date'].max().date()}")
print(f"📁 Archivo actualizado: {csv_out}")
print("=" * 80)

 