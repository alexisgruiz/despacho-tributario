"""Funciones comunes del kit despacho-tributario.

Todos los valores legales salen de config/parametros_2026.json. Ningún script
debe tener tarifas, tablas ni fechas escritas en el código.
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config"


def cargar_parametros(ejercicio=2026):
    ruta = CONFIG / f"parametros_{ejercicio}.json"
    if not ruta.exists():
        raise SystemExit(f"No existe {ruta}. No se inventan parámetros: cargue los del ejercicio {ejercicio}.")
    return json.loads(ruta.read_text(encoding="utf-8"))


def valor(param, *ruta, exigir_verificado=False):
    """Devuelve (valor, estado, base) de un parámetro."""
    nodo = param
    for k in ruta:
        nodo = nodo[k]
    estado = nodo.get("estado", "no_verificado")
    if nodo.get("valor") is None and "tramos" not in nodo:
        raise ValueError(f"Parámetro {'/'.join(ruta)} sin valor ({estado}). Base: {nodo.get('base')}")
    if exigir_verificado and estado != "verificado":
        raise ValueError(f"Parámetro {'/'.join(ruta)} no está verificado ({estado}). Base: {nodo.get('base')}")
    return nodo.get("valor", nodo.get("tramos")), estado, nodo.get("base", "")


def aplicar_tabla(base, tramos):
    """Tabla progresiva [desde, hasta, impuesto_fraccion_basica, %_excedente]."""
    if base <= 0:
        return 0.0
    for desde, hasta, imp_fb, pct in tramos:
        if hasta is None or base <= hasta:
            return round(imp_fb + (base - desde) * pct, 2)
    raise ValueError("Tabla sin tramo final")


def advertencias_de(*items):
    """items: (nombre, estado, base). Devuelve las líneas a reportar para lo que no está verificado."""
    return [f"[{e.upper()}] {n}: {b}" for n, e, b in items if e != "verificado"]
