---
version: "alpha"
name: "Nauscopio"
description: "Sistema visual editorial y técnico de Nauscopio; referencia local derivada de sus activos CSS y JavaScript."
colors:
  primary: "{colors.dark.orange}"
  dark:
    bg: "#0f1115"
    card: "#1a1d24"
    card2: "#12151c"
    text: "#e8e8e8"
    strong: "#fff"
    muted: "rgba(255,255,255,.72)"
    muted2: "rgba(255,255,255,.60)"
    muted-strong: "rgba(255,255,255,.78)"
    faint: "rgba(255,255,255,.58)"
    border: "rgba(255,255,255,.10)"
    border2: "rgba(255,255,255,.16)"
    orange: "#ff8c00"
    orange-light: "#8a4800"
    red: "#ff4d4d"
    green: "#2ecc71"
    blue: "#3498db"
    yellow: "#f1c40f"
    purple: "#b07cd0"
    cyan: "#00bcd4"
    slate: "#8892a6"
    teal: "#00b894"
  light:
    bg: "#fafafb"
    card: "#fff"
    card2: "#f4f5f7"
    text: "#20242b"
    strong: "#111318"
    muted: "rgba(0,0,0,.82)"
    muted2: "rgba(0,0,0,.66)"
    muted-strong: "rgba(0,0,0,.82)"
    faint: "rgba(0,0,0,.62)"
    border: "rgba(0,0,0,.12)"
    border2: "rgba(0,0,0,.18)"
    purple: "#5e267a"
  print:
    bg: "#fff"
    card: "#fff"
    card2: "#fff"
    text: "#000"
    strong: "#000"
    muted: "rgba(0,0,0,.85)"
    muted2: "rgba(0,0,0,.72)"
    muted-strong: "rgba(0,0,0,.85)"
    faint: "rgba(0,0,0,.55)"
    border: "rgba(0,0,0,.18)"
    border2: "rgba(0,0,0,.28)"
    orange: "#8a4800"
    green: "#116b32"
    blue: "#0f5285"
    purple: "#5e267a"
    cyan: "#005f6b"
    teal: "#006b57"
    red: "#a50000"
    yellow: "#765e00"
  light-text:
    link: "#0f5285"
    orange: "{colors.dark.orange-light}"
    green: "#116b32"
    blue: "#12587a"
    purple: "#5e267a"
    yellow: "#765e00"
    red: "#a50000"
    cyan: "#005f6b"
    teal: "#006b57"
    pink: "#a1004b"
    slate: "#4a5264"
  chart:
    surface: "#fff"
    text: "#172b43"
    axis: "#64748b"
typography:
  body:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, \"Segoe UI\", Roboto, Helvetica, Arial, sans-serif"
    lineHeight: 1.65
    letterSpacing: "-.01em"
  h1:
    fontWeight: 800
    lineHeight: 1.2
    letterSpacing: "-.02em"
  subtitle:
    fontSize: "14px"
    fontWeight: 600
    lineHeight: 1.4
  badge:
    fontSize: "11px"
    fontWeight: 800
    letterSpacing: ".14em"
  caption:
    fontSize: "11.5px"
    lineHeight: 1.5
  mono:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, \"Liberation Mono\", monospace"
  chart:
    fontFamily: "Verdana, Arial, sans-serif"
    fontSize: "13px"
spacing:
  max: "1440px"
  gap: "24px"
  gap-medium: "18px"
  scroll-margin: "76px"
rounded:
  report: "16px"
  card: "14px"
  chart: "10px"
  badge: "999px"
components:
  header-dark:
    backgroundColor: "{colors.dark.card}"
    rounded: "{rounded.card}"
  header-light:
    backgroundColor: "{colors.light.card}"
    rounded: "{rounded.card}"
  badge-dark:
    textColor: "{colors.dark.orange}"
    rounded: "{rounded.badge}"
    typography: "{typography.badge}"
  badge-light:
    textColor: "{colors.light-text.orange}"
    rounded: "{rounded.badge}"
    typography: "{typography.badge}"
  chart-technical:
    backgroundColor: "{colors.chart.surface}"
    textColor: "{colors.chart.text}"
    rounded: "{rounded.chart}"
