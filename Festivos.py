"""
Este script Generara festivos para Colombia solo para el año 2024
Ultima modificacion:
                Dia:  Miércoles 10
                Mes:  Diembre
                Anho: 2025

Autor:
        Daniela De la Rosa Leguia

Air-e
"""
import holidays
import pandas as pd

# Generar festivos para Colombia solo para el año 2024
anho_0 = 2024
festivos_2024 = holidays.Colombia(years=[anho_0])  # Días festivos en Colombia para 2024

# Convertir a DataFrame y guardar CSV
df_fest = pd.DataFrame(list(festivos_2024. items()), columns=['Date', 'Holiday'])
df_fest['Date'] = pd.to_datetime(df_fest['Date']).dt.date
out_csv = f'festivos_colombia_{anho_0}.csv'
df_fest.to_csv(out_csv, index=False)

print(f"Festivos Colombia {anho_0}: {len(df_fest)} filas -> {out_csv}")
print(df_fest.to_string(index=False))
