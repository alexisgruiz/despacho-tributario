"""Conciliación tributaria y cálculo del impuesto a la renta (ejercicio 2026).

Uso:
    python -I scripts/conciliacion_ir.py ejemplos/conciliacion_sociedad.json salidas/conciliacion.xlsx
    python -I scripts/conciliacion_ir.py ejemplos/renta_persona_natural.json salidas/renta_pn.xlsx

El archivo de entrada (JSON) indica "tipo": "sociedad" o "persona_natural". Vea los ejemplos.
Cada línea del resultado lleva su base legal. Los parámetros que no están verificados se
muestran en la hoja "Advertencias", y si un dato es indispensable y falta, el script se detiene
en vez de suponerlo.

Sociedades: RALORTI art. 46 (conciliación), LRTI art. 11 (pérdidas), art. 37 (tarifa), art. 47 (crédito).
Personas naturales: LRTI art. 36 lit. a) (tabla) y art. innumerado después del art. 10 (rebaja por gastos personales).
No modela: reducciones de los arts. 37.1 y 37.2, regímenes especiales, RIMPE ni la deducción de cada gasto.
"""
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import advertencias_de, aplicar_tabla, cargar_parametros, valor  # noqa: E402


def g(e, k):
    return float(e.get(k, 0) or 0)


def sociedad(e, p):
    L, adv = [], []
    tarifa, est_t, b_t = valor(p, "renta_sociedades", "tarifa", exigir_verificado=True)
    recargo, est_r, b_r = valor(p, "renta_sociedades", "recargo_puntos", exigir_verificado=True)
    lim_perd, _, b_p = valor(p, "renta_sociedades", "limite_amortizacion_perdidas", exigir_verificado=True)

    u = g(e, "utilidad_contable")
    L.append(("Utilidad (pérdida) contable del ejercicio", u, "Estados financieros"))
    if "participacion_trabajadores" in e:
        part = g(e, "participacion_trabajadores")
        nota = "Valor ingresado por el usuario"
    else:
        pct, est_pt, b_pt = valor(p, "renta_sociedades", "participacion_trabajadores")
        adv += advertencias_de(("Participación de trabajadores", est_pt, b_pt))
        part = round(max(u, 0) * pct, 2)
        nota = f"{pct:.0%} de la utilidad contable. {b_pt}"
    L.append(("(-) Participación laboral", -part, f"RALORTI art. 46 num. 1. {nota}"))
    L.append(("(-) Ingresos exentos o no gravados", -g(e, "ingresos_exentos"), "RALORTI art. 46 num. 2"))
    L.append(("(+) Gastos no deducibles locales", g(e, "gastos_no_deducibles_locales"), "RALORTI art. 46 num. 3; LRTI art. 10 y RALORTI art. 28 (calificación del profesional)"))
    L.append(("(+) Gastos no deducibles del exterior", g(e, "gastos_no_deducibles_exterior"), "RALORTI art. 46 num. 3"))
    L.append(("(+) Gastos atribuibles a ingresos exentos", g(e, "gastos_atribuibles_ingresos_exentos"), "RALORTI art. 46 num. 4"))
    pie = e.get("participacion_atribuible_ingresos_exentos")
    if pie is None:
        pie = round(0.15 * g(e, "ingresos_exentos"), 2)
        adv.append("[CALCULADO] La participación atribuible a ingresos exentos se tomó como el 15% de esos ingresos, según la letra del RALORTI art. 46 num. 5. Si corresponde otro cálculo, ingréselo.")
    L.append(("(+) Participación laboral atribuible a ingresos exentos", float(pie), "RALORTI art. 46 num. 5"))
    L.append(("(-) Otras deducciones de ley", -g(e, "otras_deducciones"), "RALORTI art. 46 nums. 7, 10, 13, 14 y 15 (detallar en el papel de trabajo)"))
    L.append(("(+) Ajuste por precios de transferencia", g(e, "ajuste_precios_transferencia"), "RALORTI art. 46 num. 8"))
    antes_perdidas = round(sum(x[1] for x in L), 2)
    L.append(("= Utilidad gravable antes de amortizar pérdidas", antes_perdidas, ""))

    perd_pedida = g(e, "amortizacion_perdidas_solicitada")
    tope = round(max(antes_perdidas, 0) * lim_perd, 2)
    perd = min(perd_pedida, tope)
    if perd_pedida > tope:
        adv.append(f"[LIMITE] Se pidió amortizar {perd_pedida:,.2f}, pero el tope del {lim_perd:.0%} es {tope:,.2f} (LRTI art. 11). Se usó el tope.")
    L.append(("(-) Amortización de pérdidas de años anteriores", -perd, f"RALORTI art. 46 num. 6; {b_p} (hasta {lim_perd:.0%} y dentro de 5 años)"))
    bi = round(antes_perdidas - perd, 2)
    L.append(("= BASE IMPONIBLE", bi, ""))

    prop = g(e, "proporcion_con_recargo")  # 0 a 1: participación con incumplimiento o en paraíso fiscal
    if prop >= 0.5:
        prop = 1.0
    t_ef = tarifa + recargo * prop
    causado = round(max(bi, 0) * t_ef, 2)
    L.append(("Impuesto causado", causado,
              f"LRTI art. 37: {tarifa:.0%}" + (f" + {recargo:.0%} sobre la proporción {prop:.0%} (art. 37: si es 50% o más, se aplica sobre toda la base)" if prop else "")))
    for k, nombre, base in [
        ("retenciones_recibidas", "(-) Retenciones en la fuente que le efectuaron", "LRTI arts. 45 y 47"),
        ("autorretenciones", "(-) Autorretenciones (Grandes Contribuyentes)", "LRTI art. 45; RALORTI art. 92.2"),
        ("anticipo_voluntario_pagado", "(-) Anticipo voluntario pagado", "LRTI art. 41"),
        ("credito_tributario_anios_anteriores", "(-) Crédito tributario de años anteriores", "LRTI art. 47 (hasta 3 años)"),
        ("pago_a_cuenta_compensable", "(-) Pago a cuenta sobre utilidades no distribuidas (compensable)", "LRTI art. 39.2.1 (solo si se distribuyó o capitalizó; proporcional)"),
    ]:
        if g(e, k):
            L.append((nombre, -g(e, k), base))
    if g(e, "pago_a_cuenta_compensable"):
        adv.append("[REVISAR] El pago a cuenta solo se compensa desde el ejercicio en que se distribuyen o capitalizan las utilidades, y en esa proporción (LRTI art. 39.2.1).")
    neto = round(causado - sum(g(e, k) for k in ("retenciones_recibidas", "autorretenciones", "anticipo_voluntario_pagado",
                                                  "credito_tributario_anios_anteriores", "pago_a_cuenta_compensable")), 2)
    L.append(("= IMPUESTO A PAGAR" if neto >= 0 else "= SALDO A FAVOR (LRTI art. 47; RALORTI art. 79)", abs(neto), ""))
    return L, adv


