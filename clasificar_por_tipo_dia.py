import pandas as pd
from pathlib import Path
import datetime

p = Path(__file__).parent
parquet_file = p / 'data_historico_demanda_comercial.parquet'

print('Leyendo archivo Parquet...')
df = pd.read_parquet(parquet_file)

# Convertir Date a datetime si no lo está
df['Date'] = pd.to_datetime(df['Date'])

# Definir días festivos en Colombia (agregar más según necesidad)
festivos_colombia = {
    (1, 1),   # Año Nuevo
    (1, 8),   # Reyes
    (3, 25),  # San José (varía, puede ser lunes siguiente)
    (4, 9),   # Viernes Santo (varía)
    (4, 10),  # Domingo de Resurrección (varía)
    (5, 1),   # Día del Trabajo
    (5, 13),  # Ascensión (varía)
    (6, 3),   # Corpus Christi (varía)
    (6, 10),  # Sagrado Corazón (varía)
    (7, 1),   # San Pedro y San Pablo
    (7, 4),   # San Pedro y San Pablo (varía)
    (8, 7),   # Batalla de Boyacá
    (8, 15),  # Asunción
    (11, 1),  # Todos los Santos
    (11, 11), # Independencia de Cartagena
    (12, 8),  # Inmaculada Concepción
    (12, 25), # Navidad
}

def clasificar_dia(fecha):
    """Clasifica el día según tipo: Comercial, Sábado, Domingo, Festivo"""
    dia_semana = fecha.weekday()  # 0=lunes, 6=domingo
    
    if dia_semana == 5:
        return 'Sábado'
    elif dia_semana == 6:
        return 'Domingo'
    elif (fecha.month, fecha.day) in festivos_colombia:
        return 'Festivo'
    else:
        return 'Comercial'

# Crear columna de tipo de día
print('Clasificando días...')
df['Tipo_Dia'] = df['Date'].apply(clasificar_dia)

# Columnas de demanda por hora
hour_cols = [col for col in df.columns if col.startswith('Values_Hour')]

# Crear columna de demanda diaria
df['Demanda_Diaria'] = df[hour_cols].sum(axis=1)

# Agrupar por tipo de día
print('\nDemanda por Tipo de Día:')
demanda_tipo_dia = df.groupby('Tipo_Dia')['Demanda_Diaria'].agg(['sum', 'mean', 'count']).reset_index()
demanda_tipo_dia.columns = ['Tipo_Dia', 'Demanda_Total', 'Demanda_Promedio_Diaria', 'Días_Registrados']
demanda_tipo_dia = demanda_tipo_dia.sort_values('Demanda_Total', ascending=False)

print(demanda_tipo_dia.to_string(index=False))

# Demanda por tipo de día y por agente
print('\nDemanda por Tipo de Día y Agente:')
demanda_tipo_agente = df.groupby(['Tipo_Dia', 'Values_code'])['Demanda_Diaria'].sum().reset_index()
demanda_tipo_agente.columns = ['Tipo_Dia', 'Agente', 'Demanda_Total']
demanda_tipo_agente = demanda_tipo_agente.sort_values(['Tipo_Dia', 'Demanda_Total'], ascending=[True, False])

# Demanda por tipo de día y por hora
print('\nDemanda por Tipo de Día y Hora:')
demanda_tipo_hora = df.groupby('Tipo_Dia')[hour_cols].sum()

# Guardar resultados
print('\n--- Guardando resultados ---')

# CSV demanda por tipo de día
demanda_tipo_dia.to_csv(p / 'demanda_por_tipo_dia.csv', index=False, encoding='utf-8-sig')
print('✓ demanda_por_tipo_dia.csv')

# CSV demanda por tipo de día y agente
demanda_tipo_agente.to_csv(p / 'demanda_por_tipo_dia_y_agente.csv', index=False, encoding='utf-8-sig')
print('✓ demanda_por_tipo_dia_y_agente.csv')

# CSV demanda por tipo de día y hora
demanda_tipo_hora.to_csv(p / 'demanda_por_tipo_dia_y_hora.csv', encoding='utf-8-sig')
print('✓ demanda_por_tipo_dia_y_hora.csv')

# DataFrame completo con clasificación
df_clasificado = df[['Date', 'Values_code', 'Tipo_Dia', 'Demanda_Diaria'] + hour_cols].copy()
df_clasificado.to_parquet(p / 'data_historico_con_tipo_dia.parquet')
print('✓ data_historico_con_tipo_dia.parquet')

# Excel con múltiples pestañas
with pd.ExcelWriter(p / 'demanda_por_tipo_dia_resumen.xlsx', engine='openpyxl') as writer:
    demanda_tipo_dia.to_excel(writer, sheet_name='Por Tipo Día', index=False)
    demanda_tipo_agente.to_excel(writer, sheet_name='Tipo Día + Agente', index=False)
    demanda_tipo_hora.to_excel(writer, sheet_name='Tipo Día + Hora')
    
    # Agregar resumen gráfico
    resumen = pd.DataFrame({
        'Tipo de Día': demanda_tipo_dia['Tipo_Dia'].values,
        'Demanda Total': demanda_tipo_dia['Demanda_Total'].values,
        'Promedio Diario': demanda_tipo_dia['Demanda_Promedio_Diaria'].values,
        '% del Total': (demanda_tipo_dia['Demanda_Total'].values / demanda_tipo_dia['Demanda_Total'].sum() * 100).round(2)
    })
    resumen.to_excel(writer, sheet_name='Resumen', index=False)

print('✓ demanda_por_tipo_dia_resumen.xlsx')

print('\n--- RESULTADO FINAL ---')
print('\nDemanda Total por Tipo de Día:')
for _, row in demanda_tipo_dia.iterrows():
    pct = (row['Demanda_Total'] / demanda_tipo_dia['Demanda_Total'].sum()) * 100
    print(f"  {row['Tipo_Dia']:12} - Total: {row['Demanda_Total']:>18,.2f} ({pct:5.2f}%) | Promedio: {row['Demanda_Promedio_Diaria']:>15,.2f} | Días: {int(row['Días_Registrados'])}")
