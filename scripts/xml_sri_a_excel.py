"""XML de comprobantes electrónicos del SRI -> Excel.

Uso:
    python -I scripts/xml_sri_a_excel.py CARPETA_XML salidas/comprobantes.xlsx

Lee facturas (01), notas de crédito (04), notas de débito (05), liquidaciones de compra (03)
y comprobantes de retención (07, versiones 1.x y 2.x). Acepta el XML "autorizado"
(<autorizacion> con el comprobante en CDATA) y el XML del comprobante solo.

Hojas que genera:
  Comprobantes  una fila por comprobante, con las bases de IVA por código de porcentaje
  Retenciones   una fila por cada línea de retención
  Revision      archivos que no se pudieron leer y advertencias (IVA con una tarifa distinta de la vigente, etc.)

Los códigos de porcentaje de IVA siguen la Ficha Técnica de Comprobantes Electrónicos del SRI.
ESTADO: verificado con la Ficha Técnica Offline v2.34 (julio de 2026), Tabla 17 (tarifas de IVA),
Tabla 16 (códigos de impuesto) y Tabla 19 (impuesto a retener: 1 renta, 2 IVA, 6 ISD).
Revise CODIGOS_IVA si el SRI publica una versión nueva.
"""
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import cargar_parametros, valor  # noqa: E402

TIPOS = {"01": "Factura", "03": "Liquidación de compra", "04": "Nota de crédito",
         "05": "Nota de débito", "06": "Guía de remisión", "07": "Retención"}
# codigoPorcentaje del IVA (codigo=2). Ficha Técnica Offline v2.34, Tabla 17.
CODIGOS_IVA = {"0": "0%", "2": "12%", "3": "14%", "4": "15%", "5": "5%",
               "6": "No objeto", "7": "Exento", "8": "IVA diferenciado", "10": "13%"}
TASA_CODIGO = {"0": 0, "2": 0.12, "3": 0.14, "4": 0.15, "5": 0.05, "10": 0.13}


def t(nodo, ruta, defecto=""):
    if nodo is None:
        return defecto
    x = nodo.find(ruta)
    return x.text.strip() if x is not None and x.text else defecto


def primero(nodo, *rutas):
    for r in rutas:
        x = nodo.find(r)
        if x is not None:
            return x
    return None


def d(txt):
    try:
        return Decimal(txt) if txt not in ("", None) else Decimal("0")
    except Exception:
        return Decimal("0")


def extraer_comprobante(ruta):
    """Devuelve (raiz_del_comprobante, datos_de_autorizacion)."""
    raiz = ET.parse(ruta).getroot()
    aut = {}
    # quitar espacios de nombres
    for el in raiz.iter():
        if "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    if raiz.tag in ("autorizacion", "RespuestaAutorizacionComprobante") or raiz.find(".//comprobante") is not None:
        a = raiz if raiz.tag == "autorizacion" else raiz.find(".//autorizacion")
        aut = {"estado": t(a, "estado"), "numeroAutorizacion": t(a, "numeroAutorizacion"),
               "fechaAutorizacion": t(a, "fechaAutorizacion")}
        cdata = t(a if a is not None else raiz, "comprobante")
        raiz = ET.fromstring(cdata.encode("utf-8"))
    return raiz, aut


def impuestos_iva(nodo_totales):
    bases, ivas = {}, {}
    if nodo_totales is None:
        return bases, ivas
    for imp in list(nodo_totales):
        if t(imp, "codigo") != "2":
            continue
        cp = t(imp, "codigoPorcentaje")
        bases[cp] = bases.get(cp, Decimal(0)) + d(t(imp, "baseImponible"))
        ivas[cp] = ivas.get(cp, Decimal(0)) + d(t(imp, "valor"))
    return bases, ivas


