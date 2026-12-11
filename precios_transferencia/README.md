# Módulo de precios de transferencia

Cubre el régimen ecuatoriano de precios de transferencia: quién está obligado, qué presenta, cuándo,
con qué contenido y con qué riesgo de multa. Todo valor sale de `config/precios_transferencia.json`
(con base legal y estado) o de los textos de `normativa/fuentes/`. Fecha de corte: 11-dic-2026.

## Flujo anual por cliente

1. **Aceptación** (skill `aceptacion-cliente`) si es cliente o encargo nuevo.
2. **Inventario de partes relacionadas** con la definición de la LRTI (artículo innumerado a
   continuación del art. 4), incluidas las contrapartes en paraísos fiscales o jurisdicciones de
   menor imposición, que se consideran relacionadas.
3. **Umbrales:** cargar las operaciones en un CSV (formato en `ejemplos/pt/operaciones_ejemplo.csv`)
   y correr `scripts/pt_umbral.py`. El profesional asigna los códigos de exclusión; el script no
   decide exclusiones.
4. **Análisis funcional:** `plantillas/cuestionario_analisis_funcional.md` con el cliente.
5. **Análisis económico:** búsqueda de comparables, matriz de aceptación y rechazo, y rango con
   `scripts/pt_rango.py` (RALORTI art. 87).
6. **Informe integral** con la estructura de `plantillas/estructura_informe_integral.md` y la ficha
   técnica vigente del SRI.
7. **Cuadre** con `plantillas/lista_control_pt.md`: declaración de renta, anexo e informe deben
   coincidir; las diferencias son causal de multa (Res. 15-00000455 art. 13 lit. b.1 num. 3).
8. **Revisión de calidad** (skill `revision-calidad`) y firma de Alexis.

## Lo que está verificado y lo que no

| Tema | Valor | Estado |
|---|---|---|
| Umbral del anexo OPR | Monto acumulado superior a USD 3.000.000 | ✅ |
| Umbral del informe integral | Superior a USD 10.000.000 | ✅ (gob.ec aún dice 15 millones: desactualizado) |
| Exención por impuesto causado > 3 % | Derogada desde 20-dic-2023 | ✅ (RALORTI art. 84 aún la menciona: prevalece la ley) |
| Plazo | Hasta dos meses desde la exigibilidad de la renta | ✅ regla; ❌ día exacto (estimación: junio, inferido) |
| Métodos | Cinco métodos del RALORTI art. 85 | ✅ |
| Rango | Primer a tercer cuartil; fuera, a la mediana | ✅ (fórmula del cuartil no fijada) |
| Multas por estrato | Tablas de los arts. 13 y 14 | ✅ |
| Exclusiones del monto acumulado | Literales a–h | 🟡 (texto de 2023 leído en copia no oficial) |
| Ficha técnica del informe | Versión 3.00 (2015) leída; hay una publicada el 27-may-2024 | 🟡 leer la vigente |
| Vinculación por porcentaje | 25 % del capital; 50 % o más de ventas o compras con una misma persona (requiere notificación del SRI) | ✅ RALORTI art. 4 |
| Paraísos fiscales | Salieron Andorra, Panamá y EAU en 2025 | ✅ |

Pendientes para subir a ✅: texto codificado de la Res. NAC-DGERCGC15-00000455, ficha técnica del IPT
vigente, ficha técnica del anexo OPR vigente, y la fecha concreta de presentación del ejercicio 2026.

## Archivos

| Ruta | Qué es |
|---|---|
| `../config/precios_transferencia.json` | Umbrales, plazo, métodos, multas, exclusiones, con base y estado |
| `../scripts/pt_umbral.py` | Monto acumulado, obligaciones, plazo estimado y exposición a multas |
| `../scripts/pt_rango.py` | Cuartiles, mediana, conclusión y ajuste, con dos fórmulas de cuartil |
| `plantillas/cuestionario_analisis_funcional.md` | Preguntas al cliente: funciones, activos, riesgos |
| `plantillas/estructura_informe_integral.md` | Índice del informe según la ficha técnica v3.00 |
| `plantillas/lista_control_pt.md` | Cuadre declaración, anexo e informe antes de presentar |
| `../ejemplos/pt/` | Datos ficticios para probar |
