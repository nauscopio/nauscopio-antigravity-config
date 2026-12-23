---
trigger: model_decision
description: Reglas V11.2.4 para auditar, depurar y desplegar código (HTML, DOM, CSS, JS, accesibilidad, SEO diagnóstico por URL, Blogger XML y jsDelivr). Actívala siempre que audites código, SEO técnico, edites plantillas/activos o valides cambios técnicos.
---

# Auditoría Técnica y SEO — Nauscopio (`nauscopio.blogspot.com`) V11.2.4

> **Nota normativa:** Este documento se rige por la jerarquía, niveles (`[OBLIGATORIO]`, `[CONVENCIÓN]`, `[CONDICIONAL]`), estados de prueba, autorizaciones y escala `P0–P3` definidos en `nauscopio-debug-mirrors.md` (`GOV-01`–`GOV-10`).

## `COD-01` Alcance, limitaciones de Blogger y arquitectura del sitio `[OBLIGATORIO]`
- **Escalar al alcance:** ajusta inventario, pruebas y matriz al alcance solicitado; aplica auditoría integral solo cuando proceda.
- **Limitaciones de plataforma (Blogger):** Blogger restringe cabeceras HTTP personalizadas, `robots` por URL, formato nativo de sitemap y archivos en raíz. Separa siempre lo controlable, lo observable y lo no verificado (`sin control ≠ NO APLICABLE`).
- **Mapa técnico del sitio:**
  - Según el inventario de partida, el contenido público editorial reside en **Páginas Estáticas (`/p/*.html`)**; se registraron `0` entradas (`/search` y `sitemap.xml` vacíos). Verificar vigencia cuando sea relevante. Inventario canónico en `https://nauscopio.blogspot.com/sitemap-pages.xml` y feed Atom en `https://nauscopio.blogspot.com/feeds/pages/default`.
  - **Capas:** (1) Tema XML de Blogger (`<html expr:lang>`, `<head>`, `<b:skin>`, `recoverRoot()`, carga de activos jsDelivr); (2) activos compartidos en `nauscopio/nauscopio-assets` cuyo inventario y versiones vigentes figuran en `README.md` (`GOV-08`); (3) páginas editoriales (recuento histórico aproximado: 54; verificar inventario actual) envueltas en `<div id="p52-report" lang="..." class="light">` y páginas heredadas (recuento histórico aproximado: 6) del directorio *Kiosco* (`kiosko`, `inversion`, `revistas`, `cultura`, `bitacoras`, `activismo`).

## `COD-02` Inventario de herramientas y mapeo prueba → herramienta `[OBLIGATORIO]`
- Antes de concluir, inventaria herramientas disponibles, accesos, archivos y permisos (`capacidad ≠ acceso ≠ prueba ejecutada`).
- **Mapeo prueba → herramienta:**
  - **Navegador:** DOM renderizado, interacción, consola, modo oscuro, móvil/impresión.
  - **Cliente HTTP:** códigos de estado, cabeceras, redirecciones `Location`.
  - **Archivos / CLI:** código fuente, lint, tests y validadores locales.
  - **Candidatos XML, SVG y HTML:** antes del dictamen, ejecuta `python tools/validate_local.py <archivo-candidato>` desde la raíz maestra (`tools/README.md`). Cubre `<?xml`, `//` en `<script>` XML, jsDelivr `@main`/`@latest`, `REG-03`, `REG-22`, `<img>`, anclas `#...`, JSON-LD, notas internas `[[`/`TODO`, `noopener`/referidos y `--` en embargos. Registra ruta, huella y resultado. La sintaxis XML local no demuestra aceptación por Blogger.
  - **OpenSEO:** rastreo externo y Lighthouse (si existe acceso).
  - **GSC / Bing:** estados reales del buscador (si existe acceso).
- Registra modo, fecha, entradas, resultado y evidencia de cada prueba conforme a `GOV-05`.
- Reglas de no inferencia: `archivo subido ≠ versión publicada`; `prueba directa ≠ indexación`. Si falta acceso a una herramienta, continúa las fases independientes y registra los pendientes sin inferir resultados.