def procesar(ruta, tarifa_vigente):
    raiz, aut = extraer_comprobante(ruta)
    it = raiz.find("infoTributaria")
    cod = t(it, "codDoc")
    base = {
        "archivo": Path(ruta).name,
        "tipo": TIPOS.get(cod, cod), "codDoc": cod,
        "numero": f"{t(it, 'estab')}-{t(it, 'ptoEmi')}-{t(it, 'secuencial')}",
        "claveAcceso": t(it, "claveAcceso"),
        "ruc_emisor": t(it, "ruc"), "razon_social_emisor": t(it, "razonSocial"),
        "ambiente": t(it, "ambiente"),
        "estado_autorizacion": aut.get("estado", "(sin envoltura de autorización)"),
        "fecha_autorizacion": aut.get("fechaAutorizacion", ""),
    }
    alertas, retenciones = [], []
    if cod == "07":
        info = raiz.find("infoCompRetencion")
        base.update({"fecha_emision": t(info, "fechaEmision"),
                     "id_receptor": t(info, "identificacionSujetoRetenido"),
                     "razon_social_receptor": t(info, "razonSocialSujetoRetenido"),
                     "periodo_fiscal": t(info, "periodoFiscal")})
        lineas = []
        for ds in raiz.findall(".//docSustento"):  # versión 2.x
            for r in ds.findall(".//retencion"):
                lineas.append((t(ds, "numDocSustento"), t(ds, "codDocSustento"), r))
        for r in raiz.findall("./impuestos/impuesto"):  # versión 1.x
            lineas.append((t(r, "numDocSustento"), t(r, "codDocSustento"), r))
        total = Decimal(0)
        for num, codsus, r in lineas:
            vr = d(t(r, "valorRetenido"))
            total += vr
            retenciones.append({**{k: base[k] for k in ("archivo", "numero", "claveAcceso", "ruc_emisor",
                                                       "razon_social_emisor", "fecha_emision", "id_receptor")},
                                "doc_sustento": num, "codDocSustento": codsus,
                                "impuesto": {"1": "Renta", "2": "IVA", "6": "ISD"}.get(t(r, "codigo"), t(r, "codigo")),
                                "codigoRetencion": t(r, "codigoRetencion"),
                                "base_imponible": float(d(t(r, "baseImponible"))),
                                "porcentaje": float(d(t(r, "porcentajeRetener"))),
                                "valor_retenido": float(vr)})
        base["total"] = float(total)
        return base, retenciones, alertas

    info = primero(raiz, "infoFactura", "infoNotaCredito", "infoNotaDebito", "infoLiquidacionCompra")
    if info is None:
        alertas.append("estructura no reconocida")
        return base, retenciones, alertas
    base.update({"fecha_emision": t(info, "fechaEmision"),
                 "id_receptor": t(info, "identificacionComprador") or t(info, "identificacionProveedor"),
                 "razon_social_receptor": t(info, "razonSocialComprador") or t(info, "razonSocialProveedor"),
                 "doc_modificado": t(info, "numDocModificado")})
    tot = primero(info, "totalConImpuestos", "impuestos")
    bases, ivas = impuestos_iva(tot)
    for cp, nombre in CODIGOS_IVA.items():
        base[f"base_{nombre}"] = float(bases.get(cp, 0))
    base["iva_total"] = float(sum(ivas.values()))
    base["subtotal"] = float(d(t(info, "totalSinImpuestos")))
    base["descuento"] = float(d(t(info, "totalDescuento")))
    base["total"] = float(d(t(info, "importeTotal") or t(info, "valorModificacion") or t(info, "valorTotal")))
    for cp in bases:
        if cp not in CODIGOS_IVA:
            alertas.append(f"código de IVA desconocido {cp}")
        tasa = TASA_CODIGO.get(cp)
        if tasa and abs(float(bases[cp]) * tasa - float(ivas[cp])) > 0.02:
            alertas.append(f"IVA {CODIGOS_IVA.get(cp)} no cuadra: base {bases[cp]} x {tasa} != {ivas[cp]}")
        if tasa and tasa not in (0, tarifa_vigente) and cp != "5":
            alertas.append(f"IVA {CODIGOS_IVA[cp]} distinto de la tarifa general vigente ({tarifa_vigente:.0%}); revise la fecha y el decreto")
    if base["estado_autorizacion"] not in ("AUTORIZADO", "(sin envoltura de autorización)"):
        alertas.append(f"estado de autorización: {base['estado_autorizacion']}")
    return base, retenciones, alertas


def a_hoja(wb, nombre, filas):
    ws = wb.create_sheet(nombre)
    if not filas:
        ws.append(["(sin datos)"])
        return
    cols = list(dict.fromkeys(k for f in filas for k in f))
    ws.append(cols)
    for f in filas:
        ws.append([f.get(c, "") for c in cols])
    for i, c in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(i)].width = max(12, min(45, len(c) + 4))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def main(carpeta, salida):
    param = cargar_parametros()
    tarifa, _, _ = valor(param, "iva", "tarifa_general")
    comps, rets, revision = [], [], []
    archivos = sorted(Path(carpeta).rglob("*.xml"))
    for ruta in archivos:
        try:
            c, r, a = procesar(ruta, tarifa)
            comps.append(c)
            rets.extend(r)
            for x in a:
                revision.append({"archivo": ruta.name, "numero": c.get("numero"), "observacion": x})
        except Exception as e:  # el archivo queda registrado; no se adivina su contenido
            revision.append({"archivo": ruta.name, "numero": "", "observacion": f"no se pudo leer: {e}"})
    wb = Workbook()
    wb.remove(wb.active)
    a_hoja(wb, "Comprobantes", comps)
    a_hoja(wb, "Retenciones", rets)
    a_hoja(wb, "Revision", revision)
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    wb.save(salida)
    print(f"{len(archivos)} XML leídos: {len(comps)} comprobantes, {len(rets)} líneas de retención, "
          f"{len(revision)} observaciones -> {salida}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
