---
name: precios-transferencia
description: Determina si un cliente está obligado al anexo de operaciones con partes relacionadas y al informe integral de precios de transferencia, prepara el análisis funcional y económico, calcula el rango de plena competencia y cuadra con la declaración de renta. Usar para cualquier encargo de precios de transferencia en Ecuador.
---

# Precios de transferencia (Ecuador)

Sigue `CLAUDE.md` y `precios_transferencia/README.md`. Valores solo de
`config/precios_transferencia.json` o de `normativa/fuentes/`. Lo que tenga estado distinto de
`verificado` se advierte en el entregable.

## Pasos

1. **Vigencia.** Antes de empezar, revisa en el portal del SRI (sri.gob.ec, Gaceta Tributaria) si
   hay resoluciones nuevas sobre partes relacionadas, la ficha técnica del ejercicio y la fecha de
   presentación. Si cambia un valor del JSON, propón el cambio con la cita; no lo edites sin
   confirmación de Alexis.
2. **Partes relacionadas.** Con el cliente, lista contrapartes y vínculo: LRTI artículo innumerado a
   continuación del art. 4 y RALORTI art. 4 (25 % de capital, 50 % de transacciones, paraísos
   fiscales). Revisa la lista de paraísos vigente.
3. **Umbrales.** Arma el CSV de operaciones y corre:
   `python -I scripts/pt_umbral.py OPERACIONES.csv salidas/pt_umbral_RUC.xlsx --ruc RUC --estrato ESTRATO --ejercicio AAAA`
   Los códigos de exclusión los propones tú con su razón, pero los confirma Alexis.
4. **Análisis funcional** con `precios_transferencia/plantillas/cuestionario_analisis_funcional.md`.
   No completes funciones ni riesgos sin respaldo del cliente.
5. **Método e indicador** (RALORTI art. 85), con la razón de la elección y de los descartes.
6. **Comparables.** Documenta búsqueda, filtros y fecha; arma la matriz de aceptación y rechazo con
   motivo por cada rechazo. No inventes comparables ni cifras financieras: si no hay acceso a una base
   de datos, dilo y pide la información.
7. **Rango:** `python -I scripts/pt_rango.py COMPARABLES.csv salidas/pt_rango_RUC.xlsx --indicador-parte X --base-ajuste B`
   Si los dos métodos de cuartil no coinciden, el memo lo explica y Alexis elige.
8. **Informe** con `precios_transferencia/plantillas/estructura_informe_integral.md` y la ficha
   técnica vigente.
9. **Cuadre** con `precios_transferencia/plantillas/lista_control_pt.md`.
10. **Calidad:** skill `revision-calidad` (nivel 1 y nivel 2) y firma de Alexis. Nada se presenta al
    SRI ni se envía al cliente sin esa firma.

## Rutina anual (enero)

Por cada cliente con partes relacionadas en `calidad/registros/partes.csv`, pide los montos
preliminares del ejercicio cerrado, corre `pt_umbral.py` y lista quién estará obligado, con la fecha
estimada de presentación marcada como inferida hasta confirmarla en el portal del SRI.