## `COD-03` Auditoría HTML, DOM y accesibilidad
**Requisitos `[OBLIGATORIO]`:**
- **Filtrado de comentarios en HTML crudo:** elimina `<!--[\s\S]*?-->` (p. ej. bloques `<!-- CHECKLIST — ANTES DE PUBLICAR ... -->`) antes de contar nodos rotos o enlaces visibles para evitar falsos positivos.
- **Etiquetas literales en prosa/changelogs:** cualquier mención a etiquetas HTML (`<a>`, `<main>`, `<div class="...">`) debe ir escapada con `&lt;` / `&gt;` dentro de `<code>...</code>` (`REG-01`).
- **Integridad de `.indice-grid`:** cada tarjeta debe abrir `<div class="indice-card"...>` y cerrar `</div>` antes de la siguiente tarjeta o `<details>` (`REG-02`).
- **SVGs embebidos:** prohibido el atributo XML `height="auto"` (`REG-03`). Usa `viewBox` + `width="100%"` y controla la altura por CSS.
- **Imágenes (`<img>`):** prohibidos `<img>` reales sin `src` o con `src="null"`/`"undefined"`. Imagen principal (`§0 exec-img`), si visible inicialmente y candidata a LCP: valorar `loading="eager"`, `fetchpriority="high"` y resolución suficiente. En Blogger, declarar explícitamente `loading="eager"` (si se omite, la plataforma inyecta `loading="lazy"` automáticamente) y comprobarlo en el HTML servido. Imágenes fuera de pantalla: valorar `loading="lazy"`. Indicar dimensiones intrínsecas o relación de aspecto y `alt` descriptivo (`alt=""` solo si decorativa). No exigir imagen principal donde no corresponda.
- **Imagen social de los informes `[OBLIGATORIO]`.** Desde el 16-12-2026, crear o sustituir cada imagen social de informe en **1600 × 900 px exactos (16:9)**. Comprobar los píxeles reales del archivo que se va a entregar o subir. La relación de aspecto, el tamaño en pantalla, una vista previa del chat y el segmento `/s1600/` de una URL no acreditan las dimensiones. Si el mismo archivo aparece en `<img>` o en `ImageObject` de JSON-LD, indicar `width="1600"` y `height="900"` en HTML y los números `1600` y `900` en JSON-LD. Mantener el diseño adaptable. Quedan fuera las miniaturas, los gráficos interiores y el logotipo genérico. Se conservan las imágenes anteriores hasta su sustitución.
- **Estructura y accesibilidad:** un `<h1>` principal por informe como convención Nauscopio (comprobar también el DOM envuelto por Blogger); jerarquía de encabezados válida sin `<h3>` vacíos u ocultos; landmarks semánticos (`header`, `nav`, `main`, `article`, `aside`, `footer`); IDs y anclas existentes; `<a href>` rastreables; navegación por teclado y foco visible; contraste WCAG AA aplicable: texto normal 4,5:1, texto grande 3:1, componentes y gráficos sujetos a contraste no textual 3:1; considerar excepciones del estándar. Objetivos internos más exigentes se etiquetan como convenciones; contenido esencial accesible sin JS.

**Convenciones de Nauscopio `[CONVENCIÓN]`:**
- Usar `<nav aria-label="...">` (en índice y móvil) en lugar de `div role="navigation"`.
- No agrupar dos enlaces de informes distintos dentro del mismo `<h3>` (usar `<h3>` descriptivo + `<ul>`).
- **Imágenes de Historia y Economía (16:9):** `1600 × 900 px` para hero e imagen social obligatoria (`REG-35`), `1200 × 675 px` para imagen de cierre del informe y `600 × 338 px` para miniaturas en portadas e índices.

