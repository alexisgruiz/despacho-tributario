# Módulo de calidad

Este módulo hace que nada salga del despacho sin pasar por los mismos controles que usan las
firmas líderes: aceptación del cliente, papel de trabajo con fuentes, nivel de confianza explícito,
revisión independiente y firma del profesional. Se basa en el benchmark de 11-dic-2026
(https://claude.ai/artifact/P22abcJhkyZ8W7tozigc6a), que toma como referencia ISQM 1 e ISQM 2
(IAASB), la guía de control de calidad tributario de la AICPA, las SSTS 1.3 y 1.4 y las normas de
planificación tributaria de IESBA. Ninguna de esas normas obliga legalmente al despacho en Ecuador;
se adoptan como buena práctica.

## Flujo de un encargo

1. **Aceptación** (skill `aceptacion-cliente`): ficha del cliente, revisión de conflictos con
   `scripts/revisar_conflictos.py` y alcance escrito. Sin ficha aprobada no se trabaja.
2. **Preparación:** el agente prepara el entregable con `plantillas/papel_de_trabajo.md` y, si es
   opinión, `plantillas/memo_opinion.md`. Declaraciones: `plantillas/lista_control_declaracion.md`.
3. **Revisión nivel 1, automática:** `scripts/verificar_entregable.py` comprueba secciones, nivel
   de confianza, que cada artículo citado exista en el texto cargado y que no se citen normas
   desactualizadas.
4. **Revisión nivel 2, independiente:** el subagente `revisor-calidad` resuelve la pregunta por su
   cuenta a partir de los hechos, lee cada artículo citado y compara. Emite
   `plantillas/informe_revision.md`. Hallazgos bloqueantes devuelven el trabajo al paso 2.
5. **Firma:** Alexis Ruiz revisa el informe de revisión y firma. El agente no envía nada al cliente.
6. **Registro:** `scripts/registrar_entregable.py` anota el entregable en
   `registros/entregables.csv` (fecha, cliente, normas, nivel, revisor, firmante).
7. **Monitoreo trimestral:** el agente cruza el registro con los cambios normativos del trimestre y
   lista las opiniones que hay que revisar o avisar al cliente.

## Archivos

| Ruta | Qué es |
|---|---|
| `escala_confianza.md` | Escala de nivel de confianza (**propuesta pendiente de aprobación**) |
| `plantillas/aceptacion_cliente.md` | Ficha de aceptación y continuidad |
| `plantillas/papel_de_trabajo.md` | Papel de trabajo de cualquier encargo |
| `plantillas/memo_opinion.md` | Memo de opinión al cliente |
| `plantillas/lista_control_declaracion.md` | Control previo a presentar una declaración o anexo |
| `plantillas/informe_revision.md` | Formato del informe del revisor |
| `registros/partes.csv` | Clientes, contrapartes y partes relacionadas, para conflictos |
| `registros/entregables.csv` | Registro de todo lo emitido |
| `../config/calidad.json` | Siglas de normas, secciones obligatorias y niveles |

`registros/` contiene datos de clientes: no se publica en repositorios públicos (SSTS 1.3,
protección de datos). La Ley Orgánica de Protección de Datos Personales de Ecuador aplica, pero sus
artículos no están cargados en el kit (❌).
