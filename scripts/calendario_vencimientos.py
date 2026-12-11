"""Calendario de vencimientos tributarios por cliente.

Uso:
    python -I scripts/calendario_vencimientos.py ejemplos/clientes.csv 2027 salidas/calendario_2027.xlsx

Columnas de clientes.csv:
    ruc, razon_social, tipo (sociedad | persona_natural),
    contribuyente_especial (si/no), regimen (general | rimpe_emprendedor | rimpe_negocio_popular),
    iva (mensual | semestral | no), agente_retencion (si/no), sector_publico (si/no),
    galapagos (si/no), ciudad (para feriados locales), utilidades_no_distribuidas (si/no),
    isd_tarjeta_exterior (si/no: consumos o pagos al exterior con tarjeta de crédito; columna opcional)

Reglas (todas en config/parametros_2026.json, con su base legal):
  - Día según el noveno dígito del RUC: 1->10, 2->12, ... 0->28 (RALORTI arts. 72, 102, 158 y 236).
  - Contribuyentes especiales: día 11; si es inhábil, pasa al siguiente día hábil (RALORTI art. 254).
  - Sector público: día 20. Galápagos: día 28 (RALORTI arts. 72 y 158).
  - Inhábil: pasa al siguiente día hábil; si eso cae en el mes siguiente, se adelanta al último día hábil
    del mes (RALORTI arts. 72, 102 y 158).
  - Los feriados salen de config/feriados.json (NO verificado: cárguelos del calendario oficial).
Genera un Excel y un archivo .ics para importar en Google Calendar u Outlook.
"""
import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import CONFIG, cargar_parametros, valor  # noqa: E402

MESES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def si(x):
    return str(x).strip().lower() in ("si", "sí", "s", "1", "true", "x")


def cargar_feriados(anio, ciudad):
    f = json.loads((CONFIG / "feriados.json").read_text(encoding="utf-8"))
    fechas = set(f.get("nacionales", {}).get(str(anio), []))
    fechas |= set(f.get("locales", {}).get(str(ciudad).upper(), {}).get(str(anio), []))
    return {date.fromisoformat(x) for x in fechas}, f.get("estado", "no_verificado")


def habil(d, feriados):
    return d.weekday() < 5 and d not in feriados


def ajustar(d, feriados, especial):
    original = d
    while not habil(d, feriados):
        d += timedelta(days=1)
    if not especial and d.month != original.month:
        d = original
        while not habil(d, feriados):
            d -= timedelta(days=1)
    return d


def dia_cliente(c, p, regla_normal=True):
    if si(c.get("contribuyente_especial")):
        v, _, b = valor(p, "vencimientos", "contribuyente_especial_dia")
        return v, True, b
    if si(c.get("sector_publico")):
        v, _, b = valor(p, "vencimientos", "estado_empresas_publicas_dia")
        return v, False, b
    if si(c.get("galapagos")):
        v, _, b = valor(p, "vencimientos", "galapagos_dia")
        return v, False, b
    tabla, _, b = valor(p, "vencimientos", "dia_por_noveno_digito")
    ruc = "".join(ch for ch in str(c["ruc"]) if ch.isdigit())
    if len(ruc) < 9:
        raise ValueError(f"RUC o cédula inválido: {c['ruc']}")
    return tabla[ruc[8]], False, b


