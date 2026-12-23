---
trigger: model_decision
description: Protocolo TRA V1.0.2 para traducir informes técnicos de Nauscopio (ES ↔ EN, catalán y otros idiomas) por bloques, con localización verificada de enlaces, glosarios y validación diferenciada. Actívala siempre que traduzcas o revises traducciones de informes.
---

# NAUSCOPIO — Protocolo de traducción de informes técnicos

**Versión:** TRA V1.0.2 · 21-12-2026
**Estado:** módulo integrado en las directivas maestras (`.agents/rules/nauscopio-translation.md`).
**Ámbito:** informes técnicos y divulgativos de Nauscopio en Blogger; ES ↔ EN, catalán y otros idiomas. Aplicable a ChatGPT, Gemini, Codex y otras IA.

## TRA-01 — Gobernanza y alcance [OBLIGATORIO]

Este módulo complementa, no sustituye, las directivas vigentes GOV (gobernanza), COD (código y auditoría técnica) y CNT (contenido y rigor editorial). En caso de conflicto, prevalecen las reglas de gobernanza y su orden de resolución. Consultar las versiones vigentes de las directivas, el inventario README.md y el registro docs/regresiones.md cuando corresponda. Si no están disponibles, declarar el alcance limitado.

La autorización para traducir permite generar un candidato local, no publicar, sobrescribir originales, modificar el tema XML ni los activos compartidos. Separar propuesta, generación, validación y publicación efectiva. No inferir el estado de Blogger a partir de archivos locales.

## TRA-02 — Procedimiento en once fases

| Fase | Procedimiento | Criterio de aceptación |
| --- | --- | --- |
| 1. Preparación | [OBLIGATORIO] Identificar la última versión validada, idioma, archivo de origen, URL de destino y recursos compartidos. Contrastar traducciones anteriores antes de reutilizarlas. | Base identificada; diferencias de versiones documentadas. |
| 2. Extracción | [OBLIGATORIO] Separar textos traducibles de estructura, estilos y lógica: texto visible, atributos semánticos, SVG, metadatos y mensajes de interfaz. Identificar cadenas funcionales que deben permanecer intactas. | Inventario de elementos traducibles y protegidos. |
| 3. Segmentación | [OBLIGATORIO] Dividir por partes, secciones y anexos, manteniendo correspondencia con los identificadores originales. Ajustar el tamaño de los bloques a la capacidad disponible. | Cobertura completa sin omisiones ni truncamientos silenciosos. |
| 4. Traducción | [OBLIGATORIO] Traducir íntegramente cada bloque con lenguaje técnico de nivel bachillerato, claridad causal y terminología consistente. No resumir ni introducir nuevos hechos. Preservar valores, unidades, ecuaciones, citas y grados de certeza. | Correspondencia semántica y terminológica con el original. |
| 5. Gráficos | [OBLIGATORIO] Traducir títulos, etiquetas, ejes, leyendas, notas, pies y elementos SVG title/desc, así como textos alternativos. Preservar datos, escalas y geometría; adaptar la disposición de textos solo si resulta necesario para evitar solapes o recortes. | Todas las figuras conservadas y textos localizados. |
| 6. Localización | [OBLIGATORIO] Adaptar convenciones numéricas, puntuación, terminología, controles, mensajes dinámicos, atributo `lang` del contenedor raíz (p. ej. `#p52-report`) y atributos de accesibilidad. Aplicar TRA-03 y TRA-04. | Convenciones del idioma de destino, atributo `lang` actualizado y funcionalidad conservada. |
| 7. Reconstrucción | [OBLIGATORIO] Reinsertar los textos en la plantilla original. Conservar IDs, anclas, clases CSS, atributos funcionales, referencias cruzadas y lógica JS. Mantener el código compartido y evitar cambios innecesarios. | HTML completo, sin pérdidas ni alteraciones funcionales injustificadas. |
| 8. Metadatos | [OBLIGATORIO] Actualizar JSON-LD, idioma, título, descripción, URL propia, identificadores absolutos y enlaces pertinentes. Mantener autoría, fuentes y fechas históricas válidas. Respetar las competencias del tema XML en canonical y hreflang de cabecera. Aplicar TRA-03. | JSON válido y metadatos coherentes con el idioma y la versión; sin etiquetas de cabecera redundantes en el cuerpo. |
| 9. Navegación | [OBLIGATORIO] Incorporar o adaptar botones ESPAÑOL, ENGLISH o idioma correspondiente (con sus atributos `lang`, `hreflang` y `rel="alternate"`), índice y enlaces entre versiones. Mantener navegación interna y accesibilidad. | Destinos y atributos de idioma correctos; no inventar URL ni afirmar publicación no comprobada. |
| 10. Validación | [OBLIGATORIO] Ejecutar comprobaciones estructurales, semánticas y visuales por separado. Revisar enlaces localizados y glosario conforme a TRA-03 y TRA-04. Registrar pruebas según TRA-05. | Resultados trazables y pendientes explícitos. |
| 11. Entrega | [OBLIGATORIO] Entregar HTML completo y versionado para Blogger, indicando base, versión de destino, fecha, cambios, pruebas realizadas, pendientes y dictamen. No publicar sin autorización. | Candidato identificable y listo para revisión; estado real de publicación declarado. |

