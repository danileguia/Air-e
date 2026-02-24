from xm_api import XMDataClient
import pandas as pd
import datetime as dt
import pathlib
import urllib3

# Deshabilitar advertencias SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

print("=" * 80)
print("CONSULTA HIDROLOGÍA XM – ACTUALIZACIÓN DIARIA")
print("=" * 80)

# ================= CONFIGURACIÓN =================
START_DATE_INICIAL = dt.date(2025, 1, 1)

# Formato: "MetricId": ("Entity", "Nombre_Variable")
# NOTA: En pydataxm, "coleccion" es el MetricId y "metrica" es la Entity
METRICAS = {
    "PorcApor": ("Sistema", "Aportes_Porcentaje"),
    "PorcVoluUtilDiar": ("Sistema", "Volumen_Util_Porcentaje"),
    "AporEner": ("Sistema", "Aportes_Energia"),
    "VertEner": ("Embalse", "Vertimientos_Energia"),
    "AporEnerMediHist": ("Sistema", "Aportes_Media_Historica_Energia")
}

RUTA_EXCEL = pathlib.Path("C:/XM/datos_hidrologicos.xlsx")
# ================================================

# XM tiene rezago de 2 días
today = dt.date.today() - dt.timedelta(days=2)
print(f"📅 Fecha límite XM: {today}")

# ================= LEER HISTÓRICO =================
if RUTA_EXCEL.exists():
    df_hist = pd.read_excel(RUTA_EXCEL)
    df_hist["Fecha"] = pd.to_datetime(df_hist["Fecha"])

    last_date = df_hist["Fecha"].max().date()
    start_date = last_date + dt.timedelta(days=1)

    print(f"📌 Última fecha en Excel: {last_date}")
else:
    df_hist = pd.DataFrame()
    start_date = START_DATE_INICIAL
    print(f"📌 Archivo nuevo. Descarga desde: {start_date}")

if start_date > today:
    raise SystemExit("✔ No hay datos nuevos para descargar")

# ================= CONSULTA XM =================
db = XMDataClient()
lista_dfs = []

for metric_id, (entity, metric_name) in METRICAS.items():
    print(f"\n🔎 Consultando {metric_name}")

    df = db.request_data(
        coleccion=metric_id,     # MetricId (ej: "PorcApor")
        metrica=entity,          # Entity (ej: "Sistema" o "Embalse")
        start_date=start_date.strftime("%Y-%m-%d"),
        end_date=today.strftime("%Y-%m-%d")
    )

    if df is not None and not df.empty:
        df["Variable"] = metric_name
        lista_dfs.append(df)
        print(f"   ✔ {len(df)} filas descargadas")
    else:
        print(f"   ⚠️ Sin datos")

# ================= CONSOLIDAR =================
if not lista_dfs:
    raise SystemExit("✔ No se descargaron datos nuevos")

df_new = pd.concat(lista_dfs, ignore_index=True)

# Normalizar columnas (clave para Power BI)
df_new.rename(columns={
    "Date": "Fecha",
    "Value": "Valor"
}, inplace=True)

df_new["Fecha"] = pd.to_datetime(df_new["Fecha"])

# ================= GUARDAR EXCEL =================
df_final = pd.concat([df_hist, df_new], ignore_index=True)

df_final.to_excel(RUTA_EXCEL, index=False)

# ================= RESUMEN =================
print("\nRESUMEN FINAL")
print("=" * 80)
print(f"Nuevas filas agregadas: {len(df_new)}")
print(f"Rango nuevo: {df_new['Fecha'].min().date()} → {df_new['Fecha'].max().date()}")
print(f"✓ Archivo actualizado: {RUTA_EXCEL}")