---

# DESIGN.md — Identidad visual de Nauscopio

## Overview

**V1.1.0 · 2026-12-11.** Diseño editorial técnico: lectura prolongada, datos comparables, navegación predecible y controles claros. El contenido tiene prioridad sobre los efectos visuales. La identidad se reconoce por la jerarquía, los fondos neutros, el naranja de marca y el tratamiento estable de gráficos, no por una decoración abundante.

**Autoridad:** este documento describe los activos locales, no los sustituye. Mandan GOV/COD y el CSS/JS efectivo (Tema XML → hojas compartidas → CSS de página → estilos residuales). Leer solo para tareas visuales, junto a `.agents/skills/nauscopio-frontend-design/SKILL.md`. El maestro reside en Antigravity; Chat On Steroids puede conservar un espejo exacto, nunca una especificación independiente.

**Fuentes cotejadas:** los siguientes SHA-256 identifican bytes locales, no certifican que Blogger los sirva actualmente. Consultar el inventario de activos de `README.md` del maestro y verificar el destino si importa producción.

| Archivo relativo al maestro | SHA-256 |
| --- | --- |
| `assets/v7.9/report-core.min.css` | `1e24b40995661ff9d61a22a75f2e7ee78160137e593cbc74b733b08b935d64ef` |
| `assets/v7.9/portada.css` | `b53546f85cdf3fb4e57a4f025137e23f2fc6e1d5d4a630b1aa99b2f6672cffd8` |
| `assets/v7.9/portada.min.css` | `a699483dcb140a32ba61567a425dff79173cbcbe0795a0a62af7e6572d8952c3` |
| `assets/v7.8/initP52.js` | `baad47bec3b9c9b7e533082a088a05410b4a03c77d5331a8ab5f0059022e7f6e` |

