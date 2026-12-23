---
name: nauscopio-release
description: >-
  Runbook operativo COD-08 para validar, preparar y verificar cambios de activos
  (CSS/JS), Tema XML de Blogger o páginas editoriales de Nauscopio usando
  validación local, Chrome DevTools, control del registro de regresiones vigente y
  verificación dual local frente a Blogger real. Activar al preparar un despliegue,
  validar una versión candidata o verificar una publicación en nauscopio.blogspot.com.
---

# Despliegue y validación dual de Nauscopio (`COD-08`)

Sigue estrictamente la gobernanza de `.agents/rules/nauscopio-debug-mirrors.md` (`GOV-01`–`GOV-10`) y `.agents/rules/nauscopio-audit-code.md` (`COD-01`–`COD-08`). No infieras ningún estado ni marques `VERIFICADO` sin evidencia concreta (`GOV-05`).

## Fase 0 — Alcance, inventario y acceso
1. Lee `README.md` (versiones vigentes de activos, `GOV-08`) y `docs/regresiones.md` (registro vigente).
2. Declara herramientas y accesos reales disponibles (`CLI/archivos`, `Chrome DevTools`, `HTTP`, `git/gh`). Distingue siempre preparado en local, publicado en GitHub (SHA), disponible en CDN y activo en Blogger.

## Fase 1 — Validación estática local (antes de abrir navegador)
1. **JS (`initP52.js`):** ejecuta `node --check <archivo>`, comprueba equilibrio de `{}`/`()`, IIFE `'use strict'`, `0` dependencias externas, `0` trackers y soporte completo `es`/`en`/`de`/`ca`.
2. **CSS (`report-core`, `portada`):** comprueba que no rompe `<b:skin>` (`REG-05`), contraste reforzado ≥ `4,5:1` en modo oscuro para `.portada-bigcard` (`REG-06`), `svg:not([aria-hidden="true"])` (`REG-08`) y consolidación de bloques inline (`REG-15`).
3. **HTML / Tema XML (si aplica):**
   - Tema XML: línea `1` empieza exactamente por `<?xml` y `<script>` inline usa solo `/* ... */`, nunca `//` (`GOV-04`, `REG-09`).
   - Páginas: filtra comentarios `<!-- ... -->` antes de contar nodos, comprueba etiquetas escapadas en prosa (`REG-01`), cierre de `.indice-card` (`REG-02`), ausencia de `height="auto"` en `<svg>` (`REG-03`) y bloques de embargo `DESCOMENTAR AL PUBLICAR` intactos (`GOV-04`).
   - JSON-LD parseable sin errores y sincronización de índices/contadores (`CNT-06`) cuando proceda.
4. **Sin red.** Ejecuta las pruebas aplicables de tools/README.md. Para páginas Blogger añade REG-36 y los casos funcionales ES/EN. Comprueba dependencias antes de ejecutar. No generes informes en disco durante una revisión de lectura.
5. **Privacidad previa a compartir/publicar (`GOV-10`, `REG-25`):** revisa fuente sin filtrar, comentarios, metadatos, anexos, imágenes originales y archivos descargables para confirmar ausencia de credenciales, datos privados no autorizados o contenido embargado.

### Comprobación HTTP independiente
Con acceso autorizado, usa «python -B tools/audit_nauscopio.py --limit 5» para la muestra del sitio servido. Omite el límite solo en una auditoría completa. Usa «--out» únicamente con destino autorizado y sin sobrescribir informes previos. Registra cobertura y versión observada aparte de la candidata.

## Fase 2 — Validación previa en navegador (candidato local / previsualización)
Usa **Chrome DevTools** sobre el candidato local (nunca atribuyas resultados del Blogger anterior al candidato):
1. **Escritorio (`1280×900`):**
   - `0` errores de consola y `0` peticiones fallidas.
   - Rejilla `.indice-grid` en 2 columnas (`REG-02`), `.p52-meta-bar` correcta (`REG-10`), `0` peticiones `fetch()` hacia páginas índice desde portada (`REG-13`).
   - Alternar `#p52-theme-toggle` (claro ↔ oscuro) y comprobar contraste (`REG-06`), iconos UI (`REG-08`) y legibilidad de gráficos (`REG-19`).