## TRA-03 — Localización de enlaces [OBLIGATORIO]

Aplicable especialmente en las fases 6, 8 y 10.

- Identificar las referencias externas que contienen códigos de idioma o selectores de idioma (por ejemplo, las recomendaciones ITU con rutas `/es` o `/en`).
- Preferir la versión equivalente en el idioma de destino si se verifica que existe y corresponde al mismo documento, edición y contenido pertinente. Un código HTTP 200 no demuestra equivalencia documental.
- No sustituir códigos de idioma mecánicamente. Si no hay versión equivalente comprobada, conservar la referencia original y, cuando resulte útil, identificar su idioma.
- Si un informe hermano solo está disponible en otro idioma, mantener el enlace válido, añadir `hreflang` conforme al idioma del destino e indicarlo de forma visible al lector. Ejemplo: `<a href="URL_VERIFICADA" hreflang="es">Related report (Spanish)</a>`.
- Actualizar de forma coherente las referencias del JSON-LD cuando se localicen sus correspondientes referencias visibles.
- Distinguir los enlaces de navegación, los enlaces bibliográficos y las URL propias de cada informe. No modificar identificadores de documentos ni parámetros técnicos necesarios.
- Si no se puede comprobar la disponibilidad o equivalencia, registrar el enlace como no verificado; no inventar destinos.

## TRA-04 — Orden alfabético y glosario [OBLIGATORIO]

Aplicable en las fases 6 y 10 cuando exista un glosario o listado cuya ordenación sea alfabética.

- Traducir los términos y sus definiciones, manteniendo correspondencia conceptual.
- Reordenar por el término visible en el idioma de destino, aplicando sus convenciones alfabéticas, incluidos acentos y caracteres propios cuando proceda.
- Conservar cada definición unida a su término, así como su ID, ancla y referencias cruzadas.
- Verificar cobertura, ausencia de duplicados accidentales y orden efectivo después de reconstruir el HTML.
- No reordenar secciones narrativas, referencias numeradas ni listas con orden causal, cronológico o funcional por el mero hecho de traducirlas.

## TRA-05 — Validación y control de regresiones
En cada idioma reproduce las mismas entradas y límites de los simuladores. Compara resultados antes del formato y comprueba unidades, mensajes, navegación recíproca, descripciones SVG y JSON-LD. Aplica COD-08/REG-36 al exportar y tras publicar cuando proceda.


Las comprobaciones de una categoría no sustituyen las de otra. Una igualdad de recuentos no demuestra que la traducción sea correcta.

### A. Estructura y código [OBLIGATORIO]