def obligaciones(c, anio, p):
    """Devuelve (obligación, período, año, mes_vencimiento, base, estado_regla)."""
    o = []
    regimen = (c.get("regimen") or "general").strip().lower()
    iva = (c.get("iva") or "mensual").strip().lower()
    # IVA
    if regimen == "rimpe_negocio_popular":
        pass  # LRTI art. 97.9: no declaran IVA
    elif regimen == "rimpe_emprendedor" or iva == "semestral":
        base = "RALORTI art. 236 (RIMPE emprendedor)" if regimen == "rimpe_emprendedor" else "RALORTI art. 158 (semestral)"
        o.append(("IVA semestral", f"julio-diciembre {anio - 1}", anio, 1, base, "verificado"))
        o.append(("IVA semestral", f"enero-junio {anio}", anio, 7, base, "verificado"))
    elif iva == "mensual":
        for m in range(1, 13):
            pa, pm = (anio - 1, 12) if m == 1 else (anio, m - 1)
            o.append(("IVA mensual", f"{MESES[pm]} {pa}", anio, m, "RALORTI art. 158", "verificado"))
    # Retenciones en la fuente de renta
    if si(c.get("agente_retencion")) and not regimen.startswith("rimpe"):
        for m in range(1, 13):
            pa, pm = (anio - 1, 12) if m == 1 else (anio, m - 1)
            o.append(("Retenciones en la fuente de renta", f"{MESES[pm]} {pa}", anio, m, "RALORTI art. 102", "verificado"))
    if si(c.get("agente_retencion")) and regimen == "rimpe_emprendedor":
        for per, m in ((f"julio-diciembre {anio - 1}", 1), (f"enero-junio {anio}", 7)):
            o.append(("Retenciones en la fuente (renta e IVA) RIMPE, semestral", per, anio, m,
                      "sri.gob.ec/rimpe: las retenciones del RIMPE emprendedor se declaran y pagan en forma semestral", "verificado_portal_sri"))
    # Renta anual
    if regimen.startswith("rimpe"):
        es_soc = c.get("tipo", "").strip().lower() == "sociedad" and regimen == "rimpe_emprendedor"
        o.append(("Impuesto a la renta RIMPE" + (" sociedad" if es_soc else ""), f"ejercicio {anio - 1}", anio, 4 if es_soc else 5,
                  "LRTI art. 97.8 y RALORTI art. 230 (tope: junio); mes y día según sri.gob.ec/rimpe "
                  "(Res. NAC-DGERCGC21-00000060 y NAC-DGERCGC24-00000027, texto no leído)",
                  "verificado_portal_sri"))
    elif c.get("tipo", "").strip().lower() == "sociedad":
        o.append(("Impuesto a la renta sociedades", f"ejercicio {anio - 1}", anio, 4, "RALORTI art. 72 num. 1", "verificado"))
    else:
        o.append(("Impuesto a la renta persona natural", f"ejercicio {anio - 1}", anio, 3, "RALORTI art. 72 num. 2", "verificado"))
    # Pago a cuenta sobre utilidades no distribuidas
    if si(c.get("utilidades_no_distribuidas")):
        o.append(("Pago a cuenta utilidades no distribuidas (pago único o cuota 1)", f"saldo al 31-jul-{anio}", anio, 8,
                  "LRTI art. 39.2.1; RALORTI art. innumerado (DE 191); Res. NAC-DGERCGC26-00000026. Fechas de agosto confirmadas en la presentación oficial del SRI (FORO_DIVIDENDOS.pdf)",
                  "verificado_portal_sri"))
        for m in (9, 10):
            o.append((f"Pago a cuenta utilidades no distribuidas (cuota {m - 7}, si eligió cuotas)", f"saldo al 31-jul-{anio}", anio, m,
                      "RALORTI art. innumerado (DE 191); cuotas en septiembre y octubre según la presentación del SRI (día no confirmado: se usa el del noveno dígito)", "no_verificado_dia"))
    # ISD por consumos con tarjeta de crédito en el exterior (declaración anual acumulada)
    if si(c.get("isd_tarjeta_exterior")):
        o.append(("ISD consumos con tarjeta en el exterior (anual acumulada)", f"ejercicio {anio - 1}", anio, 4,
                  "Res. NAC-DGERCGC25-00000009 (reforma NAC-DGERCGC16-00000191 art. 21): declaración anual en abril, "
                  "día según noveno dígito. Para contribuyentes especiales la resolución no fija el día 11: se usa el día del cliente",
                  "verificado"))
    return o


def ics(eventos, ruta):
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//despacho-tributario//calendario//ES"]
    for i, e in enumerate(eventos):
        d = date.fromisoformat(e["vencimiento"])
        out += ["BEGIN:VEVENT", f"UID:{e['ruc']}-{i}@despacho-tributario",
                f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
                f"SUMMARY:{e['obligacion']} - {e['razon_social']} ({e['periodo']})",
                f"DESCRIPTION:RUC {e['ruc']}. Base: {e['base_legal']}. Estado: {e['estado']}".replace(";", "\\;").replace(",", "\\,"),
                "BEGIN:VALARM", "TRIGGER:-P3D", "ACTION:DISPLAY", "DESCRIPTION:Vence en 3 días", "END:VALARM",
                "END:VEVENT"]
    out.append("END:VCALENDAR")
    Path(ruta).write_text("\r\n".join(out) + "\r\n", encoding="utf-8")


def main(clientes_csv, anio, salida):
    anio = int(anio)
    p = cargar_parametros()
    with open(clientes_csv, encoding="utf-8-sig") as fh:
        clientes = list(csv.DictReader(fh))
    eventos, avisos = [], []
    for c in clientes:
        fer, est_fer = cargar_feriados(anio, c.get("ciudad", ""))
        if not fer:
            avisos.append(f"{c['razon_social']}: sin feriados cargados para {anio} ({c.get('ciudad')}); solo se trasladan sábados y domingos.")
        dia, especial, b_dia = dia_cliente(c, p)
        for nombre, periodo, a, m, base, est in obligaciones(c, anio, p):
            legal = date(a, m, dia)
            venc = ajustar(legal, fer, especial)
            eventos.append({"ruc": c["ruc"], "razon_social": c["razon_social"], "obligacion": nombre,
                            "periodo": periodo, "fecha_legal": legal.isoformat(), "vencimiento": venc.isoformat(),
                            "dia_semana": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"][venc.weekday()],
                            "trasladado": "sí" if venc != legal else "",
                            "regla_dia": b_dia + (" (contribuyente especial)" if especial else ""),
                            "base_legal": base,
                            "estado": est + (f" / feriados: {est_fer}" if fer else " / feriados no cargados")})
    eventos.sort(key=lambda e: (e["vencimiento"], e["razon_social"]))
    wb = Workbook()
    ws = wb.active
    ws.title = f"Vencimientos {anio}"
    cols = list(eventos[0].keys()) if eventos else ["sin datos"]
    ws.append(cols)
    for e in eventos:
        ws.append([e[k] for k in cols])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for col, w in zip("ABCDEFGHIJKL", (15, 30, 45, 22, 12, 12, 10, 9, 40, 60, 22)):
        ws.column_dimensions[col].width = w
    wa = wb.create_sheet("Avisos")
    wa.append(["Aviso"])
    for a in sorted(set(avisos)) or ["Sin avisos"]:
        wa.append([a])
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    wb.save(salida)
    ics(eventos, str(Path(salida).with_suffix(".ics")))
    print(f"{len(clientes)} clientes, {len(eventos)} vencimientos -> {salida} y {Path(salida).with_suffix('.ics')}")
    for a in sorted(set(avisos)):
        print("  ! " + a)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