## `COD-04` Auditoría CSS, cascada Blogger y modos visual/impresión
- **Jerarquía de estilos `[OBLIGATORIO]`:** `<b:skin>` (Tema XML) → hojas compartidas (`report-core`, `report-extras`, `portada`) → CSS de página → `<style>` inline residual.
- **Trampas conocidas de la cascada (`docs/regresiones.md`):**
  - `.indice-card` usa Flexbox (`gap` + `margin` se suman, `REG-04`).
  - `<b:skin>` impone globalmente `li { margin: 10px }` y `min-height: 44px` en tarjetas compactas (`REG-05`).
  - Modo oscuro (`#p52-report:not(.light)`): como **`[CONVENCIÓN]` interna reforzada** de Nauscopio (distinta de los mínimos generales WCAG AA de `COD-03`: `4,5:1` texto normal y `3:1` texto grande/no textual), verificar contraste ≥ `4,5:1` en los elementos textuales de `.portada-bigcard` (`.chip.*`, `.count-bubble`, `.ghost`, `<strong>`) (`REG-06`).
  - Huecos Flexbox en `.kicker` al usar `<span>` dinámico hijo directo (`REG-07`).
  - SVGs en modo oscuro: `#p52-report svg:not([aria-hidden="true"])` mantiene fondo `#FFFFFF` y texto `#111111` (paleta intacta); la implementación heredada identifica iconos UI con `aria-hidden="true"` para heredar `currentColor` sin caja blanca (`REG-08`). En futuras revisiones autorizadas separar presentación mediante clase o `data-*`; reservar `aria-hidden` para semántica de accesibilidad, nunca ocultar contenido informativo por motivos visuales.
- **Controles de UI y modos `[CONVENCIÓN]`:**
  - Escapes ASCII en `content:` (p. ej. `"\25B8"`).
  - Tipografía/espaciado fluido con `clamp()`.
  - Botón «volver arriba» oculto con `visibility: hidden` además de `opacity: 0`.
  - Impresión bajo `#p52-report.light`.
  - Contenedores `sticky` con `min-height: 0`.
  - Leyenda `<details>` operativa si procede y `.chip` sin desbordamiento horizontal.
- **Higiene de CSS inline `[CONVENCIÓN]`:** las reglas compartidas (`.aside` scrollable, `.mnav-fallback`, `.p52-skip-link`, `.p52-meta-bar`, `.calc-card h3.seo-level-fix`) pertenecen a `report-core.min.css`, no a `<style>` inline repetidos (`REG-15`).

## `COD-05` Auditoría JavaScript, duplicidad de componentes y observadores `[OBLIGATORIO]`
- **Cero duplicidades conflictivas:** verifica ausencia de controles, event listeners, CSS, JS, metadatos, bloques JSON-LD, **visores fotográficos (lightbox/modales) y colisiones de IDs internos SVG** innecesariamente duplicados entre Tema XML, `initP52.js` y HTML de página.
- **Redirección raíz (`recoverRoot()`):** debe devolver control a enlaces manuales si `pathname !== '/'` o tras `2000 ms`, respetar `GOV-04` (`/* ... */`) y probarse en `/` (`REG-09`).
- **Comportamiento de `initP52.js`:**
  - Vanilla JS en IIFE `'use strict'`, `0` dependencias externas, `0` analítica/trackers, soporte completo i18n (`es`, `en`, `de`, `ca`) y separador decimal (`.` en `en`, `,` en el resto).
  - **Conteo de palabras (`.p52-readtime`):** iterar sobre `main, [role="main"], .main, article`, escoger el de mayor número de palabras y caer a `#p52-report` si es `< 200` (documentar y contrastar con el código vigente los umbrales de 200 y 150 palabras y su función; `REG-10`).
  - **Calculadoras (`initCalculators`):** sin selector `#c-load`, no imprimir cabeceras vacías ni divisiones por cero (`Zmin > Znom`: detectar inconsistencia, explicar el ajuste si se aplica, mostrar entrada original y valor efectivo, no ocultar cambios; `REG-11`). Advertir que cargas resistivas equivalentes no reproducen impedancia compleja ni fase dependiente de frecuencia.
  - **Hash y anexos:** usar `decodeURIComponent(location.hash.slice(1))` con `try/catch` para abrir `<details>` con IDs codificados (`REG-12`).
  - **`IntersectionObserver`:** comprobar que observa todos los elementos con `id` enlazados desde el índice, incluidas las tarjetas cuando corresponda.
  - **Rendimiento en portadas:** `NauscopioCounters` debe leer de `#nauscopio-source-counts`; prohibido hacer `fetch()` al HTML completo de los índices (`REG-13`).
  - **Accesibilidad JS:** verificar `initSkipLink`, `aria-pressed` en `#p52-theme-toggle`, `aria-expanded`/`aria-controls` en anexos, `aria-live="polite"` en calculadoras y trampa de foco (`Escape`/`Tab`/restauración de foco) en el lightbox.

