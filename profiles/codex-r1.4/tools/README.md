# Herramientas de Auditoría — Nauscopio (`V11.2.1`)

Script autónomo en Python para auditar todo el sitio de **Nauscopio** (`https://nauscopio.blogspot.com`) a partir de `sitemap-pages.xml`, sin modificar archivos existentes y sin dependencias externas para la auditoría HTTP/HTML/SEO/catálogos.

## Qué comprueba

- **Descubrimiento y rastreo:** lee `sitemap-pages.xml`, verifica `robots.txt` (`/search` bloqueado y `Sitemap:` declarado) y ejecuta una sonda `soft 404` sobre una ruta inexistente (`404`/`410`, desactivable con `--skip-soft-404`).
- **SEO y espejos (`COD-07`, `GOV-03`, `CNT-05`):** `HTTP 200`, `canonical` exacto, `<html lang>` frente a `#p52-report lang`, `hreflang` válido y recíproco entre idiomas, `og:image`/`twitter:image` presentes y sin duplicados (`REG-23`), y JSON-LD parseable con fechas ISO 8601.
- **Integridad HTML/DOM y seguridad (`COD-03`, `GOV-04`):** ignora comentarios `<!-- DESCOMENTAR AL PUBLICAR ... -->`, detecta `<svg height="auto">` (`REG-03`), `<img>` sin `src` válido, múltiples `<h1>`, `div role="navigation"`, activos en jsDelivr sin commit SHA completo de 40 caracteres y verificación opcional de SHA exacto en producción con `--verify-sha <SHA>` (+ `--verify-asset`).
- **Catálogos y limpieza editorial (`CNT-01`, `CNT-06`):** cuadre entre tarjetas `.indice-card`, píldoras `.na-filter-pills`, `hasPart` del JSON-LD y `#nauscopio-source-counts` en portadas; enlaces internos `/p/...` rotos, páginas huérfanas, parámetros de afiliado/tracking (`?tag=`, `utm_`) y marcadores `TODO`/`[[` visibles.
- **Navegador real opcional (`--browser`):** si instalas Playwright, abre cada página en escritorio (`1280×900`) y móvil (`375×812`) para detectar errores de consola, recursos fallidos (`>=400`) y desbordamiento horizontal.

## Uso rápido

Desde la raíz del proyecto:

```powershell
# Auditar todo sitemap-pages.xml y guardar el informe en Markdown
python tools/audit_nauscopio.py --out tools/informe-auditoria.md

# Auditar también en JSON estructurado
python tools/audit_nauscopio.py --out tools/informe-auditoria.md --json-out tools/informe-auditoria.json

# Prueba rápida sobre las 5 primeras páginas
python tools/audit_nauscopio.py --limit 5

# Auditar una o varias URLs concretas
python tools/audit_nauscopio.py --url https://nauscopio.blogspot.com/p/portada.html --url https://nauscopio.blogspot.com/p/front-page.html

# Verificar referencias, tipo y bytes esperados de un activo en jsDelivr
python tools/audit_nauscopio.py --verify-sha 363a1c8452e057bc29d7b0c9ec3c0c9426424ca4 --verify-asset report-core.min.css --verify-digest v7.9/report-core.min.css=1e24b40995661ff9d61a22a75f2e7ee78160137e593cbc74b733b08b935d64ef
```

El auditor HTTP distingue ahora el código de salida del dictamen: 0 sin defectos en los controles exigidos, 1 defecto probado, 2 prueba esencial incompleta; los defectos prevalecen. El navegador omitido es opcional, solicitado es esencial. Usa --verify-digest RUTA=SHA256 y, si procede, --verify-page URL repetible. No presupongas que todos los activos aparecen en todas las páginas. En una auditoría completa no se declaran páginas huérfanas sin comprobar todos los índices y portadas configurados.

## Validación opcional con navegador (`--browser`)

Si quieres activar las comprobaciones visuales de escritorio y móvil con Playwright:

```powershell
pip install playwright
playwright install chromium
python tools/audit_nauscopio.py --browser --out tools/informe-auditoria.md
```

Si ejecutas `--browser` sin tener Playwright instalado, el informe lo registrará como `SIN ACCESO` según `GOV-05`, sin bloquear el resto de comprobaciones; la salida será 2 si no hay defectos y la prueba solicitada quedó incompleta.

## Tests unitarios (sin conexión)

```powershell
python -B -m unittest -v tools/test_audit_nauscopio.py tools/test_validate_local.py tools/test_stop_check.py tools/test_check_config_sync.py
```

## Validación local de candidatos

### Identidad visual (DESIGN.md)

