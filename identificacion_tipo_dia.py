"""
Este script clasifica el tipo de día:
    - Comercial (lunes-viernes, no festivo)
    - Sábado
    - Festivo (domingo + festivos colombianos de 2024)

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
import datetime as dt

print("=" * 80)
print("CLASIFICACIÓN DE TIPO DE DÍA - AÑO 2024")
print("=" * 80)

# Cargar festivos de Colombia para 2024
anho_0 = 2024
festivos = holidays.Colombia(years=anho_0)  # Dias festivos en Colombia

print(f"\nFestivos de {anho_0} ({len(festivos)} fechas):")
print("-" * 80)
for fecha, nombre in sorted(festivos.items()):
    print(f"{fecha} - {nombre}")

# Crear DataFrame con todos los días de 2024 y su clasificación
print(f"\nGenerando clasificación de días para {anho_0}...")

fechas = pd.date_range(start=dt.date(anho_0, 1, 1), end=dt.date(anho_0, 12, 31), freq='D')
datos = []

for fecha in fechas:
    fecha_date = fecha.date()
    weekday = fecha.weekday()  # 0=lunes, 6=domingo
    
    # Clasificar: Comercial, Sábado, o Domingo y festivo
    if weekday < 5:  # Lunes a viernes
        if fecha_date in festivos:
            tipo = 'Domingo y festivo'
        else:
            tipo = 'Comercial'
    elif weekday == 5:  # Sábado
        tipo = 'Sábado'
    else:  # Domingo (weekday == 6) -> Domingo y festivo
        tipo = 'Domingo y festivo'
    
    dias_semana = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
    datos.append({
        'Date': fecha_date,
        'Weekday': dias_semana[weekday],
        'TipoDia': tipo,
        'Festivo': festivos.get(fecha_date, '')
    })

df = pd.DataFrame(datos)

# Resumen
print(f"\nResumen de clasificación:")
print(df['TipoDia'].value_counts())

print(f"\nPrimeras filas:")
print(df.head(10))

print(f"\nÚltimas filas:")
print(df.tail(10))

# Guardar como CSV
csv_out = f'clasificacion_tipo_dia_{anho_0}.csv'
df.to_csv(csv_out, index=False)
print(f"\n✓ CSV guardado en: {csv_out}")

# Guardar como Excel
excel_out = f'clasificacion_tipo_dia_{anho_0}.xlsx'
df.to_excel(excel_out, index=False, sheet_name='Clasificación')
print(f"✓ Excel guardado en: {excel_out}")

print("\n" + "=" * 80)
print("FIN DEL SCRIPT")
print("=" * 80)
