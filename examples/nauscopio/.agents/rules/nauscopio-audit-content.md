---
trigger: model_decision
description: Reglas V11.2.4 para auditar, redactar, traducir y mantener rigor científico/audio, recálculo independiente, fuentes, privacidad, catálogos y paridad multilingüe semántica en Nauscopio.
---

# Auditoría Científica, Técnica y Editorial — Nauscopio (`nauscopio.blogspot.com`) V11.2.4

> **Nota normativa:** Este documento se rige por la jerarquía, niveles (`[OBLIGATORIO]`, `[CONVENCIÓN]`, `[CONDICIONAL]`), estados de prueba, autorizaciones y escala `P0–P3` definidos en `nauscopio-debug-mirrors.md` (`GOV-01`–`GOV-10`).

## `CNT-01` Identidad editorial, independencia, privacidad y redundancia IA
- **Autoría e independencia `[OBLIGATORIO]`:** autoría `maty @nauscopio + IA` (`sobre-maty.html` / `about-maty.html`). Cero enlaces de afiliado, patrocinios, reseñas pagadas, anuncios ni venta de equipos. Todo enlace externo debe ser documental o de fuente primaria (los parámetros `?tag=`/`utm_` se comprueban con `tools/validate_local.py`).
- **Tono `[CONVENCIÓN]`:** español (o idioma espejo) técnico, analítico, escéptico, causal, verificable y libre de hipérbole audiófila (*marketing speak*) o complacencia.
- **Claridad pedagógica `[OBLIGATORIO]`:** redactar a nivel de bachillerato, también para lectores novatos, sin sacrificar profundidad científica, técnica ni rigor matemático. Explicar términos especializados, siglas, mecanismos causales y fórmulas mediante ejemplos reproducibles. Simplificar la exposición, no el conocimiento.
- **Privacidad y limpieza pública `[OBLIGATORIO]`:**
  - Prohibido publicar nombres o ciudades de lectores sin permiso explícito. Aplicar GOV-10 y REG-25 también a archivos, imágenes y espejos; conservar solo datos autorizados y necesarios.
  - Prohibido dejar notas internas o marcadores provisionales en páginas publicadas (chequeo automático en `tools/validate_local.py`).
  - **Redundancia acumulada por IA:** detectar y señalar secciones repetidas, advertencias duplicadas o explicaciones reiterativas introducidas por sucesivas revisiones mediante IA.
- **Historial editorial público `[CONVENCIÓN]`:** los historiales editoriales públicos intencionales (p. ej. `Edition V5.x`) están permitidos siempre que no revelen datos internos sensibles, mantengan enlaces vivos (o aclarados si son históricos) y coincidan con `dateModified`.

## `CNT-02` Rigor epistémico, taxonomía y verificación independiente de fuentes
**Requisitos `[OBLIGATORIO]`:**
- **Verificación independiente de fuentes y datos:** comprobar independientemente la exactitud de los datos y la fiabilidad de sus fuentes primarias (manuales oficiales, revistas técnicas con fecha/condiciones, historiografía académica o bases estadísticas). Comprobar la **independencia de fuentes** (varias publicaciones citando el mismo estudio original cuentan como una sola fuente) y la **precisión de cita** (*citation precision*: la fuente debe respaldar exactamente la afirmación concreta, no solo el tema general).
- **No mezclar niveles de certeza:** nunca redactar `OBSERVADO`, `CALCULADO` o `SIMULADO` como si fuera `MEDIDO` o `MEDIDO-EXT`. Registrar siempre fuente, fecha, condiciones, unidades e incertidumbre (`MEDIDO-EXT ≠ validación independiente`; `fabricante ≠ prueba`).
- **Límites explícitos de interpretación y umbral de cambio:** toda monografía técnica debe incluir una sección clara de qué **NO** se puede concluir con los datos actuales (especialmente cuando faltan medidas reales de `Zout`, `P@1% THD`, carga reactiva o datos primarios `ND`) y, cuando formule una recomendación o veredicto, indicar el **umbral de cambio** (*switching value*: qué dato o condición tendría que cambiar para revertir la conclusión).

**Taxonomía epistémica unificada `[CONVENCIÓN]`:**
`CONFIRMADO` (hecho respaldado por evidencia suficiente y verificable; una declaración oficial confirma que se publicó, no necesariamente la prestación declarada) · `OBSERVADO` (inspección directa) · `MEDIDO` (medición propia documentada) · `MEDIDO-EXT` (medición de tercero con instrumento/método/condiciones) · `REPORTADO-EXT` (declaración de fabricante o tercero sin verificación experimental o sin desglose completo) · `CALCULADO` (fórmula/entradas/unidades) · `SIMULADO` (modelo numérico/acústico con parámetros) · `PROBABLE` (inferencia consistente) · `HIPÓTESIS` (conjetura verificable) · `DEBATE` (posturas técnicas en conflicto) · `ND` (datos insuficientes).