def persona_natural(e, p):
    L, adv = [], []
    tramos, _, b_tab = valor(p, "renta_personas_naturales", "tabla", exigir_verificado=True)
    rg = p["renta_personas_naturales"]["rebaja_gastos_personales"]
    bi = g(e, "base_imponible")
    L.append(("Base imponible (ingresos gravados - deducciones - aportes personales al IESS)", bi, "LRTI arts. 16 y 17 (la arma el profesional)"))
    causado = aplicar_tabla(bi, tramos)
    L.append(("Impuesto según la tabla 2026", causado, b_tab))

    cfb = e.get("canasta_familiar_basica")
    if cfb is None:
        cfb, est_c, b_c = valor(p, "renta_personas_naturales", "canasta_familiar_basica_enero")
        adv += advertencias_de(("Canasta familiar básica", est_c, b_c))
    cargas = int(e.get("cargas_familiares", 0))
    if e.get("catastrofica_o_discapacidad"):
        canastas = rg["canastas_enfermedad_catastrofica"]
    elif cargas == 0:
        canastas = rg["canastas_sin_cargas"]
    else:
        tabla_c = rg.get("canastas_por_cargas", {})
        if "canastas" in e:
            canastas = float(e["canastas"])
            adv.append(f"[USUARIO] Se usaron {canastas:g} canastas para {cargas} cargas, según lo que ingresó el usuario.")
        elif tabla_c.get("valor"):
            canastas = float(tabla_c["valor"][str(min(cargas, 5))])
            adv += advertencias_de((f"Canastas por {cargas} cargas = {canastas:g}", tabla_c["estado"], tabla_c["base"]))
        else:
            raise SystemExit("Con cargas familiares hay que indicar 'canastas' (tabla del RO S 335, 20-jun-2023, pág. 19).")
    gastos = g(e, "gastos_personales")
    tope = canastas * float(cfb)
    rebaja = round(rg["porcentaje"] * min(gastos, tope), 2)
    rebaja = min(rebaja, causado)  # no genera pago en exceso
    L.append((f"(-) Rebaja por gastos personales: 18% de min(gastos {gastos:,.2f}; {canastas:g} CFB = {tope:,.2f})", -rebaja,
              rg["base"] + ". Si supera el impuesto causado, no genera devolución"))
    imp = round(causado - rebaja, 2)
    L.append(("= Impuesto causado después de la rebaja", imp, ""))
    for k, nombre in [("retenciones_recibidas", "(-) Retenciones que le efectuaron"),
                      ("anticipo_voluntario_pagado", "(-) Anticipo voluntario pagado")]:
        if g(e, k):
            L.append((nombre, -g(e, k), "LRTI arts. 41 y 47"))
    neto = round(imp - g(e, "retenciones_recibidas") - g(e, "anticipo_voluntario_pagado"), 2)
    L.append(("= IMPUESTO A PAGAR" if neto >= 0 else "= SALDO A FAVOR (LRTI art. 47; RALORTI art. 79)", abs(neto), ""))
    return L, adv


def main(entrada, salida):
    e = json.loads(Path(entrada).read_text(encoding="utf-8"))
    p = cargar_parametros(int(e.get("ejercicio", 2026)))
    L, adv = (sociedad if e["tipo"] == "sociedad" else persona_natural)(e, p)
    wb = Workbook()
    ws = wb.active
    ws.title = "Conciliacion"
    ws.append([f"{e.get('contribuyente', '')} - RUC {e.get('ruc', '')} - Ejercicio {e.get('ejercicio', 2026)}"])
    ws.append(["Concepto", "Valor USD", "Base legal"])
    for c in ws[2]:
        c.font = Font(bold=True)
    for fila in L:
        ws.append(list(fila))
        if fila[0].startswith("="):
            for c in ws[ws.max_row]:
                c.font = Font(bold=True)
    for r in ws.iter_rows(min_row=3, min_col=2, max_col=2):
        r[0].number_format = '#,##0.00'
    ws.column_dimensions["A"].width = 70
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 90
    wa = wb.create_sheet("Advertencias")
    wa.append(["Advertencia"])
    for a in adv or ["Sin advertencias: todos los parámetros usados están verificados."]:
        wa.append([a])
    wa.column_dimensions["A"].width = 140
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    wb.save(salida)
    for f in L:
        print(f"{f[0][:68]:<70}{f[1]:>14,.2f}")
    for a in adv:
        print("  ! " + a)
    print(f"-> {salida}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
