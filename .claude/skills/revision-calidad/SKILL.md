---
name: revision-calidad
description: Pasa un entregable (memo, papel de trabajo, informe de precios de transferencia, escrito, declaración) por la revisión de calidad de dos niveles antes de la firma de Alexis, y lo registra una vez firmado. Usar siempre antes de entregar algo a un cliente.
---

# Revisión de calidad en dos niveles

Sigue `CLAUDE.md`, `calidad/README.md` y `calidad/escala_confianza.md`.

## Pasos

1. **Formato.** El entregable debe usar `calidad/plantillas/memo_opinion.md` o
   `calidad/plantillas/papel_de_trabajo.md`. Una declaración usa además
   `calidad/plantillas/lista_control_declaracion.md` con cada control marcado y su evidencia.
2. **Nivel 1, automático.**
   `python -I scripts/verificar_entregable.py ENTREGABLE.md salidas/revision_N1_NOMBRE.md`
   Si sale DEVUELTO, corrige y vuelve a correrlo. No pases al nivel 2 con errores bloqueantes.
3. **Nivel 2, independiente.** Pide al subagente `revisor-calidad` que revise el entregable. Dale
   solo la ruta del entregable; no le adelantes tu conclusión ni tus argumentos.
4. Si el revisor devuelve hallazgos BLOQUEANTES, corrige y repite desde el paso 2. Si hay
   IMPORTANTES, corrígelos o explica por escrito por qué no.
5. **Para la firma.** Presenta a Alexis, en este orden: el resultado de nivel 1, el informe del
   revisor, el nivel de confianza final y los puntos que debe mirar personalmente. No envíes nada
   al cliente.
6. **Registro.** Solo cuando Alexis diga que firmó:
   `python -I scripts/registrar_entregable.py ENTREGABLE.md --cliente-id RUC --cliente "NOMBRE" --tipo memo --linea asesoria --revision APROBADO --firmante "Alexis Ruiz"`

## Monitoreo trimestral

Cada trimestre, cruza `calidad/registros/entregables.csv` (columna `normas_citadas`) con los
informes de `vigilancia/informes/` del trimestre. Lista los entregables que citan un artículo
reformado, con el cliente y la reforma, para que Alexis decida a quién avisar.
