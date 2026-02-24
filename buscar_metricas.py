from pydataxm.pydataxm import ReadDB

db = ReadDB()
coleccion = db.get_collections()

# Búsqueda por porcentajes y energía
criterios = {
    'Aportes %': 'Aporte',
    'Volumen Útil %': 'Volumen Util',
    'Aportes Energía': 'Aporte.*Energía',
    'Vertimientos': 'Vertimiento',
    'Media Histórica': 'Media Histórica'
}

print("="*80)
print("BÚSQUEDA DE MÉTRICAS XM")
print("="*80)

for nombre, criterio in criterios.items():
    print(f"\n{nombre}")
    print("-"*80)
    resultado = coleccion[coleccion['MetricName'].str.contains(criterio, case=False, na=False, regex=True)][['MetricId', 'MetricName']]
    
    if len(resultado) > 0:
        for idx, row in resultado.iterrows():
            print(f"  {row['MetricId']:25} → {row['MetricName']}")
    else:
        print(f"  ❌ No encontrado")