## `COD-06` Presupuesto de peso y eficiencia técnica `[CONDICIONAL]`
- **Sin techo absoluto al HTML total:** no impongas un límite rígido de KB al HTML de página, ya que las monografías largas (10.000–23.000+ palabras con SVG inline) son legítimas.
- **Criterio de evaluación:** evalúa el peso en relación con la extensión, complejidad y utilidad documental del contenido. Penaliza únicamente la **redundancia técnica** (CSS/JS inline repetido consolidable, activos duplicados o sin minificar, peticiones de red innecesarias como `fetch()` de índices).

## `COD-07` Auditoría SEO diagnóstico por URL canónica y buscadores
La secuencia `válido → accesible → rastreable → indexable → indexado → visible → posicionado` es un **modelo diagnóstico de estados independientes**, no una cadena causal estricta (una página con HTML inválido puede indexarse y posicionarse).

- **A. Inventario y matriz por URL `[OBLIGATORIO]`:** cruzar Blogger, `sitemap-pages.xml` e índices; clasificar cada URL (`canónica`, `traducción autónoma`, `duplicada`, `redirección legítima`, `noindex`, `retirada`). Campos de matriz: idioma, versión, HTTP, redirecciones, robots, canonical, `hreflang`, sitemap, enlaces entrantes/profundidad, HTML/DOM, GSC/Bing, fecha, incidencia, causa, prueba y seguimiento. Históricos fechados ≠ estado actual.
- **B. Acceso (prioritario; severidad según GOV-07) `[OBLIGATORIO]`:** comprobar HTTP `200`/`3xx`/`4xx`, `Location`, HTTPS, `?m=1`, JS, `meta refresh`, HTML inicial vs DOM vs móvil; comparar URL afectada vs control; separar raíz (`/`) de interiores (`/p/...`). `OpenSEO HTTP 200 ≠ Googlebot correcto`; `UA simulado ≠ bot autenticado`; `navegador ≠ cliente HTTP ≠ Googlebot`.
- **C. Rastreo, indexabilidad y canonicalización (prioritario; severidad según GOV-07) `[OBLIGATORIO]`:** `robots.txt` (verificar política autorizada para buscadores/IA sin modificarla por iniciativa propia, bloqueo de `/search` y declaración de `sitemap.xml` y `sitemap-pages.xml` cuando proceda), meta/`X-Robots-Tag`, `rel="canonical"` HTML/HTTP y destino exacto igual a `sitemap-pages.xml`, y coherencia de enlaces. Para traducciones autónomas: canonical propia; `hreflang` válido, **recíproco** y equivalente solo para variantes existentes (`es`, `en`, `ca`, `de` y `x-default` cuando proceda); `<html lang>` idéntico a `#p52-report lang`. **Metadatos sociales (convención independiente de indexabilidad):** verificar `og:image` y `twitter:image` (`summary_large_image`) en las páginas editoriales aplicables. Para la imagen social propia de un informe, aplicar `COD-03` y `REG-35`. Tras publicar, comprobar que ambas URL sirven la imagen prevista de **1600 × 900 px**. Cuando proceda la reserva genérica del tema, conservar `nauscopio-logo-1200x630.png`. Evitar etiquetas duplicadas entre el tema y el informe. `lastmod` `[CONDICIONAL]`: actualizar solo tras cambios reales cuando sea controlable.
- **D. Descubrimiento (severidad según GOV-07) `[OBLIGATORIO]`:** enlaces `<a href>` reales, huérfanas, profundidad de clic, entrantes y enlaces rotos o redirigidos; priorizar portada e índices.
- **E. Contenido SEO (severidad según GOV-07) `[OBLIGATORIO]`:** originalidad, duplicación, título, descripción, `H1`, imágenes y vigencia. «Rastreada, no indexada» no prueba baja calidad; no truncar títulos mecánicamente.
- **F. JSON-LD (severidad según GOV-07) `[OBLIGATORIO]`:** parseable sin errores (`JSON.parse` / `ConvertFrom-Json`), `TechArticle` cuando corresponda, `author`, `publisher`, URL, `inLanguage`, fechas `datePublished`/`dateModified` ISO 8601 (`YYYY-MM-DD` si solo consta la fecha; si se conoce la hora exacta, incluir también la zona horaria; no inventar horas), `isAccessibleForFree: true`, `about` (`@type: "Thing"`), `CollectionPage.hasPart` en portadas/índices y `BreadcrumbList` de 3 niveles en informes. Sin duplicados del tema, FAQ no visible ni reseñas ficticias. `JSON-LD válido ≠ indexación`.
- **G. Buscadores y seguimiento `[CONDICIONAL]`:**
  - **GSC:** inspección almacenada/directa, último rastreo, cobertura, canonical declarado/elegido, sitemap, consultas, impresiones, clics, CTR y posición.
  - **Bing / IndexNow:** inspección, cobertura, sitemap y envíos; **`IndexNow` solo con clave alojada y validada**; envío aceptado ≠ indexación.
  - **OpenSEO y otros:** registrar fecha, cobertura, renderizado JS y Lighthouse; no equiparar a Googlebot ni inferir indexación indirecta. Evitar solicitudes de reindexación repetidas sin cambios reales.