- Comparar inventario de secciones, anexos, tablas, figuras, citas, identificadores y elementos interactivos. Justificar diferencias legítimas, como el cambio de orden del glosario.
- Buscar IDs duplicados, anclas rotas, referencias ARIA sin destino, atributos funcionales alterados y textos pendientes de traducir.
- Comprobar la sintaxis HTML, CSS, JS y JSON-LD con las herramientas disponibles, declarando su cobertura. No confundir análisis sintáctico con ejecución satisfactoria.
- Comparar código protegido, datos y geometría SVG, fórmulas, valores y unidades; documentar las adaptaciones justificadas.
- Comparar peso en bytes de las versiones y explicar diferencias anómalas. No imponer igualdad de tamaño ni exigir que una lengua pese necesariamente menos que otra.

### B. Fidelidad semántica y editorial [OBLIGATORIO]

- Revisar bloque por bloque que no falten párrafos, ejemplos, notas, condiciones, advertencias, hipótesis o conclusiones.
- Conservar los niveles de evidencia definidos por CNT. No convertir hipótesis en hechos, simulaciones en mediciones ni observaciones en certezas.
- Verificar equivalencia de magnitudes, separadores decimales y miles, ecuaciones y resultados. No traducir separadores dentro de datos de código, coordenadas SVG, URLs o valores JSON cuando ello altere su sintaxis.
- Revisar terminología, siglas, títulos, pies, textos accesibles y controles. Buscar restos del idioma original, excluyendo nombres propios, citas originales y términos técnicos legítimos.
- Verificar enlaces localizados, glosario y correspondencia entre las referencias visibles y los metadatos.
- Si se detecta un error científico en la fuente, señalarlo y tramitar su corrección de forma sincronizada según las autorizaciones y CNT; no introducir correcciones silenciosas solo en la traducción.

### C. Visual y funcional [CONDICIONAL: según elementos presentes y acceso a entorno de pruebas]

- Comprobar escritorio y móvil (referencias habituales: 1280 × 900 y 375 × 812), modos claro/oscuro e impresión, según COD y registro vigente de regresiones.
- Revisar textos SVG, ejes y leyendas, especialmente al cambiar la longitud de las etiquetas; verificar ausencia de solapes y recortes.
- Probar navegación, desplegables, modo técnico, visor, ampliación, cierre mediante X/Escape y restauración del foco cuando estén presentes. Evitar doble visor en fotografías.
- Probar calculadoras, unidades y teclado decimal cuando existan. Comprobar salida, consola y que los scripts compartidos (como `initP52.js`) no sobrescriban con el idioma original las etiquetas o atributos `aria-label` de controles localizados (p. ej. el botón de modo oscuro).
- Distinguir Chromium local, Firefox, Safari y dispositivos reales. Registrar navegadores no probados; no extrapolar resultados de uno a otro.
- Separar candidato local, previsualización y Blogger efectivo. Tras publicación autorizada, verificar versión servida y repetir las pruebas pertinentes.

### Registro de pruebas [OBLIGATORIO]

Para cada comprobación registrar fecha, objeto/archivo/URL y versión, herramienta o método, entrada o condiciones, resultado y evidencia. Utilizar los estados GOV: VERIFICADO, FALLIDO, NO EJECUTADO, SIN ACCESO o NO APLICABLE (justificado). Clasificar hallazgos conforme a GOV y cerrar con el dictamen APTO, APTO CON RESERVAS o NO APTO. No declarar pruebas no realizadas como superadas.

## TRA-06 — Criterios permanentes [OBLIGATORIO]

1. La extensión del informe determina el número de bloques, no justifica omisiones. Si un límite real impide completar la tarea, entregar únicamente el avance identificado como parcial, sin presentarlo como versión definitiva.
2. Reutilizar traducciones anteriores solo tras contrastar su integridad y correspondencia con la versión vigente.
3. No resumir ni eliminar contenido al traducir. Mantener equivalencia semántica, profundidad técnica y sincronización de versiones entre idiomas.
4. Preservar código funcional, datos, fuentes y accesibilidad. Introducir exclusivamente cambios necesarios y documentados.
5. Investigar diferencias anómalas entre idiomas y comprobar posibles regresiones.
6. No confundir generación, validación y publicación efectiva. No modificar catálogos, índices, portadas ni activos globales sin el alcance y la autorización correspondientes.