Desde la raíz maestra, `python -B tools/check_design_tokens.py` comprueba la correspondencia de los tokens documentados con las declaraciones CSS de base, claro, impresión y los valores seleccionados de componentes, las huellas SHA-256 de las cuatro fuentes y las referencias internas de tokens. `--mirror <raíz-CoS>` coteja también los bytes de DESIGN.md, el skill frontend y su referencia de pruebas. No modifica archivos ni requiere red o paquetes externos. `python -B -m unittest -v tools/test_check_design_tokens.py` ejecuta sus pruebas. Salidas: 0 sin hallazgos; 1 discrepancias o formato inválido; 2 comprobaciones incompletas por acceso/cobertura, si no hay defectos comprobados. Es un control acotado, no un linter YAML/CSS general ni una auditoría WCAG o de Blogger publicado.

Cuando cambie una fuente, revisar el diff de activos y actualizar explícitamente DESIGN.md y sus huellas; no regenerar sin comprobar las reglas afectadas. Sin modificación de interfaz no procede ejecutar pruebas visuales del sitio por este control documental.

```powershell
python tools/validate_local.py docs/blogger/theme-nauscopio.xml
# Sustituye los nombres por los archivos que quieras comprobar.
python tools/validate_local.py informe.html figura.svg
```

El validador funciona sin red. Comprueba la declaración y sintaxis XML del tema (incluidos comentarios `//` en `<script>`), URLs jsDelivr sin SHA completo (`@main`/`@latest`), SVG independientes o incrustados (`height="auto"`, IDs duplicados y referencias locales sin destino), `<img>` sin `src`/`alt`, anclas internas `#...` sin destino, JSON-LD inválido, notas internas (`[[`, `TODO`, `pendiente de redactar`), `target="_blank"` sin `rel="noopener"`, parámetros `?tag=`/`utm_` y `--` en comentarios de embargo. Devuelve código 0 sin hallazgos aplicables, 1 si detecta un fallo y 2 ante comprobaciones esenciales incompletas o argumentos incorrectos. Un defecto demostrado prevalece sobre una comprobación incompleta. Para conservación sin consolidación de bloques JS/style, añadir --strict-base a --base; comprueba recuentos, no identidad literal. Las rutas privadas se comprueban también tras decodificar entidades y codificaciones XML admitidas, incluidas rutas UNC/file:. No es una certificación universal de privacidad. En XML se comprueba la primera línea decodificada, sin acreditar aceptación del archivo por Blogger. Las referencias generadas por JavaScript o definidas dentro de hojas CSS requieren comprobación en navegador.

| Responsable | Qué comprueba |
| --- | --- |
| Scripts locales | Sintaxis XML, referencias SVG, IDs, anclas y metadatos cuando exista una regla verificable. |
| Navegador y verificación humana | Consola, diseño móvil, impresión, legibilidad de SVG, foco y controles del visor. Las expresiones propias de Blogger requieren probar el tema en ese entorno. |
| Auditoría con IA | Equivalencia técnica ES/EN, significado de gráficos, rigor de fuentes y coherencia de las conclusiones. Cada hallazgo requiere una evidencia y una forma de reproducirlo. |
| Auditor HTTP del sitio | Enlaces, redirecciones, canonical, hreflang y activos en las URLs que realmente sirve Blogger. |

## Sincronización de configuraciones

El comprobador de solo lectura tools/check_config_sync.py verifica que el portable reproduce los cinco módulos; --mirror RUTA_COS coteja 19 archivos comunes y el portable R5. --public RUTA_REPO añade inventario del README y enlaces locales de la copia pública. No sincroniza, no escribe ni sustituye REG-25. El hook Stop selecciona las baterías pertinentes y distingue parada por límite/falta de acceso de aceptación. El registro local de optimización no se redistribuye en esta candidata.

## MCP de activos en solo lectura

Esta candidata Codex no incluye la plantilla MCP; se encuentra en el [núcleo público vigente](https://github.com/nauscopio/nauscopio-antigravity-config/blob/829334dc34878482c0f0407ef5aaf1ed938c54e4/examples/nauscopio/tools/mcp-assets-readonly.example.json) y no acredita una conexión activa en Codex. Para otro equipo, copia `mcp-assets-readonly.example.json` como `mcp-assets-readonly.json` y sustituye la ruta de ejemplo por la ruta absoluta de la carpeta de activos. El perfil local define un servidor MCP local por entrada y salida estándar para un cliente que admita ese transporte. Limita la raíz a `assets` y desactiva herramientas de escritura. El perfil y la plantilla fijan filesystem 2.4.3; probado en instalación temporal con raíces ficticias. Cada cliente debe cargar el perfil para utilizarlo; no se ha cambiado ni comprobado la conexión global activa. Los archivos que el cliente lea pueden enviarse a su proveedor según cómo esté configurado.

## Investigación de fuentes externas (fuera de este script)

Para recopilar y contrastar fuentes externas (fichas de fabricantes, reseñas técnicas o PDFs) antes de redactar informes, la combinación recomendada en local es **Crawl4AI** (webs a Markdown) + **MarkItDown** (PDFs/Office a Markdown).
