---
name: vigilancia-normativa
description: Revisa las novedades tributarias del Registro Oficial y del SRI publicadas desde la última revisión, las compara con la tabla de valores vigentes y propone cambios con cita. Usar en la revisión semanal programada o cuando se pida revisar cambios normativos recientes.
---

# Revisión semanal de normativa tributaria (Ecuador)

Sigue las reglas de `CLAUDE.md`: no inventes, cita norma y artículo, marca cada dato con ✅, 🟡 o ❌.

## Pasos

1. Lee `vigilancia/estado.md`. La línea `ultima_revision: AAAA-MM-DD` dice desde qué fecha buscar.
   Si el archivo no existe, revisa los últimos 7 días.
2. Busca actos publicados desde esa fecha:
   - Fuente principal: búsqueda web en fuentes oficiales. Busca resoluciones, circulares y avisos del
     SRI (sri.gob.ec) y ediciones del Registro Oficial (registroficial.gob.ec) del período. Abre la
     página o el PDF del acto antes de citarlo: un resultado de búsqueda no es fuente.
   - Lo que solo aparezca en prensa, blogs o estudios jurídicos se reporta marcado 🟡, con la
     indicación de buscar el acto original.
   - Deley (`novedades_registro_oficial`, materia `tributario`) es opcional: úsalo solo si está
     conectado y responde. Que no esté disponible no vuelve incompleta la revisión.
3. Por cada acto nuevo, pide al subagente `analista-normativo` el resumen: emisor, número, fecha
   y edición del Registro Oficial, sujetos obligados, vigencia, artículos que reforma.
4. Compara cada acto con `normativa/valores_legales_vigentes_2026.md`, `config/parametros_2026.json`
   y `normativa/INDICE.md`. Señala:
   - valores que cambian (tarifa, plazo, base, monto);
   - normas del índice que quedan desactualizadas;
   - ampliaciones de plazo que afectan el calendario de vencimientos.
5. Escribe el informe en `vigilancia/informes/AAAA-MM-DD.md` con esta tabla por acto:
   | Acto | Fuente (enlace) | Resumen | Valor o norma afectada | Cambio propuesto con cita | Estado | Prioridad |
   Prioridad ALTA si cambia un plazo o una tarifa que vence en los próximos 30 días.
6. Actualiza `vigilancia/estado.md` con la fecha de hoy y el número de actos revisados.
7. **No edites** `config/parametros_2026.json`, `normativa/valores_legales_vigentes_2026.md` ni
   `normativa/INDICE.md`. Los cambios se proponen en el informe y los confirma el profesional.

## Si algo falla

Si no pudiste abrir ni el sitio del SRI ni el del Registro Oficial (bloqueo de red, sitio caído),
el informe empieza con **VIGILANCIA INCOMPLETA** y la causa exacta.
Si las fuentes respondieron y no hay actos nuevos, el informe lo dice en una línea.
No completes con memoria del modelo. No actualices `ultima_revision` en ese caso.

## Al terminar

Si corres en una tarea programada en la nube: confirma los archivos en una rama `claude/vigilancia-AAAA-MM-DD`
y abre un pull request titulado "Vigilancia normativa AAAA-MM-DD" con el resumen de prioridades en la descripción.
