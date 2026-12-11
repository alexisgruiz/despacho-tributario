"""Precios de transferencia: monto acumulado de operaciones con partes relacionadas, obligaciones
(anexo OPR e informe integral), plazo estimado y exposición a multas.

Uso:
    python -I scripts/pt_umbral.py OPERACIONES.csv salidas/pt_umbral.xlsx --ruc 1790000001001 \
        --estrato contribuyentes_especiales --ejercicio 2026

OPERACIONES.csv (una fila por operación o por grupo de operaciones homogéneas):
    parte,id_parte,pais,vinculo,localizacion,tipo,concepto,monto,exclusion
      vinculo:      capital | administracion | control | proporcion_transacciones | paraiso_fiscal | otro
      localizacion: local | exterior
      tipo:         ingreso | egreso | activo | pasivo   (Res. NAC-DGERCGC15-00000455 art. 11)
      exclusion:    vacío, o el código a–h de config/precios_transferencia.json
                    (lo asigna el profesional; el script no decide exclusiones)

Todo umbral, plazo y multa sale de config/precios_transferencia.json. El script se detiene si falta
un dato indispensable y no inventa fechas: el plazo concreto se muestra como estimación (inferido).
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import cargar_parametros  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
TIPOS = {"ingreso", "egreso", "activo", "pasivo"}
LOCALIZ = {"local", "exterior"}
VINCULOS = {"capital", "administracion", "control", "proporcion_transacciones", "paraiso_fiscal", "otro"}


def leer_operaciones(ruta, codigos):
    ops, errores = [], []
    with open(ruta, encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            r = {k: (v or "").strip() for k, v in r.items()}
            try:
                r["monto"] = abs(float(r["monto"].replace(",", "")))
            except ValueError:
                errores.append(f"Fila {i}: monto no numérico ({r.get('monto')})")
                continue
            if r["tipo"] not in TIPOS:
                errores.append(f"Fila {i}: tipo '{r['tipo']}' no es ingreso/egreso/activo/pasivo")
            if r["localizacion"] not in LOCALIZ:
                errores.append(f"Fila {i}: localizacion '{r['localizacion']}' no es local/exterior")
            if r["vinculo"] not in VINCULOS:
                errores.append(f"Fila {i}: vinculo '{r['vinculo']}' no reconocido")
            if r["exclusion"] and r["exclusion"] not in codigos:
                errores.append(f"Fila {i}: código de exclusión '{r['exclusion']}' no existe")
            r["fila"] = i
            ops.append(r)
    if errores:
        raise SystemExit("Errores en el archivo de operaciones:\n" + "\n".join(errores))
    return ops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("operaciones")
    ap.add_argument("salida")
    ap.add_argument("--ruc", required=True)
    ap.add_argument("--estrato", required=True, choices=["grandes_contribuyentes", "contribuyentes_especiales", "otros"],
                    help="Categoría al 1 de enero del ejercicio (Res. 15-00000455 art. 12)")
    ap.add_argument("--ejercicio", type=int, required=True)
    a = ap.parse_args()

    pt = json.loads((RAIZ / "config" / "precios_transferencia.json").read_text(encoding="utf-8"))
    codigos = pt["exclusiones_monto_acumulado"]["codigos"]
    ops = leer_operaciones(a.operaciones, codigos)

    u_anexo = pt["umbrales"]["anexo_opr"]["valor"]
    u_ipt = pt["umbrales"]["informe_integral"]["valor"]
    adv = []

    computables = [o for o in ops if not o["exclusion"]]
    excluidas = [o for o in ops if o["exclusion"]]
    total = round(sum(o["monto"] for o in ops), 2)
    acumulado = round(sum(o["monto"] for o in computables), 2)

    for o in computables:
        if o["localizacion"] == "local":
            adv.append(f"Fila {o['fila']} ({o['parte']}): operación local sin código de exclusión. Por regla general las "
                       "operaciones locales se excluyen (literal h), salvo sus excepciones: el profesional debe decidir.")
        if o["vinculo"] == "proporcion_transacciones":
            adv.append(f"Fila {o['fila']} ({o['parte']}): vinculada solo por proporción de transacciones. La transitoria "
                       "de la Res. 15-00000455 (versión 2015) dice que estas no se suman para los umbrales: confirmar texto vigente.")
    for o in ops:
        if o["vinculo"] == "paraiso_fiscal":
            adv.append(f"Fila {o['fila']} ({o['parte']}, {o['pais']}): parte relacionada por paraíso fiscal o menor imposición. "
                       "Confirmar que el país sigue en la lista vigente (salieron Andorra, Panamá y EAU en 2025).")

    obliga_anexo = acumulado > u_anexo
    obliga_ipt = acumulado > u_ipt

    # Plazo: regla verificada (dos meses desde la exigibilidad de la renta); fecha concreta inferida.
    param = cargar_parametros(a.ejercicio) if (RAIZ / "config" / f"parametros_{a.ejercicio}.json").exists() else cargar_parametros(2026)
    dias = param["vencimientos"]["dia_por_noveno_digito"]["valor"]
    noveno = a.ruc[8] if len(a.ruc) >= 9 else None
    dia_txt = f"día {dias.get(noveno, '?')} según noveno dígito {noveno} (RALORTI art. 72)"
    if a.estrato != "otros":
        dia_txt += ", o día 11 si es contribuyente especial (RALORTI art. 254)"
    plazo_txt = (f"Regla: hasta dos meses después del vencimiento de la renta del ejercicio {a.ejercicio} (RALORTI art. 84). "
                 f"Estimación (inferido, no verificado): junio de {a.ejercicio + 1}, {dia_txt}. Confirmar en el portal del SRI.")

    m = pt["multas"]
    exp = []
    if obliga_anexo:
        exp.append(("No presentar el anexo OPR", m["no_presentacion_anexo"][a.estrato]))
    if obliga_ipt:
        exp.append(("No presentar el informe integral", m["no_presentacion_informe"][a.estrato]))
    if obliga_anexo or obliga_ipt:
        exp.append(("Información incompleta o inexacta, por obligación, liquidación voluntaria", m["incompleta_inexacta_liquidacion_voluntaria"][a.estrato]))
        exp.append(("Información incompleta o inexacta, por obligación, detectada por el SRI", m["incompleta_inexacta_detectada_por_sri"][a.estrato]))
        exp.append(("Presentación tardía, por obligación, liquidación voluntaria", m["tardia_liquidacion_voluntaria"][a.estrato]))
        exp.append(("Presentación tardía, por obligación, liquidada por el SRI", m["tardia_liquidada_por_sri"][a.estrato]))

    for clave in ("exclusiones_monto_acumulado", "ficha_tecnica_ipt"):
        if pt[clave]["estado"] != "verificado":
            adv.append(f"[{pt[clave]['estado'].upper()}] {clave}: {pt[clave]['base']}")

    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen"
    filas = [
        ("Concepto", "Valor", "Base legal / estado"),
        ("Ejercicio", a.ejercicio, ""),
        ("RUC", a.ruc, ""),
        ("Estrato para multas", a.estrato, m["base"]),
        ("Total de operaciones con partes relacionadas (USD)", total, "Suma de la columna monto"),
        ("Operaciones excluidas (USD)", round(total - acumulado, 2), pt["exclusiones_monto_acumulado"]["base"]),
        ("Monto acumulado computable (USD)", acumulado, "Res. NAC-DGERCGC15-00000455 arts. 2 y 3"),
        ("Umbral anexo OPR (superior a, USD)", u_anexo, f"{pt['umbrales']['anexo_opr']['base']} [{pt['umbrales']['anexo_opr']['estado']}]"),
        ("Umbral informe integral (superior a, USD)", u_ipt, f"{pt['umbrales']['informe_integral']['base']} [{pt['umbrales']['informe_integral']['estado']}]"),
        ("¿Presenta anexo OPR?", "SÍ" if obliga_anexo else "NO", ""),
        ("¿Presenta informe integral?", "SÍ" if obliga_ipt else "NO", ""),
        ("Exenciones del régimen", pt["exenciones_regimen"]["valor"], pt["exenciones_regimen"]["base"]),
        ("Plazo", plazo_txt, pt["plazo"]["fecha_concreta"]["base"]),
        ("Fecha de corte de la normativa", pt["_meta"]["fecha_corte"], ""),
    ]
    for f in filas:
        ws.append(f)
    ws.append(())
    ws.append(("Exposición a multas (USD, por obligación)", "", m["base"]))
    for e in exp:
        ws.append((e[0], e[1], ""))

    ws2 = wb.create_sheet("Operaciones")
    cab = ["fila", "parte", "id_parte", "pais", "vinculo", "localizacion", "tipo", "concepto", "monto", "exclusion", "motivo_exclusion"]
    ws2.append(cab)
    for o in ops:
        ws2.append([o["fila"], o["parte"], o["id_parte"], o["pais"], o["vinculo"], o["localizacion"], o["tipo"],
                    o["concepto"], o["monto"], o["exclusion"], codigos.get(o["exclusion"], "")])

    ws3 = wb.create_sheet("Por_parte_y_tipo")
    ws3.append(["parte", "tipo", "monto_computable", "monto_excluido"])
    agg = defaultdict(lambda: [0.0, 0.0])
    for o in ops:
        agg[(o["parte"], o["tipo"])][1 if o["exclusion"] else 0] += o["monto"]
    for (p, t), (c, e) in sorted(agg.items()):
        ws3.append([p, t, round(c, 2), round(e, 2)])

    ws4 = wb.create_sheet("Advertencias")
    ws4.append(["Advertencia"])
    for x in adv or ["Ninguna"]:
        ws4.append([x])

    for s in wb.worksheets:
        for c in s[1]:
            c.font = Font(bold=True)
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    wb.save(a.salida)
    print(f"Acumulado computable USD {acumulado:,.2f} de USD {total:,.2f}. Anexo: {'SÍ' if obliga_anexo else 'NO'}. "
          f"Informe integral: {'SÍ' if obliga_ipt else 'NO'}. Advertencias: {len(adv)}. Archivo: {a.salida}")


if __name__ == "__main__":
    main()
