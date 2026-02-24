import requests
import pandas as pd
import datetime as dt
import holidays
import time

# ==================== CONFIGURACIÓN ====================
START_YEAR = 2024
END_YEAR = 2024      # <-- cuando llegue 2026 solo cambias este valor
MAX_RETRIES = 5
TIMEOUT = 120
# =======================================================


def try_post(body, attempt=1):
    """Realiza POST con reintentos exponenciales"""
    try:
        resp = requests.post(
            'https://servapibi.xm.com.co/hourly',
            json=body,
            headers={'Connection': 'close'},
            timeout=TIMEOUT
        )
        if resp.status_code == 200:
            return resp.json()
        else:
            return None
    except:
        if attempt < MAX_RETRIES:
            time.sleep(2 ** attempt)
            return try_post(body, attempt + 1)
        return None


def download_month(year, mes):
    """Descarga datos de un mes completo con fallback a quincenas y días"""
    
    inicio = dt.date(year, mes, 1)
    fin = dt.date(year, mes, 28) + dt.timedelta(days=4)
    fin = fin - dt.timedelta(days=fin.day - 1) - dt.timedelta(days=1)

    # -------- PRIMER INTENTO: MES COMPLETO --------
    body = {
        "MetricId": "DemaCome",
        "StartDate": inicio.strftime('%Y-%m-%d'),
        "EndDate": fin.strftime('%Y-%m-%d'),
        "Entity": "Agente",
        "Filter": []
    }

    data = try_post(body)
    if data:
        try:
            return pd.json_normalize(data["Items"], "HourlyEntities", "Date")
        except:
            pass

    # -------- SEGUNDO INTENTO: QUINCENAS --------
    dfs = []
    mid = inicio + dt.timedelta(days=15)

    for start, end in [(inicio, mid), (mid + dt.timedelta(days=1), fin)]:
        body["StartDate"] = start.strftime('%Y-%m-%d')
        body["EndDate"] = end.strftime('%Y-%m-%d')

        data = try_post(body)
        if data:
            try:
                df = pd.json_normalize(data["Items"], "HourlyEntities", "Date")
                dfs.append(df)
            except:
                pass

    if dfs:
        return pd.concat(dfs, ignore_index=True)

    # -------- TERCER INTENTO: DÍA POR DÍA --------
    dfs = []
    current = inicio

    while current <= fin:
        body["StartDate"] = current.strftime('%Y-%m-%d')
        body["EndDate"] = current.strftime('%Y-%m-%d')
        data = try_post(body)

        if data:
            try:
                df = pd.json_normalize(data["Items"], "HourlyEntities", "Date")
                if len(df) > 0:
                    dfs.append(df)
            except:
                pass

        current += dt.timedelta(days=1)

    return pd.concat(dfs, ignore_index=True) if dfs else None


# =======================================================
# DESCARGA COMPLETA 2017–2025 EN UN SOLO DATAFRAME
# =======================================================

dfs_all = []

for year in range(START_YEAR, END_YEAR + 1):
    for mes in range(1, 13):
        df = download_month(year, mes)
        if df is not None and len(df) > 0:
            dfs_all.append(df)

# Unir todo
df_final = pd.concat(dfs_all, ignore_index=True)

# ============================================
# LIMPIAR Y CREAR COLUMNAS FINALES
# ============================================

df_final["Date"] = pd.to_datetime(df_final["Date"])
df_final["Mes"] = df_final["Date"].dt.to_period("M").astype(str)

# Sumar 24 horas
hour_cols = [c for c in df_final.columns if c.startswith("Values_Hour")]
for c in hour_cols:
    df_final[c] = pd.to_numeric(df_final[c], errors="coerce")

df_final["Demanda_Total"] = df_final[hour_cols].sum(axis=1)

# Clasificar días
festivos = holidays.Colombia(years=range(START_YEAR, END_YEAR + 1))

def tipo_dia(fecha):
    f = fecha.date()
    wd = fecha.weekday()
    if wd < 5:
        return "Domingo y festivo" if f in festivos else "Comercial"
    elif wd == 5:
        return "Sábado"
    else:
        return "Domingo y festivo"

df_final["TipoDia"] = df_final["Date"].apply(tipo_dia)

# ================= RETURN A POWER QUERY =================
df_final
