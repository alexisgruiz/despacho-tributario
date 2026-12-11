"""Precios de transferencia: rango de plena competencia (RALORTI art. 87).

Uso:
    python -I scripts/pt_rango.py COMPARABLES.csv salidas/pt_rango.xlsx --indicador-parte 0.035 \
        [--base-ajuste 25000000] [--nombre-indicador "Margen operativo (MO)"]

COMPARABLES.csv:
    nombre,pais,fuente,indicador,aceptado,motivo_rechazo
      indicador: decimal (0.052 = 5,2 %), calculado con la información financiera del año analizado
      aceptado:  si | no   (la matriz de aceptación y rechazo la decide el analista)

Calcula, con los comparables aceptados, el primer cuartil, la mediana y el tercer cuartil. Si el
indicador de la parte analizada está fuera del rango, el valor de plena competencia es la mediana
(RALORTI art. 87). Si se da --base-ajuste, cuantifica el ajuste: (mediana − indicador) × base.

RALORTI art. 87 manda usar "métodos estadísticos convencionales" sin fijar la fórmula del cuartil.
El script calcula dos métodos y los muestra juntos para ver si el resultado depende de la fórmula:
  - inclusivo: interpolación lineal sobre n−1 (como CUARTIL / QUARTILE.INC de Excel)
  - exclusivo: interpolación sobre n+1 (como CUARTIL.EXC / QUARTILE.EXC de Excel)
La elección es del profesional y se documenta en el informe.
"""
import argparse
import csv
import statistics
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font


def cuartiles(valores, metodo):
    q = statistics.quantiles(valores, n=4, method=metodo)
    return q[0], statistics.median(valores), q[2]


def evaluar(ind, q1, med, q3, base):
    dentro = q1 <= ind <= q3
    ajuste = None if dentro or base is None else round((med - ind) * base, 2)
    return dentro, ajuste


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comparables")
    ap.add_argument("salida")
    ap.add_argument("--indicador-parte", type=float, required=True)
    ap.add_argument("--base-ajuste", type=float, default=None,
                    help="Base a la que se aplica el indicador (ventas, costos totales, etc.)")
    ap.add_argument("--nombre-indicador", default="Indicador de rentabilidad")
    a = ap.parse_args()

    with open(a.comparables, encoding="utf-8") as f:
        filas = [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]
    acept = []
    for r in filas:
        if r["aceptado"].lower() not in ("si", "sí", "no"):
            raise SystemExit(f"'{r['nombre']}': aceptado debe ser si o no.")
        if r["aceptado"].lower() in ("si", "sí"):
            acept.append(float(r["indicador"]))
        elif not r.get("motivo_rechazo"):
            raise SystemExit(f"'{r['nombre']}': rechazado sin motivo. La ficha técnica exige documentarlo.")
    if len(acept) < 4:
        raise SystemExit(f"Solo {len(acept)} comparables aceptados: no alcanza para cuartiles con ambos métodos "
                         "(se necesitan al menos 4). Revise la búsqueda; no se calcula el rango.")
    acept.sort()

    res = {}
    for metodo in ("inclusive", "exclusive"):
        q1, med, q3 = cuartiles(acept, metodo)
        dentro, ajuste = evaluar(a.indicador_parte, q1, med, q3, a.base_ajuste)
        res[metodo] = (q1, med, q3, dentro, ajuste)
    coinciden = res["inclusive"][3] == res["exclusive"][3]

    wb = Workbook()
    ws = wb.active
    ws.title = "Rango"
    ws.append(["Concepto", "Inclusivo (CUARTIL.INC)", "Exclusivo (CUARTIL.EXC)", "Base"])
    ws.append(["Comparables aceptados", len(acept), len(acept), "Matriz de aceptación (hoja Comparables)"])
    ws.append(["Primer cuartil", res["inclusive"][0], res["exclusive"][0], "RALORTI art. 87 lit. c)"])
    ws.append(["Mediana", res["inclusive"][1], res["exclusive"][1], "RALORTI art. 87 lit. b)"])
    ws.append(["Tercer cuartil", res["inclusive"][2], res["exclusive"][2], "RALORTI art. 87 lit. c)"])
    ws.append([f"{a.nombre_indicador} de la parte analizada", a.indicador_parte, a.indicador_parte, "Información financiera del año analizado"])
    ws.append(["¿Dentro del rango?", "SÍ" if res["inclusive"][3] else "NO", "SÍ" if res["exclusive"][3] else "NO", "RALORTI art. 87 inc. 2"])
    if a.base_ajuste is not None:
        ws.append(["Base del ajuste", a.base_ajuste, a.base_ajuste, ""])
        ws.append(["Ajuste a la mediana (positivo = mayor utilidad gravable)", res["inclusive"][4] or 0, res["exclusive"][4] or 0,
                   "(mediana − indicador) × base, solo si está fuera del rango"])
    ws.append([])
    ws.append(["Nota", "Los dos métodos coinciden en la conclusión." if coinciden else
               "ATENCIÓN: la conclusión cambia según la fórmula del cuartil. Documentar la elegida y su sustento.", "", ""])
    ws.append(["Nota", "La fórmula del cuartil no está fijada en RALORTI art. 87 ni en la ficha técnica v3.00 leída. Elegir con criterio y revisar la ficha vigente.", "", ""])

    ws2 = wb.create_sheet("Comparables")
    ws2.append(["nombre", "pais", "fuente", "indicador", "aceptado", "motivo_rechazo"])
    for r in filas:
        ws2.append([r["nombre"], r.get("pais", ""), r.get("fuente", ""), float(r["indicador"]) if r["indicador"] else None,
                    r["aceptado"], r.get("motivo_rechazo", "")])
    for s in wb.worksheets:
        for c in s[1]:
            c.font = Font(bold=True)
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    wb.save(a.salida)
    q1, med, q3, dentro, aj = res["inclusive"]
    print(f"Inclusivo: Q1 {q1:.4f} | mediana {med:.4f} | Q3 {q3:.4f} | parte {a.indicador_parte:.4f} -> "
          f"{'dentro' if dentro else 'fuera'}{'' if aj is None else f', ajuste USD {aj:,.2f}'}. "
          f"{'Métodos coinciden.' if coinciden else 'LOS MÉTODOS NO COINCIDEN.'} Archivo: {a.salida}")


if __name__ == "__main__":
    main()