2. **Móvil (`375×812`) e impresión:**
   - `scrollWidth <= clientWidth` (`0` desbordamiento horizontal).
   - Tablas `.responsive-cards` con `data-label` y `#mnav-auto` operativo.
   - Vista de impresión bajo `#p52-report.light`.
3. **Interacción y accesibilidad:**
   - Enlace *Saltar al contenido* (`initSkipLink`), apertura de anexos por `#hash` codificado (`REG-12`), calculadoras sin cabecera vacía ni `Zmin > Znom` oculto (`REG-11`), apertura única de lightbox con cierre `X`/`Escape` y foco restaurado (`REG-16`).

## Fase 3 — Compuerta de autorización y publicación (`GOV-04`, `GOV-06`)
Comprueba autorización explícita para la acción y destino (push, PR, Blogger); reutiliza la ya concedida sin ampliarla. Si falta, entrega el candidato y no publiques.
Cuando la acción esté autorizada:
1. Confirma repositorio de activos, remoto autorizado y SHA completo; coteja que el commit realmente está publicado en el destino. Un HEAD local no acredita publicación.
2. Verifica descarga íntegra del activo fijado por SHA completo en jsDelivr (nunca @main/latest), tipo esperado y huella SHA-256 de los bytes. HTTP 304 solo vale en consulta condicional con copia previamente verificada disponible.
3. Entrega el diff exacto a aplicar en `Tema → Editar HTML` de Blogger.

## Fase 4 — Validación posterior en Blogger real (separada de Fase 2)
Tras confirmar la publicación en Blogger:
1. Verifica en URLs públicas reales de `https://nauscopio.blogspot.com/` (raíz `/` y páginas `/p/...` afectadas) que el DOM sirve el nuevo SHA. Cuando aplique a activos jsDelivr, usa el auditor con --verify-sha, --verify-asset, --verify-digest RUTA=SHA256 y --verify-page URL para cada página exigida de la muestra. Consulta tools/README.md. Comprueba referencia HTML, bytes del CDN y por separado el DOM realmente servido; no presupongas que todas las páginas cargan todos los activos.
2. Repite en **Chrome DevTools** las comprobaciones pertinentes de Fase 2 sobre Blogger real (especialmente `REG-05` por `<b:skin>` y `REG-09` en `/`).
3. Si falta acceso a alguna comprobación, márcala como `SIN ACCESO` o `NO EJECUTADO`; nunca la des por válida.

## Entrega obligatoria (`GOV-05`, `GOV-07`)
Antes de emitir el dictamen final en cambios multiarchivo o previos a publicación, ejecuta una revisión de solo lectura según OPS-04 y OPS-17 (usar `verify-readonly` si está disponible) para confirmar rutas, líneas, pruebas (`unittest`, `node --check`, `--verify-sha`), privacidad (`GOV-10`/`REG-25`), bloques `DESCOMENTAR AL PUBLICAR` y salidas reales de comandos.

Abre y cierra el informe con dictamen formal (**`APTO`**, **`APTO CON RESERVAS`** o **`NO APTO`**), indicando alcance, fase y versión evaluada, acompañado de:
- Tabla de pruebas ejecutadas con estado formal (`VERIFICADO` · `FALLIDO` · `NO EJECUTADO` · `SIN ACCESO` · `NO APLICABLE`) y evidencia exacta.
- Hallazgos numerados (`P0`–`P3`, regla, tipo `defecto probado / riesgo / mejora / pendiente`, causa y corrección).
- Lista explícita de regresiones `REG-*` cubiertas y pendientes.

Antes del relevo a revisión, entrega el candidato y los resultados observables de las pruebas por riesgo. Usa Orchestrator si la separación de planificación y ejecución aporta valor. Trata la aprobación del plan y el permiso para ejecutar comandos como controles distintos.
