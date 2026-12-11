"""Revisión de calidad nivel 1 (automática) de un memo o papel de trabajo en Markdown.

Uso:
    python -I scripts/verificar_entregable.py ENTREGABLE.md salidas/revision_N1_NOMBRE.md

Comprueba:
  1. Que estén todas las secciones obligatorias (config/calidad.json).
  2. Que el nivel de confianza sea uno de la escala y que no queden marcadores sin llenar.
  3. Que cada cita "SIGLA art. N" (o "art. N de la SIGLA") exista en el texto cargado en
     normativa/fuentes/. Los artículos innumerados (39.2, etc.) se marcan para revisión manual.
  4. Que no se citen normas marcadas como desactualizadas.
  5. Que la conclusión no se apoye en datos 🟡 o ❌ salvo que el nivel sea INSUFICIENTE.
  6. Que las resoluciones NAC-... citadas estén en el kit.
No juzga si el razonamiento es correcto: eso lo hace el revisor de nivel 2.
Sale con código 1 si hay errores bloqueantes.
"""
import argparse
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FUENTES = RAIZ / "normativa" / "fuentes"
INDICE_RES = RAIZ / "normativa" / "resoluciones_sri" / "INDICE_RESOLUCIONES_2025_2026.md"
NUM = r"\d+(?:\.\d+)*"


def secciones(texto):
    """Devuelve {titulo_normalizado: contenido} para encabezados de nivel 1 a 3."""
    partes = re.split(r"^#{1,3}\s+(.+)$", texto, flags=re.M)
    out = {}
    for i in range(1, len(partes), 2):
        out[partes[i].strip().lower()] = partes[i + 1]
    return out


def buscar_seccion(secs, nombre):
    n = nombre.lower()
    for t, c in secs.items():
        if t.startswith(n):
            return c
    return None


def numeros(lista):
    """'37, 38 y 58-64' -> ['37','38','58','64']"""
    return re.findall(NUM, lista)


def extraer_citas(texto, siglas):
    alt = "|".join(sorted(map(re.escape, siglas), key=len, reverse=True))
    lista = rf"({NUM}(?:\s*(?:,|y|-|–|a)\s*{NUM})*)"
    citas = []
    for m in re.finditer(rf"\b({alt})\s+arts?\.?\s*{lista}", texto):
        citas += [(m.group(1), n) for n in numeros(m.group(2))]
    for m in re.finditer(rf"\b(?:arts?\.|art[íi]culos?)\s*{lista}\s+(?:de\s+la\s+|del\s+|de\s+)?({alt})\b", texto, flags=re.I):
        citas += [(m.group(2), n) for n in numeros(m.group(1))]
    vistos, unicas = set(), []
    for c in citas:
        if c not in vistos:
            vistos.add(c)
            unicas.append(c)
    return unicas


_cache = {}


