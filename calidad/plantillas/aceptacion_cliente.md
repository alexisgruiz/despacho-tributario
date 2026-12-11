# Ficha de aceptación y continuidad del cliente

Fecha: AAAA-MM-DD · Preparó: (agente) · Aprueba: Alexis Ruiz

## 1. Identificación
| Campo | Dato | Fuente |
|---|---|---|
| RUC o cédula | | Consulta de RUC del SRI |
| Razón social o nombre | | |
| Tipo (sociedad / persona natural) y régimen (general, RIMPE) | | |
| Contribuyente especial / agente de retención | | |
| Actividad económica principal | | |
| Beneficiarios finales y composición societaria | | REBEFICS (Res. NAC-DGERCGC24-00000033) si es sociedad |
| Grupo económico y partes relacionadas conocidas | | |

## 2. Servicio solicitado
- Línea: cumplimiento / cierre e IR / asesoría / precios de transferencia / controversia / otro.
- Alcance: qué se entrega, para qué ejercicio, con qué fecha límite.
- Fuera del alcance (dejarlo escrito):
- Información que entrega el cliente y fecha:

## 3. Conflictos de interés
Resultado de `python -I scripts/revisar_conflictos.py ENCARGO.json salidas/conflictos_RUC.md`:
- [ ] Sin coincidencias
- [ ] Coincidencias revisadas por Alexis (detallar y decidir):

## 4. Riesgos del encargo
| Riesgo | Sí/No | Comentario |
|---|---|---|
| Procesos abiertos con el SRI (determinación, reclamo, juicio) | | |
| Plazo legal que vence en 30 días o menos | | |
| Operaciones con paraísos fiscales o regímenes preferentes | | Ver índice de resoluciones SRI |
| Planificación agresiva o sin sustancia económica | | Aplicar prueba IESBA (escala_confianza.md, regla 5) |
| Obligaciones de prevención de lavado de activos | | ❌ El kit no tiene verificado si el servicio activa obligaciones UAFE: confirmar en la ley antes de aceptar |
| Información incompleta o no verificable | | |

## 5. Decisión
- [ ] Aceptar   - [ ] Aceptar con condiciones:   - [ ] No aceptar
- Firma: Alexis Ruiz · Fecha:
- Próxima revisión de continuidad (al menos anual):
