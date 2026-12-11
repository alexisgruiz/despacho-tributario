"""Cruce de comprobantes XML del SRI contra los registros contables.

Uso:
    python -I scripts/cruce_xml_contabilidad.py salidas/comprobantes.xlsx CONTABILIDAD.(xlsx|csv) \
        salidas/cruce.xlsx --lado compras [--tolerancia 0.05]

La CONTABILIDAD debe tener estas columnas (los nombres se pueden cambiar con --col-...):
    ruc        RUC del proveedor (compras) o del cliente (ventas)
    numero     número del comprobante: 001-001-000000123 (también acepta 1-1-123)
    fecha      fecha de registro (opcional)
    base       base imponible total (suma de todas las tarifas)
    iva        IVA registrado
    total      total del comprobante (opcional)

Resultado (Excel):
  Resumen          totales y conteos por categoría
  Cuadrados        el comprobante está en ambos lados y cuadra dentro de la tolerancia
  Diferencias      está en ambos lados pero difiere la base, el IVA o el total
  Solo_XML         hay XML autorizado y no está registrado (posible gasto o crédito de IVA no tomado, o venta no declarada)
  Solo_Contable    está registrado y no tiene XML (sin sustento electrónico: revisar antes de deducir o usar el crédito)

El script solo compara datos. No califica deducibilidad ni crédito tributario: eso lo decide
el profesional con la norma (LRTI arts. 10 y 66; Reglamento de Comprobantes de Venta).
"""
import argparse
import re
from pathlib import Path

import pandas as pd


def norm_num(x):
    partes = re.findall(r"\d+", str(x))
    if len(partes) >= 3:
        return f"{int(partes[0]):03d}-{int(partes[1]):03d}-{int(partes[2]):09d}"
    return str(x).strip()


def norm_ruc(x):
    s = re.sub(r"\D", "", str(x))
    return s.zfill(13) if len(s) in (12, 13) else s


def leer(ruta, **kw):
    ruta = str(ruta)
    return pd.read_csv(ruta, dtype=str, **kw) if ruta.lower().endswith(".csv") else pd.read_excel(ruta, dtype=str, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xml_excel")
    ap.add_argument("contabilidad")
    ap.add_argument("salida")
    ap.add_argument("--lado", choices=["compras", "ventas"], required=True)
    ap.add_argument("--tolerancia", type=float, default=0.05)
    for c in ("ruc", "numero", "fecha", "base", "iva", "total"):
        ap.add_argument(f"--col-{c}", default=c)
    a = ap.parse_args()

    x = leer(a.xml_excel, sheet_name="Comprobantes")
    x = x[x["codDoc"].isin(["01", "03", "04", "05"])].copy()
    col_ruc = "ruc_emisor" if a.lado == "compras" else "id_receptor"
    x["k_ruc"] = x[col_ruc].map(norm_ruc)
    x["k_num"] = x["numero"].map(norm_num)
    signo = x["codDoc"].map(lambda c: -1 if c == "04" else 1)
    base_cols = [c for c in x.columns if c.startswith("base_")]
    x["x_base"] = x[base_cols].astype(float).sum(axis=1) * signo
    x["x_iva"] = x["iva_total"].astype(float) * signo
    x["x_total"] = x["total"].astype(float) * signo

    c = leer(a.contabilidad)
    falt = [getattr(a, f"col_{k}") for k in ("ruc", "numero", "base", "iva") if getattr(a, f"col_{k}") not in c.columns]
    if falt:
        raise SystemExit(f"Faltan columnas en la contabilidad: {falt}. Columnas encontradas: {list(c.columns)}")
    c["k_ruc"] = c[a.col_ruc].map(norm_ruc)
    c["k_num"] = c[a.col_numero].map(norm_num)
    c["c_base"] = pd.to_numeric(c[a.col_base], errors="coerce").fillna(0)
    c["c_iva"] = pd.to_numeric(c[a.col_iva], errors="coerce").fillna(0)
    c["c_total"] = pd.to_numeric(c[a.col_total], errors="coerce") if a.col_total in c.columns else c["c_base"] + c["c_iva"]
    c = c.groupby(["k_ruc", "k_num"], as_index=False).agg(
        c_base=("c_base", "sum"), c_iva=("c_iva", "sum"), c_total=("c_total", "sum"), registros=("k_num", "size"))

    m = x.merge(c, on=["k_ruc", "k_num"], how="outer", indicator=True)
    ambos = m[m["_merge"] == "both"].copy()
    for k in ("base", "iva", "total"):
        ambos[f"dif_{k}"] = (ambos[f"x_{k}"] - ambos[f"c_{k}"]).round(2)
    malos = (ambos[["dif_base", "dif_iva", "dif_total"]].abs() > a.tolerancia).any(axis=1)
    cols_x = ["k_ruc", "k_num", "tipo", "fecha_emision", "razon_social_emisor", "razon_social_receptor",
              "claveAcceso", "x_base", "x_iva", "x_total"]
    cols_c = ["k_ruc", "k_num", "c_base", "c_iva", "c_total", "registros"]
    cols_d = cols_x + ["c_base", "c_iva", "c_total", "dif_base", "dif_iva", "dif_total", "registros"]
    hojas = {
        "Cuadrados": ambos[~malos][cols_d],
        "Diferencias": ambos[malos][cols_d],
        "Solo_XML": m[m["_merge"] == "left_only"][cols_x],
        "Solo_Contable": m[m["_merge"] == "right_only"][cols_c],
    }
    resumen = pd.DataFrame([{"categoria": k, "cantidad": len(v),
                             "base": round(v.filter(regex="^(x|c)_base$").iloc[:, 0].sum(), 2) if len(v) else 0,
                             "iva": round(v.filter(regex="^(x|c)_iva$").iloc[:, 0].sum(), 2) if len(v) else 0}
                            for k, v in hojas.items()])
    dup = c[c["registros"] > 1]
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(a.salida) as w:
        resumen.to_excel(w, sheet_name="Resumen", index=False)
        pd.DataFrame({"nota": [f"Lado: {a.lado}. Tolerancia: {a.tolerancia}. Notas de crédito (04) con signo negativo.",
                               f"Comprobantes registrados más de una vez en contabilidad: {len(dup)} (columna registros > 1)."]}
                     ).to_excel(w, sheet_name="Resumen", index=False, startrow=len(resumen) + 2)
        for k, v in hojas.items():
            v.to_excel(w, sheet_name=k, index=False)
    print(resumen.to_string(index=False))
    print(f"-> {a.salida}")


if __name__ == "__main__":
    main()
