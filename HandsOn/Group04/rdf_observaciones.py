"""
Genera el RDF de las observaciones en Turtle, un fichero por estación.

Por qué por estación: todo junto son ~2,9 millones de triples (~120 MB en Turtle
y bastante más en N-Triples), por encima del límite de 100 MB por fichero de GitHub.
Por estación salen 12 ficheros de ~10 MB.

Uso (desde la carpeta del grupo, la que contiene csv/ y mappings/):
    pip install morph-kgc pandas
    python generar_rdf_observaciones.py
"""
import os
from pathlib import Path

import morph_kgc
import pandas as pd

# Trabajar siempre desde la carpeta donde está este script (Group04),
# da igual desde qué carpeta se lance en la terminal
os.chdir(Path(__file__).resolve().parent)

CSV = Path("csv/contaminacion-updated.csv")
MAPPING = Path("mappings/observaciones.rml")
TMP = Path("tmp_observaciones")
OUT = Path("rdf")

PREFIXES = {
    "ab": "http://smartcity.linkeddata.es/valencia-air-quality/ontology/AireBarrio#",
    "obs": "http://smartcity.linkeddata.es/valencia-air-quality/resource/AirQualityObservation/",
    "st": "http://smartcity.linkeddata.es/valencia-air-quality/resource/MonitoringStation/",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
}

# dtype=str: no dejar que pandas convierta "27.0" en 27 ni toque las fechas
df = pd.read_csv(CSV, dtype=str)
TMP.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
mapping_text = MAPPING.read_text(encoding="utf-8")

for estacion, filas in df.groupby("EstacionId"):
    csv_estacion = TMP / f"{estacion}.csv"
    filas.to_csv(csv_estacion, index=False)

    # Mismo mapping, apuntando al CSV de esta estación
    mapping_estacion = TMP / f"{estacion}.rml"
    mapping_estacion.write_text(
        mapping_text.replace(f'"./{CSV.as_posix()}"', f'"./{csv_estacion.as_posix()}"'),
        encoding="utf-8",
    )

    config = f"""
[CONFIGURATION]
number_of_processes=1

[DataSource1]
mappings={mapping_estacion.as_posix()}
"""
    g = morph_kgc.materialize(config)
    for p, ns in PREFIXES.items():
        g.bind(p, ns)
    destino = OUT / f"observaciones-{estacion}.ttl"
    g.serialize(destination=str(destino), format="turtle")
    print(f"{destino}: {len(g)} triples")