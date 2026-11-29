"""
Genera el RDF de las observaciones en N-Triples (.nt), un fichero por estación.
"""
import os
import shutil
from pathlib import Path

import morph_kgc
import pandas as pd

os.chdir(Path(__file__).resolve().parent)

CSV = Path("csv/contaminacion-updated.csv")
MAPPING = Path("mappings/observaciones.rml")
TMP = Path("tmp_observaciones")
OUT = Path("rdf")

df = pd.read_csv(CSV, dtype=str)

for col in ["EstacionId", "FechaHoraId", "Estacion", "FechaHora"]:
    if col not in df.columns:
        raise SystemExit(f"ERROR: falta la columna '{col}' en {CSV}. "
                         "Aplica observaciones-id-operations.json en OpenRefine.")
    vacias = df[col].isna() | (df[col].str.strip() == "")
    if vacias.any():
        raise SystemExit(f"ERROR: {vacias.sum()} filas con '{col}' vacío "
                         f"(primeras filas: {list(df.index[vacias][:5])}).")

duplicadas = df.duplicated(subset=["EstacionId", "FechaHoraId"]).sum()
if duplicadas:
    raise SystemExit(f"ERROR: {duplicadas} filas repiten estación y hora "
                     "(darían la misma URI).")

mapping_text = MAPPING.read_text(encoding="utf-8")
origen = f'"./{CSV.as_posix()}"'
if origen not in mapping_text:
    raise SystemExit(f"ERROR: el mapping no contiene rml:source {origen}.")

TMP.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
filas_procesadas = 0

try:
    for estacion, filas in df.groupby("EstacionId"):
        csv_estacion = TMP / f"{estacion}.csv"
        filas.to_csv(csv_estacion, index=False)

        mapping_estacion = TMP / f"{estacion}.rml"
        mapping_estacion.write_text(
            mapping_text.replace(origen, f'"./{csv_estacion.as_posix()}"'),
            encoding="utf-8",
        )

        config = f"""
[CONFIGURATION]
number_of_processes=1

[DataSource1]
mappings={mapping_estacion.as_posix()}
"""
        g = morph_kgc.materialize(config)
        destino = OUT / f"observaciones-{estacion}.nt"
        g.serialize(destination=str(destino), format="nt", encoding="utf-8")
        filas_procesadas += len(filas)
        mib = destino.stat().st_size / 2**20
        print(f"{destino}: {len(filas)} filas, {len(g)} triples, {mib:.1f} MiB")
finally:
    # No dejar la carpeta temporal (no se sube al repo)
    shutil.rmtree(TMP, ignore_errors=True)

if filas_procesadas != len(df):
    raise SystemExit(f"ERROR: se procesaron {filas_procesadas} filas de {len(df)}.")
print(f"OK: {filas_procesadas} filas procesadas, ninguna perdida.")