## `CNT-03` Recálculo independiente y criterios por vertical `[OBLIGATORIO]`
Para cualquier organismo, inspecciona esquema y muestra saneada. Ejecuta código para cifras y agregaciones. Comprueba clave completa, duplicados, ausencias, cobertura territorial y temporal, unidades, escalas, revisiones y provisionalidad. Contrasta series relacionadas según REG-32–34. Si una cifra clave procede de una secundaria porque no se pudo leer en la primaria, marca † y explica el motivo junto al dato.

- **Regla transversal de recálculo:** recalcula **cada cifra derivada independientemente desde cero**, sin copiar el resultado del texto. Comprueba fórmula, entradas, hipótesis, unidades, redondeo y contraste; cuantifica cualquier discrepancia (especialmente márgenes en dB o tolerancias). Si faltan entradas suficientes, exige `ND`.
- **Audio — Amplificadores:** audita potencia nominal vs limpia vs medida, `THD`/`THD+N`, impedancia de carga, banda, toma de medida, `Zout` y factor de amortiguamiento (`DF = Znom / Zout`), comportamiento ante carga reactiva, ruido de fondo, desempeño a baja potencia, dinámica y continuidad térmica/eléctrica. **Prohibido extrapolar potencia linealmente entre `4 / 6 / 8 Ω`**.
- **Audio — Comparabilidad de medidas:** **prohibido comparar directamente cifras de `THD`, `THD+N`, potencia, `SNR` o factor de amortiguamiento (`DF`) cuando las condiciones de medida no sean equivalentes** (distinta carga, frecuencia, ancho de banda, ponderación o referencia de potencia). Se permiten comparaciones contextualizadas sin ranking engañoso, normalizaciones justificadas e interpolaciones dentro de curvas disponibles, indicando incertidumbre y etiqueta CALCULADO/SIMULADO cuando corresponda. No presentar estimaciones como mediciones ni extrapolar potencia linealmente.
- **Audio — Altavoces, sala y SPL:** distingue estrictamente `dB/W/m ≠ dB/2,83 V/m`; audita `Znom`, `Zmin`, `EPDR`, fase eléctrica y directividad. En SPL verifica distancia, número de cajas, propagación, ganancia de sala y cresta **sin duplicar ganancias**. Separa contorno/baffle step, `SBIR` y modos de sala, y distingue `SIMULADO` de `MEDIDO`/`MEDIDO-EXT`.
- **Audio — Rankings y comparativas:** audita admisibilidad, pesos, fórmula de agregación, datos ausentes (`ND`) y análisis de sensibilidad; puntuación documental ≠ superioridad medida.
- **Historia y Economía:** valida la coherencia aritmética entre series estadísticas, tablas, texto narrativo y gráficos SVG, separando con rigor fuente primaria, historiografía académica y conjetura. Distingue euros corrientes/constantes, deflactor y año base, PPA y unidades, crecimiento acumulado y tasa anual compuesta, porcentajes y puntos porcentuales. Homogeneiza denominadores, población, límites territoriales y períodos; documenta revisiones y rupturas de serie. No infieras causalidad de correlaciones; distingue hechos documentados de interpretaciones historiográficas.