La estructura YAML sigue el enfoque de [DESIGN.md alpha de Google](https://github.com/google-labs-code/design.md/blob/main/docs/spec.md). Las claves de grupos son propias de Nauscopio; no se presupone que una herramienta externa interprete la cascada CSS ni que el formato alpha permanezca estable. Los valores fluidos se documentan en prosa sin aproximarlos a un tamaño fijo.

## Colors

- **Raíz:** `#p52-report` define los tokens base oscuros; `#p52-report.light` los modifica. **El inicio en el JS cotejado es claro si no hay una preferencia guardada**; `initP52.js` aplica el tema al iniciar y guarda la selección al pulsar el control si `localStorage` está disponible. No confundir la paleta base con el tema inicial.
- **YAML:** `colors.dark` contiene las declaraciones base; `colors.light` y `colors.print` contienen solo las sobrescrituras reales. Para obtener un modo efectivo, superponer su grupo al anterior según la cascada (impresión sobre el modo de pantalla). No copiar una paleta parcial como tema completo. Las claves de estos tres grupos corresponden a `--p52-<clave>`. Los grupos `light-text` y `chart` son valores de componentes, no variables nuevas.
- **Superficies:** `bg`, `card`, `card2`; texto: `text`, `strong`, `muted`, `muted2`, `muted-strong`, `faint`; separadores: `border`, `border2`. Los valores RGBA son translúcidos: el contraste depende del fondo final.
- **Acentos:** naranja de marca y estado activo; verde para confirmación, rojo para error, amarillo para cautela, azul para enlaces, cian para calculadoras/guías, púrpura/teal/slate para distinción técnica. No todos sirven como texto o foco en todos los fondos. Mantener etiqueta textual y, en gráficos, marcador/trazo/patrón además de color.

### Contraste por función

| Uso | Oscuro | Claro: referencia a reutilizar |
| --- | --- | --- |
| Enlace | `--p52-blue` | Regla existente de enlace, `colors.light-text.link` |
| Marca y badge | `--p52-orange` | `--p52-orange-light` para texto |
| Estados/chips | Clases existentes `.chip.*` | Variantes existentes `colors.light-text` y sus fondos |
| Calculadora/guía | `--p52-cyan` | Variante oscura del encabezado `.calc-card h3.seo-level-fix` |
| Gráfico técnico | Paleta de gráfico | Misma paleta si conserva fondo blanco |
| Impresión | — | Sobrescrituras de `colors.print`, fondo blanco y texto negro |

No aplicar automáticamente acentos vivos a texto normal sobre blanco o sobre `--p52-bg` claro. Por ejemplo, el foco general naranja del CSS base no garantiza por sí solo el contraste no textual de 3:1 sobre fondos claros; para un componente nuevo, elegir un indicador visible con contraste suficiente y medirlo. Los bordes decorativos pueden ser discretos, pero un control no debe depender de un límite imperceptible. Verificar el par real de colores renderizados, incluidos fondos translúcidos, estados interactivos y tarjetas de portada de fondo claro aun en modo oscuro (REG-06). WCAG 2.2 AA: 4,5:1 texto normal; 3:1 texto grande y contraste no textual aplicable; no equivale a certificar toda la interfaz.

## Typography

- Cuerpo: pila de `typography.body`, tamaño fluido `clamp(.84rem, .875rem + .15vw, .94rem)`, interlineado 1,65. No importar nuevas fuentes.
- `.h1`: `clamp(22px, 2.4vw, 28px)`; a ≤700 px: `clamp(18px, 4.5vw, 22px)`. Conservar jerarquía semántica y único H1 principal (convención COD), sin reemplazar encabezados por tarjetas decorativas.
- `.h1sub`, `.cap`, `.badge` según sus tokens; mayúsculas solo para etiquetas breves y cabeceras que ya siguen esa convención. Para títulos cortos como `.calc-card h3.seo-level-fix`, respetar el estilo existente de 12 px/peso 800, no aplicarlo al cuerpo.
- `.mono`, `.diag`, `.chip`: pila monoespaciada; números tabulares donde ayuden a comparar. Gráficos: Verdana/Arial/sans-serif, leyendas y unidades legibles. Los 13 px corresponden a reglas de texto de `.na-chart-svg` / `.na-fig`, no a todos los SVG.
- No imponer una escala tipográfica nueva ni reducir texto para resolver desbordamiento: probar reflujo y ampliación (200 %).

## Layout

- Contenedor `#p52-report`: ancho máximo `--p52-max`, margen automático, relleno base 20 px lateral/40 px inferior. `.layout`: rejilla con barra lateral `--p52-aside: clamp(200px, 18vw, 260px)` y contenido `minmax(0, 1fr)`. No dejar una columna vacía ni fijar un ancho estrecho que desaproveche el espacio.
- `--p52-gap` 24 px, a ≤1100 px 18 px; a ≤900 px el diseño general pasa a una columna y navegación móvil; a ≤700 px se compactan rellenos/cabecera y se reserva espacio para la barra superior. Los componentes pueden tener otros umbrales; consultar su CSS.
- Pruebas de referencia: 1280×900 y 375×812; reflujo a 320 píxeles CSS, con excepciones justificadas para gráficos o tablas que necesiten dos dimensiones. El desplazamiento horizontal, si es necesario, debe quedar dentro del componente, no de toda la página.
- Impresión: mantener resultado activo de filtros, texto, datos, leyendas, ecuaciones y fuentes; verificar en navegador, sin reaparecer filas ocultas ni perder contenido esencial. No inferir el resultado solo por existir `@media print`.

## Elevation & Depth

Preferir jerarquía tonal (fondo, tarjeta, tarjeta secundaria), bordes y espaciado. Las portadas tienen estilos específicos; no trasladar sus sombras ni fondos a informes por rutina. No añadir glassmorphism, transparencias decorativas o efectos 2.5D si dificultan lectura o rendimiento.

## Shapes

Usar radios de los componentes ya definidos: raíz 16 px (12 px en móvil), tarjetas principales `--p52-radius`, gráfico técnico 10 px, badge 999 px. Los desplegables y enlaces de navegación tienen reglas propias. No alterar la forma de un control para aparentar interactividad donde no existe.

## Motion & Micro-interaction

Retroalimentación breve y localizada; animar solo propiedades concretas, nunca `transition: all`. Respetar `prefers-reduced-motion`; el CSS cotejado desactiva transiciones del informe en ese modo. Sin animaciones en bucle o desplazamientos forzados. No ocultar información cuando el movimiento se reduce.

## Voice & Content Strategy

Español salvo petición, nivel bachillerato con rigor, sin retórica comercial. Primero conclusión útil, después explicación y detalle. Etiquetas de evidencia según CNT (p. ej., CONFIRMADO, OBSERVADO, CALCULADO, SIMULADO, HIPÓTESIS, ND), no solo color. Controles con verbos concretos, magnitudes/unidades explícitas, mensajes de error que expliquen el problema y permitan corregirlo; conservar localización, separadores y paridad ES/EN cuando corresponda.

## Components

| Función | Componentes que se deben considerar primero | Reglas de uso |
| --- | --- | --- |
| Cabecera y resumen | `.header`, `.badge`, `.hero-fast`, `.hero-summary`, `.tldr` | Título, resultado y acceso al detalle; no convertir el inicio en una portada gigante. |
| Índices y navegación | `.layout`, `.aside`, `.toc`, `.mnav`, `#mnav-auto`, `#p52-lang-toggle` | Conservar anclas y navegación móvil, sin duplicar la gestionada por JS. |
| Calculadoras | `.calc-card`, entradas etiquetadas, resultado dinámico | Unidades, valores válidos, errores, límites, teclado, foco y contraste; pruebas numéricas independientes. |
| Tablas | `.table-wrap`, `.table-wrap.responsive-cards`, `data-label` | Mantener encabezados, correspondencia de datos y comparación de columnas; tarjetas solo si mejoran comprensión. |
| Anexos | `details.veredicto`, `details.guide-sol`, `details.changelog` | Abrir con teclado/anclas, conservar estado y contenido imprimible según función. |
| Figuras y SVG | `.na-chart-svg`, `.na-chart-unified`, `.cap` | SVG con `viewBox`, sin `height="auto"` como atributo XML; para gráficos técnicos fondo blanco, texto oscuro, ancho máximo 780 px. No duplicar IDs o visores; distinguir iconos decorativos de datos informativos. |
| Cierre | `.na-glossary`, `.refs`, `.footer`, `.footer.footer-main` | Glosario pedagógico, fuentes precisas, trazabilidad y navegación. |
| Portadas | `.portada-bigcard` y reglas de `portada.css` / `portada.min.css` | No extrapolar la paleta de un informe a una tarjeta con fondo fijo. REG-06. |

El foco existente usa outline de 2 px con desplazamiento de 2 px y radio 6 px en controles generales, pero hay excepciones en navegación y salto al contenido. No copiarlo sin comprobar contraste, foco no oculto y teclado. Aplicar las pruebas detalladas del skill, incluida área táctil de 24×24 px CSS AA cuando proceda, con excepciones de WCAG; no convertir 44×44 en mínimo AA universal.

## Do's and Don'ts

- Reutilizar variables y clases existentes; CSS de página acotado a la raíz del informe. Consultar el activo real cuando falte un valor. Sin nuevos frameworks, fuentes remotas, trackers ni duplicidad de `initP52.js`/lightbox.
- Conservar datos, escalas, fórmulas, enlaces, evidencias, anexos, idiomas, modo claro/oscuro e impresión. Una mejora estética no autoriza una modificación científica ni global.
- Actualizar los tokens documentados solo tras cotejar los activos; ejecutar `python -B tools/check_design_tokens.py` desde el maestro y, si hay espejo CoS, añadir `--mirror <raíz-CoS>`. El verificador local comprueba declaraciones seleccionadas, huellas y paridad; no es un parser CSS/YAML general, linter oficial ni prueba de accesibilidad en navegador.
- Si faltan activos o difieren las huellas, registrar la limitación; no asumir que la guía o el espejo son vigentes ni editar automáticamente el CSS. Sin acceso al maestro, un espejo es una referencia fechada, no prueba de producción.
- Antes de entregar, seguir GOV/COD y `.agents/skills/nauscopio-frontend-design/references/pruebas-visuales.md` cuando se modifique interfaz. Publicar, sincronizar con repositorios o alterar activos compartidos exige autorización para ese destino.
