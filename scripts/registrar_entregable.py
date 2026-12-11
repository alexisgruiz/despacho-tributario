"""Anota un entregable firmado en calidad/registros/entregables.csv.

Uso:
    python -I scripts/registrar_entregable.py ENTREGABLE.md --cliente-id RUC --cliente "Nombre" \
        --tipo memo --linea asesoria --revision APROBADO --firmante "Alexis Ruiz" [--codigo X]

Lee del entregable las citas de norma, el nivel de confianza y la fecha de corte (con las mismas
reglas que verificar_entregable.py). Solo se registra lo que ya firmó el profesional: el script
exige --firmante. Escribe únicamente en calidad/registros/ (registro interno del despacho, no
archivos del cliente).
"""
import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path

import importlib.util

RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "calidad" / "registros" / "entregables.csv"
CAMPOS = ["fecha", "codigo", "cliente_id", "cliente", "tipo", "linea", "ruta", "normas_citadas",
          "nivel_confianza", "fecha_corte", "revisor", "resultado_revision", "firmante"]


def cargar_verificador():
    spec = importlib.util.spec_from_file_location("verificar_entregable", RAIZ / "scripts" / "verificar_entregable.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entregable")
    ap.add_argument("--cliente-id", required=True)
    ap.add_argument("--cliente", required=True)
    ap.add_argument("--tipo", required=True, help="memo, papel_trabajo, declaracion, alerta, informe_pt, escrito")
    ap.add_argument("--linea", required=True, help="cumplimiento, cierre_ir, asesoria, precios_transferencia, controversia, vigilancia")
    ap.add_argument("--revision", required=True, choices=["APROBADO", "APROBADO CON OBSERVACIONES"])
    ap.add_argument("--revisor", default="revisor-calidad")
    ap.add_argument("--firmante", required=True)
    ap.add_argument("--codigo", default="")
    ap.add_argument("--registro", default=str(REGISTRO), help="Solo para pruebas")
    a = ap.parse_args()
    registro = Path(a.registro)

    v = cargar_verificador()
    cfg = json.loads((RAIZ / "config" / "calidad.json").read_text(encoding="utf-8"))
    texto = Path(a.entregable).read_text(encoding="utf-8")
    secs = v.secciones(texto)
    citas = v.extraer_citas(texto, cfg["siglas_normas"].keys())
    res = sorted(set(re.findall(r"NAC-[A-Z]+\d{2}-\d{8}", texto)))
    nivel_txt = (v.buscar_seccion(secs, "Nivel de confianza") or "").upper()
    nivel = next((n for n in cfg["escala_confianza"]["niveles"] if re.search(rf"\b{n}\b", nivel_txt)), "")
    m = re.search(r"\d{4}-\d{2}-\d{2}", v.buscar_seccion(secs, "Fecha de corte") or "")

    fila = {
        "fecha": date.today().isoformat(),
        "codigo": a.codigo,
        "cliente_id": a.cliente_id,
        "cliente": a.cliente,
        "tipo": a.tipo,
        "linea": a.linea,
        "ruta": a.entregable,
        "normas_citadas": "; ".join([f"{s} art. {n}" for s, n in citas] + res),
        "nivel_confianza": nivel,
        "fecha_corte": m.group(0) if m else "",
        "revisor": a.revisor,
        "resultado_revision": a.revision,
        "firmante": a.firmante,
    }
    nuevo = not registro.exists() or registro.stat().st_size == 0
    registro.parent.mkdir(parents=True, exist_ok=True)
    with registro.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if nuevo:
            w.writeheader()
        w.writerow(fila)
    print(f"Registrado: {a.entregable} ({nivel or 'sin nivel'}, {len(citas)} citas).")


if __name__ == "__main__":
    main()