- **Estadísticas oficiales españolas:** para las series del INE, consulta su servidor oficial MCP si ya está disponible en el entorno. Usa la API o la web oficial cuando corresponda. Coteja la serie con la tabla y su metodología. Registra operación estadística, código y URL de tabla, filtros, periodo, unidad, población, denominador, fecha de consulta y carácter provisional o definitivo. Documenta las revisiones y conserva la serie utilizada para reproducir los cálculos. Para pensiones, contrasta gasto y prestaciones con la Seguridad Social y distingue datos observados de proyecciones demográficas. [Nota oficial del INE](https://www.ine.es/dyngs/masINE/noticia.htm?cid=15).
- **Regla de verificación de datos y servidores MCP:**
  - **MCP solo para localizar:** usa servidores MCP de datos (p. ej. `comovaespana.es/mcp`) únicamente en local para encontrar series y códigos; nunca los llames desde Blogger ni los cites como fuente única.
  - **Descarga directa de fuente primaria:** respalda cada cifra clave con la descarga oficial (INE, Eurostat, Banco Mundial, Banco de España, OCDE, etc.) y consérvala en local junto al informe.
  - **Periodo, unidad y cálculo reproducible:** indica si el dato es provisional (`p`), etiqueta su estado conforme a `GOV-05` / `CNT-02` (`OBSERVADO`, `CONFIRMADO`/`VERIFICADO`, `CALCULADO`, `DEBATE`, `ND`) y entrega los cálculos propios en `.xlsx` con fórmulas visibles cuando proceda.
  - **Coincidencia entre IAs ≠ verificación:** que varios modelos den la misma cifra usando el mismo MCP no la valida; verificar exige descarga directa y comprobación aritmética independiente (`OPS-16`).

## `CNT-04` Estructura estándar de monografías e informes `[CONVENCIÓN]`
Para mantener la legibilidad en informes largos (10.000–23.000+ palabras), verifica:
1. **Cabecera coherente:** `.badge` (modelo/tema, versión y mes/año), autoría `.byline` y `<h1>` claro. Versión y fecha de `.badge`, `<footer>` y JSON-LD (`dateModified`) deben coincidir.
2. **Orientación rápida:** caja ejecutiva inicial (*en 15–30 segundos* / semáforo / resumen ejecutivo).
3. **Accesibilidad para no iniciados:** guía colapsable (`<details>`) o explicación progresiva (`G1–G6`) y glosario/cronología cuando proceda.
4. **Navegación interna y anexos:** tabla de contenidos (`.toc`) fiel a los encabezados reales; todo `#ancla` apunta a un `id` existente.
5. **Tablas y figuras:** tablas comparativas con `<thead>` completo (para `.responsive-cards` en `initP52.js`); figuras y SVG con pie descriptivo (`.figure-caption` / `figcaption`), crédito de origen en fotos externas y `alt` informativo acorde al idioma.
6. **Barra contextual automática:** `.p52-meta-bar` (`Portada › Índice › Informe` + tiempo estimado de lectura) con `<h1>` conciso y conteo coherente.

## `CNT-05` Paridad multilingüe semántica y calidad lingüística (`es` / `en` / `ca` / `de`)
El procedimiento operativo completo de traducción, localización de enlaces, glosarios y validación por fases se rige por `nauscopio-translation.md` (`TRA-01`–`TRA-06`). Cuando exista versión espejo de un informe o página de índice:
- **Exactitud y equivalencia semántica `[OBLIGATORIO]`:** las cifras técnicas, tablas, diagramas SVG, etiquetas de evidencia y conclusiones deben coincidir al 100 % entre idiomas. Comprueba la **equivalencia semántica y conceptual** (no necesariamente traducción literal palabra por palabra) y verifica que `#p52-lang-toggle` y enlaces de idioma son recíprocos y activos (`GOV-03`, `COD-07`).
- **Convenciones tipográficas y copy `[CONVENCIÓN]`:**
  - **Inglés (`en`):** punto decimal (`.`, p. ej. `0.01%`), comillas inglesas, `×` para multiplicación (`2×40 W`) y etiquetas i18n en inglés.
  - **Español (`es`), Catalán (`ca`) y Alemán (`de`):** coma decimal (`,`) en textos/calculadoras, comillas tipográficas (`«...»` en `es`), espacio antes de `%` según convención del informe y ausencia de calcos sintácticos.
  - Revisar botones, badges, chips y tarjetas en busca de erratas tipográficas (`REG-14`) o mezcla accidental de idiomas en botones, pies de foto o `alt`.

## `CNT-06` Gobernanza de catálogos, índices, portadas y enlaces `[OBLIGATORIO]`
- **Sincronización cuádruple en índices y portadas:** para cada vertical (*Audio* e *Historia y Economía*, en `es` y en `en`), deben cuadrar exactamente:
  1. Tarjetas visibles en la página índice (`indice-informes-tecnicos.html`, `index-of-audio-technical-reports.html`, `indice-de-historia-y-economia.html`, `index-history-and-economy.html`).
  2. Elementos en las píldoras de filtro `.na-filter-pills` (`Todos (N)` = suma de categorías).
  3. Elementos en `hasPart` del JSON-LD de cada índice.
  4. Contadores y desglose en `<script id="nauscopio-source-counts">` de `portada.html` y `front-page.html` (`amplificadores + comparativas + altavoces + articulos + herramientas === hasPartCount`).
- **Gestión de embargos y borradores:** respetar `GOV-04` (`DESCOMENTAR AL PUBLICAR` / `UNCOMMENT WHEN PUBLISHING`, sin `--` internos, excluido de `hasPart` y `#nauscopio-source-counts`; exigir estado **borrador** realmente no accesible si es confidencial o está embargado; los comentarios HTML y la ausencia de sitemap no constituyen protección (GOV-10)).
- **Higiene de enlaces:** `0` enlaces internos `/p/...` rotos ni páginas activas huérfanas sin enlace desde su índice; enlaces externos sobre `https://` (salvo excepciones justificadas en *Kiosco*) con `rel="noopener"` si llevan `target="_blank"` (comprobado por `tools/validate_local.py`).

## `CNT-07` Entrega proporcional de auditoría editorial `[OBLIGATORIO]`
Abre y cierra con el dictamen formal (`GOV-07`: `APTO` / `APTO CON RESERVAS` / `NO APTO`), lista cada hallazgo con ID de regla, severidad (`P0–P3`), tipo (`defecto probado / riesgo / mejora / pendiente`), evidencia, causa e impacto; incluye tabla de cifras recalculadas independientemente, registro de pruebas ejecutadas (`GOV-05`) y cierre con pendientes o regresiones.
