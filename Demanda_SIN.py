import pandas as pd

# ================================
# CARGA DE DATOS
# ================================
# Ajusta la ruta si es necesario
df = pd.read_csv("demanda_sin.csv")

# Convertir fecha
df["Fecha"] = pd.to_datetime(df["Fecha"])

# Crear año y mes
df["Anio"] = df["Fecha"].dt.year
df["Mes"]  = df["Fecha"].dt.month

# ================================
# PARÁMETROS EDITABLES
# ================================
anio_1 = 2023
anio_2 = 2024
mes_consulta = 6   # Junio

# ================================
# FUNCIÓN RESUMEN POR AÑO
# ================================
def resumen_anio(df, anio, mes):
    resumen = (
        df[(df["Anio"] == anio) & (df["Mes"] == mes)]
        .groupby("Tipo_dia")
        .agg(
            Demanda_GWh=("Demanda_SIN", "sum"),
            Dias=("_Fecha", "count") if "_Fecha" in df.columns else ("Fecha", "count"),
            Promedio_GWh=("Demanda_SIN", "mean")
        )
        .reset_index()
    )
    return resumen

# ================================
# RESÚMENES
# ================================
res_1 = resumen_anio(df, anio_1, mes_consulta)
res_2 = resumen_anio(df, anio_2, mes_consulta)

# Renombrar columnas
res_1.columns = [
    "Tipo_dia",
    f"Demanda SIN [GWh] {anio_1}-{mes_consulta:02d}",
    f"# días {anio_1}-{mes_consulta:02d}",
    f"Demanda SIN Promedio [GWh] {anio_1}-{mes_consulta:02d}"
]

res_2.columns = [
    "Tipo_dia",
    f"Demanda SIN [GWh] {anio_2}-{mes_consulta:02d}",
    f"# días {anio_2}-{mes_consulta:02d}",
    f"Demanda SIN Promedio [GWh] {anio_2}-{mes_consulta:02d}"
]

# ================================
# UNIR Y VARIACIONES
# ================================
tabla = res_1.merge(res_2, on="Tipo_dia", how="outer")

tabla[f"Variación [%] {anio_1} vs {anio_1-1}"] = None
tabla[f"Variación [%] {anio_2} vs {anio_1}"] = (
    (tabla[f"Demanda SIN [GWh] {anio_2}-{mes_consulta:02d}"]
     - tabla[f"Demanda SIN [GWh] {anio_1}-{mes_consulta:02d}"])
    / tabla[f"Demanda SIN [GWh] {anio_1}-{mes_consulta:02d}"]
    * 100
).round(2)

# ================================
# FILA TOTAL
# ================================
total = pd.DataFrame({
    "Tipo_dia": ["Total"],
    f"Demanda SIN [GWh] {anio_1}-{mes_consulta:02d}": [tabla[f"Demanda SIN [GWh] {anio_1}-{mes_consulta:02d}"].sum()],
    f"# días {anio_1}-{mes_consulta:02d}": [tabla[f"# días {anio_1}-{mes_consulta:02d}"].sum()],
    f"Demanda SIN Promedio [GWh] {anio_1}-{mes_consulta:02d}":
        [tabla[f"Demanda SIN [GWh] {anio_1}-{mes_consulta:02d}"].sum()
         / tabla[f"# días {anio_1}-{mes_consulta:02d}"].sum()],
    f"Demanda SIN [GWh] {anio_2}-{mes_consulta:02d}": [tabla[f"Demanda SIN [GWh] {anio_2}-{mes_consulta:02d}"].sum()],
    f"# días {anio_2}-{mes_consulta:02d}": [tabla[f"# días {anio_2}-{mes_consulta:02d}"].sum()],
    f"Demanda SIN Promedio [GWh] {anio_2}-{mes_consulta:02d}":
        [tabla[f"Demanda SIN [GWh] {anio_2}-{mes_consulta:02d}"].sum()
         / tabla[f"# días {anio_2}-{mes_consulta:02d}"].sum()],
})

total[f"Variación [%] {anio_2} vs {anio_1}"] = (
    (total[f"Demanda SIN [GWh] {anio_2}-{mes_consulta:02d}"]
     - total[f"Demanda SIN [GWh] {anio_1}-{mes_consulta:02d}"])
    / total[f"Demanda SIN [GWh] {anio_1}-{mes_consulta:02d}"]
    * 100
).round(2)

# ================================
# TABLA FINAL
# ================================
final = pd.concat([tabla, total], ignore_index=True)

print(final)

