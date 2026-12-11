---
name: aceptacion-cliente
description: Abre un cliente o encargo nuevo con ficha de aceptación, revisión de conflictos de interés y alcance escrito. Usar antes de empezar cualquier trabajo para un cliente nuevo, un encargo nuevo de un cliente existente o la revisión anual de continuidad.
---

# Aceptación de cliente y encargo

Sigue `CLAUDE.md` y `calidad/README.md`. Ningún trabajo empieza sin ficha aprobada por Alexis.

## Pasos

1. Pide al usuario los datos que falten para `calidad/plantillas/aceptacion_cliente.md`: RUC,
   nombre, servicio, alcance, contrapartes del asunto y partes relacionadas. No completes datos de
   memoria; lo que falte queda en blanco y se lista como pendiente.
2. Si hay acceso, confirma tipo, régimen y estado del RUC en el portal del SRI (solo lectura).
3. Escribe el encargo en `salidas/encargo_RUC.json` con el formato que pide
   `scripts/revisar_conflictos.py` y corre:
   `python -I scripts/revisar_conflictos.py salidas/encargo_RUC.json salidas/conflictos_RUC.md`
4. Llena la ficha en `salidas/aceptacion_RUC_AAAA-MM-DD.md` con el resultado de conflictos y la
   tabla de riesgos. Marca ❌ lo que no esté verificado (por ejemplo, obligaciones UAFE).
5. Presenta a Alexis: la ficha, las coincidencias de conflicto ordenadas por gravedad y una
   recomendación (aceptar, aceptar con condiciones, no aceptar) con su razón.
6. **Solo después de que Alexis apruebe**, agrega el cliente, sus contrapartes y partes
   relacionadas a `calidad/registros/partes.csv` (rol: cliente, contraparte, parte_relacionada).
   Pide confirmación antes de escribir en el registro.

## Continuidad anual

Cada enero, por cada cliente activo de `calidad/registros/partes.csv`, repite los pasos 2 a 5 y
anota la fecha de la revisión en la ficha.