## `COD-08` Flujo de cambios, despliegue y validación dual `[OBLIGATORIO]`
- Separa comprobaciones sin red, muestra HTTP acotada, auditoría completa y navegador. Indica rutas, dependencias, idiomas y versiones cubiertos. Una auditoría del sitio publicado no valida la candidata local.
- REG-36 (scripts de páginas Blogger). En las cadenas JS y JSON-LD afectadas protege € con \u20AC y ’ con \u2019. Conserva los escapes al exportar. Simula la conversión a &#8364; y &#8217; en copias ES/EN. Verifica valores calculados, texto mostrado, descripciones SVG y JSON-LD interpretado. Examina coincidencias en comentarios o ejemplos antes de corregir. Tras publicación autorizada repite sobre HTML servido y DOM. Evita sustituciones globales.

1. **Antes de editar (`GOV-06`):** definir alcance, versiones, dependencias, riesgos y criterios de aceptación; preservar originales, contenido, cifras, gráficos y funciones; guardar diff.
2. **Flujo obligatorio:** `reproducir → causa → test previo → corregir → regresión → autorizar → publicar → verificar → registrar`.
3. **Validación local:** ejecutar lint y tests (matemáticos, funcionales, documentales, HTTP/DOM) sin debilitarlos. Si existe un validador local (p. ej. `check_informe.py` `[CONDICIONAL]`), ejecutarlo, registrar comando/salida/código y comprobar su cobertura (`éxito ≠ validación universal`). Verificar equilibrio de `{}`/`()`, soporte de 4 idiomas en `i18n` y ausencia de reglas destructivas sobre `<b:skin>`.
   - **Privacidad previa a compartir/publicar (`GOV-10`, `REG-25`):** revisar también fuente sin filtrar, comentarios, metadatos, anexos, imágenes originales y descargas; no confundir filtrado para contar nodos con saneamiento.
4. **Publicación en GitHub (`nauscopio/nauscopio-assets`):** solo con autorización explícita (`GOV-04`, `GOV-06`).
5. **Validación dual de regresiones (local vs Blogger real):** separar aceptación previa de verificación posterior. Antes de publicar, probar el candidato en Chromium/entorno local y, si existe, entorno de previsualización; no atribuir resultados del Blogger anterior al candidato. Tras publicación autorizada, comprobar versión efectiva y repetir pruebas pertinentes **por separado** en las URLs públicas reales de Blogger (`Invoke-WebRequest`/HTTP + navegador real), consultando `docs/regresiones.md`; sin acceso, registrar pendiente y no declarar publicada ni verificada la versión:
   - **Escritorio (`1280×900`):** flujo de lectura, 2 columnas en `.indice-grid`, modo claro y oscuro, `.p52-meta-bar`, `0` errores de consola y `0` peticiones fallidas.
   - **Móvil (`375×812`) e impresión:** `0` desbordamiento horizontal (`scrollWidth <= clientWidth`), tablas `.responsive-cards` con `data-label`, `#mnav-auto` operativo e impresión limpia en `#p52-report.light`.
6. **Regresiones visuales adicionales:** probar apertura única de fotos, cierre X/Escape, tamaño y foco restaurados; comprobar independencia del visor SVG, referencias internas únicas, ausencia de texto solapado o recortado y legibilidad de gráficos dinámicos en ambos modos. Revisar los casos aplicables del registro.
7. **Control de regresión documental:** contrastar cambios de peso por idioma con contenido, gráficos y activos; investigar diferencias inexplicadas sin imponer igualdad de tamaños.
