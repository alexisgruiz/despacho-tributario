"""Revisa conflictos de interés de un encargo nuevo contra el registro de partes del despacho.

Uso:
    python -I scripts/revisar_conflictos.py ENCARGO.json salidas/conflictos_RUC.md [--registro calidad/registros/partes.csv]

ENCARGO.json:
    {"cliente": {"id": "RUC o cédula", "nombre": "..."},
     "asunto": "...",
     "contrapartes": [{"id": "...", "nombre": "..."}],
     "partes_relacionadas": [{"id": "...", "nombre": "..."}]}

Compara por identificación exacta y por similitud de nombre (umbral en config/calidad.json).
No decide: lista coincidencias para que el profesional resuelva. Sale con código 1 si hay
coincidencias que exigen revisión.
"""
import argparse
import csv
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SUFIJOS = r"\b(S\.?A\.?S\.?|S\.?A\.?|CIA\.?|LTDA\.?|C\.?\s?LTDA\.?|CIA\.?\s?LTDA\.?|SOCIEDAD ANONIMA|COMPANIA|LIMITADA|EP|S\.?C\.?C\.?)\b"


def normalizar(nombre):
    t = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode().upper()
    t = re.sub(SUFIJOS, " ", t)
    t = re.sub(r"[^A-Z0-9 ]", " ", t)
    return " ".join(t.split())


def limpiar_id(i):
    return re.sub(r"\D", "", i or "")


def cargar_registro(ruta):
    if not ruta.exists():
        raise SystemExit(f"No existe el registro {ruta}.")
    with ruta.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def buscar(parte, papel_nuevo, registro, umbral):
    hallazgos = []
    pid, pnom = limpiar_id(parte.get("id")), normalizar(parte.get("nombre"))
    for fila in registro:
        rid, rnom = limpiar_id(fila.get("id")), normalizar(fila.get("nombre"))
        motivo = None
        if pid and rid and (pid == rid or pid[:10] == rid[:10]):
            motivo = "identificación igual" if pid == rid else "misma cédula base (10 dígitos)"
        elif pnom and rnom:
            r = difflib.SequenceMatcher(None, pnom, rnom).ratio()
            if r >= umbral:
                motivo = f"nombre similar ({r:.0%})"
        if motivo:
            hallazgos.append((papel_nuevo, parte, fila, motivo))
    return hallazgos


def gravedad(papel_nuevo, rol_registro):
    # Una contraparte del encargo nuevo que es o fue cliente es el caso más serio.
    if papel_nuevo == "contraparte" and rol_registro in ("cliente", "ex_cliente"):
        return "ALTA"
    if papel_nuevo == "cliente" and rol_registro == "contraparte":
        return "ALTA"
    if papel_nuevo == "cliente" and rol_registro in ("cliente", "ex_cliente"):
        return "INFORMATIVA"
    return "MEDIA"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("encargo")
    ap.add_argument("salida")
    ap.add_argument("--registro", default=str(RAIZ / "calidad" / "registros" / "partes.csv"))
    a = ap.parse_args()

    cfg = json.loads((RAIZ / "config" / "calidad.json").read_text(encoding="utf-8"))
    umbral = float(cfg.get("similitud_nombre_conflicto", 0.85))
    enc = json.loads(Path(a.encargo).read_text(encoding="utf-8"))
    registro = cargar_registro(Path(a.registro))

    hall = buscar(enc["cliente"], "cliente", registro, umbral)
    for p in enc.get("contrapartes", []):
        hall += buscar(p, "contraparte", registro, umbral)
    for p in enc.get("partes_relacionadas", []):
        hall += buscar(p, "parte_relacionada", registro, umbral)

    filas = [(gravedad(pn, f.get("rol", "")), pn, p, f, m) for pn, p, f, m in hall]
    orden = {"ALTA": 0, "MEDIA": 1, "INFORMATIVA": 2}
    filas.sort(key=lambda x: orden[x[0]])

    lineas = [
        f"# Revisión de conflictos: {enc['cliente'].get('nombre')} ({enc['cliente'].get('id')})",
        "",
        f"Asunto: {enc.get('asunto', '')}",
        f"Registro revisado: {a.registro} ({len(registro)} filas). Umbral de similitud: {umbral:.0%}.",
        "",
    ]
    if not filas:
        lineas.append("Sin coincidencias en el registro. Esto no reemplaza preguntar al cliente por sus contrapartes.")
    else:
        lineas += [
            "| Gravedad | Papel en el encargo nuevo | Parte | Coincide con | Rol en el registro | Cliente vinculado | Asunto previo | Motivo |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for g, pn, p, f, m in filas:
            lineas.append(
                f"| {g} | {pn} | {p.get('nombre')} ({p.get('id')}) | {f.get('nombre')} ({f.get('id')}) | "
                f"{f.get('rol')} | {f.get('cliente_vinculado')} | {f.get('asunto')} | {m} |"
            )
        lineas += ["", "Decide Alexis Ruiz. Anotar la decisión en la ficha de aceptación."]

    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.salida).write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"{len(filas)} coincidencias. Informe: {a.salida}")
    sys.exit(1 if any(g != "INFORMATIVA" for g, *_ in filas) else 0)


if __name__ == "__main__":
    main()