def existe_articulo(archivo, n):
    if archivo not in _cache:
        _cache[archivo] = (FUENTES / archivo).read_text(encoding="utf-8", errors="ignore")
    pat = rf"^\W*Art(?:[íi]culo|\.)?\s*{re.escape(n)}(?![\d.]\d)(?!\d)"
    return re.search(pat, _cache[archivo], flags=re.M | re.I) is not None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entregable")
    ap.add_argument("salida")
    a = ap.parse_args()

    cfg = json.loads((RAIZ / "config" / "calidad.json").read_text(encoding="utf-8"))
    siglas = cfg["siglas_normas"]
    texto = Path(a.entregable).read_text(encoding="utf-8")
    secs = secciones(texto)
    errores, avisos, filas = [], [], []

    # 1. Secciones
    for s in cfg["secciones_obligatorias_memo"]:
        c = buscar_seccion(secs, s)
        if c is None or not c.strip():
            errores.append(f"Falta la sección o está vacía: {s}")

    # 2. Nivel de confianza y marcadores
    nivel = None
    c = buscar_seccion(secs, "Nivel de confianza")
    if c:
        hallados = [n for n in cfg["escala_confianza"]["niveles"] if re.search(rf"\b{n}\b", c.upper())]
        if len(hallados) == 1:
            nivel = hallados[0]
        elif not hallados:
            errores.append("El nivel de confianza no es uno de: " + ", ".join(cfg["escala_confianza"]["niveles"]))
        else:
            errores.append("La sección de nivel de confianza menciona más de un nivel: " + ", ".join(hallados))
    if cfg["escala_confianza"].get("estado") != "aprobada":
        avisos.append("La escala de confianza sigue en estado de propuesta: el memo debe decir 'escala en revisión'.")
    if re.search(r"AAAA-MM-DD|\(tema\)|\(cliente\)", texto):
        errores.append("Quedan marcadores de plantilla sin llenar (AAAA-MM-DD, (tema), (cliente)).")
    fc = buscar_seccion(secs, "Fecha de corte") or ""
    if not re.search(r"\d{4}-\d{2}-\d{2}|\d{1,2}-[a-z]{3}-\d{4}", fc, flags=re.I):
        errores.append("La fecha de corte no tiene una fecha (AAAA-MM-DD).")

    # 3 y 4. Citas
    citas = extraer_citas(texto, siglas.keys())
    if not citas:
        errores.append("No hay citas de norma y artículo (CLAUDE.md regla 2).")
    for sigla, n in citas:
        archivo = siglas[sigla]
        if sigla in cfg.get("siglas_prohibidas", {}):
            estado = "PROHIBIDA"
            errores.append(f"{sigla} art. {n}: {cfg['siglas_prohibidas'][sigla]}")
        elif not (FUENTES / archivo).exists():
            estado = "SIN TEXTO"
            errores.append(f"{sigla} art. {n}: no existe {archivo} en normativa/fuentes/.")
        elif existe_articulo(archivo, n):
            estado = "ENCONTRADO"
        elif "." in n:
            estado = "REVISIÓN MANUAL"
            avisos.append(f"{sigla} art. {n}: artículo innumerado o con punto; en el texto cargado figura como 'Art. (...)'. Verificar a mano.")
        else:
            estado = "NO ENCONTRADO"
            errores.append(f"{sigla} art. {n}: no se encontró en {archivo}.")
        if sigla in cfg.get("siglas_con_advertencia", {}):
            avisos.append(f"{sigla}: {cfg['siglas_con_advertencia'][sigla]}")
        filas.append((sigla, n, archivo, estado))

    # 6. Resoluciones
    indice = INDICE_RES.read_text(encoding="utf-8") if INDICE_RES.exists() else ""
    for r in sorted(set(re.findall(r"NAC-[A-Z]+\d{2}-\d{8}", texto))):
        if (FUENTES / f"{r}.md").exists():
            filas.append(("Res.", r, f"{r}.md", "TEXTO CARGADO"))
        elif r in indice:
            filas.append(("Res.", r, "INDICE_RESOLUCIONES_2025_2026.md", "SOLO EN ÍNDICE"))
            avisos.append(f"{r}: está en el índice pero su texto no está en normativa/fuentes/. Confirmar el artículo en el PDF oficial.")
        else:
            filas.append(("Res.", r, "-", "NO ESTÁ EN EL KIT"))
            avisos.append(f"{r}: no está en el kit. Leerla en el portal del SRI antes de citarla.")

    # 5. Estados en la conclusión
    concl = buscar_seccion(secs, "Conclusión") or ""
    if re.search(r"🟡|❌", concl) and nivel != "INSUFICIENTE":
        errores.append("La conclusión usa datos 🟡 o ❌: el nivel debe ser INSUFICIENTE hasta verificarlos (escala, regla 2).")
    if re.search(r"🟢", concl) and nivel == "FIRME":
        errores.append("La conclusión usa datos 🟢 (sin leer el artículo): el nivel máximo es SÓLIDO.")

    resultado = "DEVUELTO" if errores else ("APROBADO CON AVISOS" if avisos else "APROBADO")
    out = [
        f"# Revisión de calidad nivel 1: {Path(a.entregable).name}",
        "",
        f"Resultado: **{resultado}** · Nivel de confianza declarado: {nivel or 'no válido'}",
        "",
        "## Citas",
        "",
        "| Norma | Artículo | Archivo | Resultado |",
        "|---|---|---|---|",
    ] + [f"| {s} | {n} | {f} | {e} |" for s, n, f, e in filas]
    out += ["", "## Errores bloqueantes", ""] + ([f"- {e}" for e in errores] or ["- Ninguno"])
    out += ["", "## Avisos", ""] + ([f"- {e}" for e in avisos] or ["- Ninguno"])
    out += ["", "Este control no evalúa el razonamiento. Sigue la revisión de nivel 2 (subagente revisor-calidad)."]
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.salida).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{resultado}: {len(errores)} errores, {len(avisos)} avisos, {len(filas)} citas. Informe: {a.salida}")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
