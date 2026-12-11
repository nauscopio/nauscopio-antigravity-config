# Pruebas visuales y de uso — referencia de `nauscopio-frontend-design`

**V1.1.0 · 10-12-2026.** Consultar solo si se está diseñando, corrigiendo o auditando una interfaz. No reemplaza `COD`, `TRA`, `OPS`, `tools/validate_local.py` ni los casos vigentes de `docs/regresiones.md`.

## 1. Selección de pruebas por componente

| Componente | Evidencia mínima además del validador estático |
| --- | --- |
| Informe extenso | Primera pantalla y al menos un punto intermedio y final; índice/anclas, tablas, glosario, figuras, impresión si se ofrece. |
| Calculadora | Entradas/unidades, dos cálculos con oráculo independiente, límite/valor inválido, estado de error y lectura del resultado con teclado. |
| Panel o comparador | Filtros, valores vacíos, magnitudes/denominadores, leyendas y consistencia tabla/gráfico. Recalcular cifras cuando corresponda. |
| SVG/imagen/visor | Títulos, leyendas, `alt`/texto equivalente, geometría, escala, ausencia de colisiones de ID; zoom, cierre X/Escape y recuperación del foco si hay visor. |
| Página narrativa nueva | Primera pantalla y varias zonas posteriores, continuidad tipográfica, imagen con procedencia, navegación y movimiento reducido. |
| Espejo ES/EN | Mismas funciones, cantidades, ejes, leyendas, datos e interacciones; textos localizados y enlaces recíprocos. |

Probar las funciones efectivamente modificadas, no repetir baterías no afectadas que ya tienen evidencia válida. Si una nueva dependencia cambia el alcance, ampliar las pruebas pertinentes.

## 2. Cobertura de pantalla y accesibilidad

- **Entorno y tamaño:** registrar navegador/versión, sistema, archivo o URL y fecha. Pantallas de referencia Nauscopio: `1280×900` y `375×812`; inspeccionar la primera pantalla y secciones posteriores. Probar claro y oscuro cuando existan. Un modo no acredita el otro.
- **Desbordamiento y reflow:** la lectura vertical debe poder adaptarse a un ancho equivalente a **320 píxeles CSS**, sin perder información ni requerir desplazamiento horizontal de toda la página; WCAG 2.2 `1.4.10` permite excepciones para contenido cuyo significado exige dos dimensiones (p. ej., algunas tablas o gráficos). No eliminar columnas técnicas indispensables para forzar una tarjeta.
- **Zoom y contraste:** texto ampliado hasta **200 %** sin pérdida de contenido o función (`1.4.4`); contraste al menos **4,5:1** en texto normal y **3:1** en texto grande (`1.4.3`), con excepciones del estándar. Controles, componentes y gráficos esenciales: contraste no textual **3:1** cuando se aplica `1.4.11`. Medir el color realmente renderizado, no solo el token de CSS.
- **Áreas táctiles y foco:** WCAG 2.2 `2.5.8` nivel AA especifica un objetivo de **24×24 píxeles CSS** o alguna de sus excepciones (separación suficiente, control equivalente, texto en línea, etc.). Un objetivo mayor puede ser preferible para manejo cómodo; **44×44** es nivel AAA `2.5.5` con sus propias excepciones, no mínimo AA general. Probar tabulación, foco visible y no oculto bajo barras fijas (`2.4.7`, `2.4.11`), nombre accesible y orden coherente.
- **Movimiento:** activar `prefers-reduced-motion: reduce`; la reducción no debe ocultar resultados, fijar elementos en `opacity: 0` ni bloquear el desplazamiento. Si el usuario necesita arrastrar, ofrecer alternativa cuando sea aplicable (`2.5.7`).
- **Impresión:** cuando la página se utilice en papel o PDF, contrastar versión imprimible sin cortes de contenido esencial. Probar navegador real; CSS `@media print` no acredita el resultado por sí solo.
- **Soporte limitado:** comprobación con ratón, captura y auditoría automática **no** equivale a lector de pantalla probado. Si no se usa un lector de pantalla, marcarlo `NO EJECUTADO`; no declarar conformidad WCAG completa.

**Normativa primaria:** [WCAG 2.2 del W3C](https://www.w3.org/TR/WCAG22/). Los valores anteriores son umbrales de criterios concretos, no certificación integral de accesibilidad.

## 3. Comportamiento y regresiones

- **Controles:** al menos un uso por teclado y un ciclo completo de interacción; valores por defecto, entrada válida, inválida y recuperación; errores explicados junto al campo. Verificar mensajes dinámicos (`aria-live` cuando proceda), `aria-expanded` de desplegables y foco restaurado de visores.
- **Datos:** comprobar cálculos con entradas, fórmula, unidad y resultado esperados **obtenidos fuera del código auditado**. Una captura correcta no prueba cálculo correcto. Distinguir `CALCULADO`, `SIMULADO`, `MEDIDO`, `ND` según CNT.
- **Responsive:** tablas con encabezados legibles y, si se convierten en tarjetas, correspondencia correcta de cada dato con su columna original; gráficas con etiquetas, referencias y escalas no recortadas. Comparar valores con la fuente original.
- **Tema Blogger:** verificar herencia de `<b:skin>`, estilos de `.light`/oscuro y `initP52.js`; no duplicar lightbox ni perder `#p52-lang-toggle` o navegación. Consultar casos aplicables `REG-02/03/06/08/12/14/16/18/19/20/22` y privacidad `REG-25` en `docs/regresiones.md`.
- **Recursos/rendimiento:** comprobar consola y pestaña Red (errores, archivos no cargados, peticiones extra imprevistas), tamaños intrínsecos de imágenes y saltos de distribución evidentes. No informar métricas LCP/CLS u otras como medidas sin instrumentación real. Evitar bibliotecas solo para conseguir efectos visuales.
- **Privacidad:** no subir capturas que incluyan claves, sesiones, notas internas o datos privados a servicios externos; revisar código, metadatos y archivos auxiliares antes de compartir (`GOV-10`, `REG-25`).

## 4. Registro reproducible y criterio de parada

Para cada prueba anotar: **fecha; versión y ruta/URL; navegador/herramienta; tamaño/tema/entrada; resultado observado; evidencia (captura, salida, selector DOM o traza); estado GOV**. Distinguir `VERIFICADO`, `FALLIDO`, `NO EJECUTADO`, `SIN ACCESO` y `NO APLICABLE` justificado.

Ejemplo de registro útil: «candidata local ES Vx, Chromium, 375×812, oscuro, calculadora con entrada inválida: muestra error junto al campo y permite corregirlo; comprobado con teclado; captura/registro local XYZ». No transformar un ejemplo en prueba ejecutada.

**Salida de la revisión:** (1) problema y condición de reproducción, (2) corrección localizada, (3) comparación antes/después, (4) regresiones pertinentes, (5) pendientes que limitarían el dictamen. Si no hay navegador, terminar el análisis estático pero marcar la visualización `NO EJECUTADO` y no afirmar «diseño validado». Si la corrección deja de aportar una mejora observable, conservar lo existente.
