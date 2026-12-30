# Historial de Defectos y Pruebas de Regresión — Nauscopio

Registro heredado de V11.1 de defectos reportados en Nauscopio (`nauscopio.blogspot.com`) y sus pruebas de regresión asociadas. Las entradas REG-01–15 proceden del ZIP V11.1; sus fuentes originales, fechas y versiones no están incluidas de forma sistemática: evidencia histórica pendiente de cotejo. Consultar antes de editar plantillas, activos compartidos o índices (`GOV-08`, `COD-04`, `COD-08`).

| ID | Defecto histórico documentado | Regla asociada | Prueba de regresión (Local / Chromium y Blogger real) |
| :--- | :--- | :--- | :--- |
| `REG-01` | Etiquetas HTML literales sin escapar (`<a>`, `<main>`, `<div class="...">`) en prosa o changelogs provocan cascadas de nodos fantasmas hasta el `<footer>` y rompen `querySelector('main')`. | `COD-03` | Inspeccionar DOM renderizado en navegador y verificar que `document.querySelector('main')` contiene el cuerpo esperado y ningún nodo de prosa queda envuelto en `<a>` fantasma. |
| `REG-02` | Cierre `</div>` omitido en `.indice-card` cierra prematuramente `.indice-grid` y apila las tarjetas siguientes fuera de la rejilla de 2 columnas. | `COD-03` | Comprobar equilibrio de `<div>` en `.indice-grid` y verificar visualmente 2 columnas en escritorio (`1280×900`) tanto en local como en Blogger publicado. |
| `REG-03` | Atributo XML `height="auto"` en `<svg>` embebidos dispara el error de consola `Error: <svg> attribute height: Expected length, "auto"`. | `COD-03` | Verificar `0` errores SVG en consola y comprobar que los SVG usan `viewBox` + `width="100%"` con altura controlada vía CSS (`max-width: 100%; height: auto`). |
| `REG-04` | En `.indice-card` con Flexbox (`display: flex; flex-direction: column`), `gap` y `margin` se suman en lugar de colapsar. | `COD-04` | Verificar en estilos computados que `margin` vertical de hijos directos y `gap` del contenedor no generan doble separación. |
| `REG-05` | Reglas heredadas de `<b:skin>` (`li { margin: 10px }` y `#p52-report .indice-card.compact h3 > a { min-height: 44px; padding: 8px 0 }`) alteran listas y tarjetas compactas. | `COD-04` | Probar en **Blogger real publicado** (donde aplica `<b:skin>`) que las listas y tarjetas compactas sobrescriben explícitamente ambos valores. |
| `REG-06` | En modo oscuro (`#p52-report:not(.light)`), `.portada-bigcard` fuerza fondo claro y reduce contraste en `.chip.*`, `.count-bubble`, `.ghost` o `<strong>`. | `COD-04` | Activar `#p52-theme-toggle` en portada y verificar la convención reforzada ≥ `4,5:1` en los elementos textuales de `.portada-bigcard`. |
| `REG-07` | Huecos Flexbox en `.kicker` (`display: inline-flex; gap: Xpx`) separan palabra y `<span>` dinámico generando textos como `"3 informe s"`. | `COD-04` | Verificar en DOM renderizado que palabra + `<span>` dinámico están envueltos en un único `<span>` padre sin espacio espurio. |
| `REG-08` | Iconos SVG de botones/UI sin `aria-hidden="true"` heredan caja blanca en modo oscuro en lugar de `currentColor`. | `COD-04` | Alternar modo oscuro y comprobar que iconos UI decorativos conservan su semántica y no reciben caja blanca; los esquemas técnicos conservan fondo `#FFFFFF` y texto `#111111`. |
| `REG-09` | Comentarios `//` en `<script>` inline del Tema XML partidos por el ajuste de línea de Blogger provocan `SyntaxError` y pantalla en blanco en `recoverRoot()`. | `GOV-04`, `COD-05` | Verificar línea `1` `<?xml`, ausencia de comentarios de línea `//` en `<script>` inline del XML (no confundir con URLs o cadenas) y probar carga directa de `https://nauscopio.blogspot.com/` sin pantalla en blanco ni errores de consola. |
| `REG-10` | Conteo `.p52-readtime` tomaba el primer `querySelector('main, ...')` y fallaba si existía un nodo previo vacío o corto. | `COD-05` | Verificar que `initP52.js` evalúa todos los candidatos, selecciona el de mayor conteo y cae a `#p52-report` si es `< 200` palabras. |
| `REG-11` | `initCalculators` imprimía cabecera `<span class="co-head">Comparación de escenarios fijos</span>` vacía en páginas con `data-refs` sin `#c-load`. | `COD-05` | Probar una página con `data-refs` sin `#c-load` y confirmar que no se renderiza cabecera vacía ni divisiones por cero; probar `Zmin > Znom` con aviso y valores original/efectivo. |
| `REG-12` | Anexos `<details>` con IDs acentuados o codificados en `location.hash` no se abrían automáticamente al cargar. | `COD-05` | Navegar a una URL con `#ancla` codificada y verificar apertura automática del `<details>` correspondiente sin excepción JS. |
| `REG-13` | `NauscopioCounters` hacía `fetch()` al HTML completo de los índices (`~125 KB` por visita) solo para contar `hasPart.length`. | `COD-05`, `COD-06` | Verificar en pestaña Red del navegador que portada lee `#nauscopio-source-counts` sin lanzar `fetch()` hacia páginas índice. |
| `REG-14` | Erratas tipográficas visibles en UI/chips entre espejos (p. ej. `"Tarragon CAT"` vs `"Tarragona CAT"`). | `CNT-05` | Revisar texto visible en badges, chips y tarjetas de ambos espejos (`es`/`en`/`ca`/`de`) tras cada edición. |
| `REG-15` | Bloques `<style>` inline repetidos en múltiples páginas (`.aside` scrollable en 23 páginas, `.calc-card h3.seo-level-fix` en 6 páginas, `<style>` de portada `~16 KB`). | `COD-04`, `COD-06` | Verificar que los estilos compartidos residen en `report-core.min.css` o `portada.min.css` según inventario de `README.md`. |

## Casos adicionales (candidatos; no certificados como incidencias históricas)

Los siguientes casos derivan de la auditoría conversacional de V11.1. Se mantienen como pruebas propuestas hasta adjuntar fuente original, fecha, versión y evidencia reproducible. No duplican el registro histórico confirmado.

| ID | Caso | Regla | Prueba |
|---|---|---|---|
| `REG-16` | Doble visor de fotos | `COD-05`, `COD-08` | Apertura única; X/Escape; tamaño y foco restaurados; sin reaparición. |
| `REG-17` | Cierre de enlace escapado | `COD-03` | DOM y texto visible: buscar cierre literal espurio y enlaces que absorben prosa. |
| `REG-18` | Solape de texto SVG | `COD-08` | Inspeccionar títulos, leyendas y etiquetas en tamaños aplicables. |
| `REG-19` | Gráfico dinámico ilegible en oscuro | `COD-04`, `COD-08` | Alternar modos y comprobar contraste y texto. |
| `REG-20` | Diferencia de peso ES/EN injustificada | `COD-06`, `CNT-05` | Comparar bytes y secciones, SVG, CSS y JS; justificar diferencias. |
| `REG-21` | Colores incoherentes en indicadores | `COD-04` | Contrastar indicadores con títulos y plantilla. |
| `REG-22` | IDs SVG colisionantes | `COD-05` | Verificar IDs únicos en DOM y destinos de referencias. |
| `REG-23` | Metadatos Open Graph duplicados | `COD-05`, `COD-07` | Inspeccionar head inicial y DOM; evitar duplicados conflictivos. |
| `REG-24` | Portada directa en `/` (`Tema V9.0.96`, `2026-11-26`): *skip-link* `#main-wrapper` oculto en `/` y JSON-LD `WebSite` en XML | `COD-03`, `COD-04`, `COD-07` | Verificar en `/` y `/?m=1` (`1280×900` y `375×812`, claro/oscuro) que `a.nauscopio-skip-link` apunta a `#nauscopio-home` (`tabindex="-1"`), `JSON.parse()` valida `WebSite`, `0` overflow y `#main-wrapper` intacto en `/p/portada.html`. |
| `REG-25` | Prevención de divulgación accidental de secretos, datos privados y embargos (prueba preventiva, no incidente histórico confirmado). | `GOV-04`, `GOV-10`, `OPS-17` | Revisar localmente fuente completa sin filtrar, DOM, comentarios, metadatos, anexos, imágenes originales, archivos descargables y espejos; comprobar que no contienen datos no autorizados ni contenido embargado. Validar falsos positivos (p. ej. SHA públicos), registrar cobertura y evidencias saneadas; no publicar con comprobación esencial pendiente. Tras publicación autorizada, repetir sobre recursos efectivamente públicos. |

## Regresiones reproducidas en configuración (11-12-2026)

| ID | Fallo demostrado en la base f9673df | Criterio de aceptación |
| --- | --- | --- |
| REG-26 | Auditor HTTP devolvía 0 con NO APTO; fase esencial incompleta no distinguida. | Pruebas offline: salida 1 si defecto; 2 si esencial incompleta; 0 solo en alcance exigido sin hallazgos; conservar informe. |
| REG-27 | Hook Stop omitía test de diseño y no distinguía límite de reintentos. | Pruebas temporales con suite fallida, suite ausente, raíz anidada y límite; impedir aceptación silenciosa. |
| REG-28 | REG-25 omitía rutas absolutas Windows fuera de Users, entidades, UNC/file: y SVG UTF-16. | Fixtures ficticios detectados sin reproducir valores; conservar ejemplos públicos permitidos. No es garantía universal de privacidad. |
| REG-29 | Motor maestro no cubría todos los candidatos imagesrcset; SVG omitía CDN/ARIA; JSON-LD escalar o lista raíz con elementos escalares, y atributos duplicados. | Motor y CoS detectan los casos, sin duplicar diagnósticos; conservar pruebas históricas de profundidad. |
| REG-30 | Auditor aceptaba robots incompleto, fechas imposibles y cuerpo CDN no comprobado. | Pruebas offline de requisitos explícitos, fechas reales, tipo y huella esperados y cobertura de páginas solicitadas; no afirmar orfandad sin acceso a los índices/portadas configurados. |
| REG-31 | Conservación básica no detectaba la reducción parcial de bloques JS/style. | Con --base --strict-base, detectar reducciones de recuento; conservar comportamiento por defecto y declarar consolidaciones legítimas. No equivale a identidad literal ni funcional. |

## Regresiones reproducidas en informes estadísticos (16-12-2026)

En una tabla con comunidades y provincias, seleccionar por el código numérico puede asignar el empleo de una provincia a una comunidad distinta.

| ID | Incidencia documentada | Regla asociada | Control de regresión / criterio de aceptación |
| :--- | :--- | :--- | :--- |
| `REG-32` | Colisión de códigos territoriales en tablas estadísticas que mezclan distintos niveles administrativos (p. ej. `10 COMUNITAT VALENCIANA` frente a `10 Cáceres` en la tabla INE `82000`). | `CNT-02`, `CNT-03` | Identificar cada unidad territorial mediante **código y denominación completa** (y nivel administrativo cuando exista), nunca por prefijo numérico ni coincidencia parcial. |
| `REG-33` | Filas duplicadas o claves ambiguas en descargas oficiales pasan desapercibidas al importar y sobrescriben o desplazan series completas. | `CNT-02`, `CNT-03` | Ejecutar **detección de duplicados** por clave territorial + periodo + variable antes de importar o agregar datos, bloqueando el proceso ante cualquier clave repetida o ambigua. |
| `REG-34` | Errores de escala o de asignación territorial no saltan en comprobaciones aisladas de una sola serie. | `CNT-02`, `CNT-03`, `GOV-05` | Añadir **comprobaciones de coherencia física y económica** entre series relacionadas (p. ej. horas anuales por ocupado en rango plausible, suma de provincias frente a comunidad autónoma o totales nacionales frente a suma de componentes) y conservar la verificación en el libro de cálculo (`.xlsx`). |

**Prueba reproducible de REG-32 a REG-34.** [Comprobador de series del INE](../tools/check_ine_series.py) · [Uso y límites](../tools/README.md#series-territoriales-del-ine) · [Pruebas sin red](../tools/test_check_ine_series.py).

Contrastar la exportación con los originales [82000](https://www.ine.es/jaxiT3/Tabla.htm?t=82000) y [82002](https://www.ine.es/jaxiT3/Tabla.htm?t=82002) de la misma edición. Si se usa la propia extracción para validar la hoja de cálculo, un error de selección puede pasar ambos controles. Invertir el orden de las filas debe conservar los resultados. Repetir una clave debe bloquear la carga incluso si el valor es idéntico.

## REG-35 · Imagen social de los informes (16-12-2026)

**Reglas asociadas.** `COD-03`, `COD-07C` y `COD-08`. Una copia de chat puede medir 1024 × 576 px aunque el original mida 1600 × 900 px. Ambas imágenes tienen formato 16:9.

1. Antes de publicar, abrir el archivo final o extraerlo del ZIP. Comprobar **1600 × 900 px exactos**. Si se entregan ambas copias, verificar que coinciden. Al probar un generador, cotejar la URL y las dimensiones del mismo recurso en el HTML exportado y el JSON-LD cuando aparezca en ellos.
2. Tras la publicación autorizada, revisar las etiquetas `og:image` y `twitter:image` de la página servida. Descargar y medir los recursos a los que apuntan. Si se declara el tamaño en Open Graph, comprobar también `og:image:width` y `og:image:height`. Registrar por separado la prueba local y la pública.
3. Consultar las dimensiones en las propiedades del archivo o con un decodificador de imágenes. El tamaño mostrado por el navegador es orientativo. En una imagen social nueva o sustituida, aceptar solo 1600 × 900 px. Rechazar, por ejemplo, 1200 × 675 y 1024 × 576 px. Quedan fuera el logotipo genérico, las miniaturas y las imágenes antiguas que se conservan.

**Prueba local opcional con Python y Pillow.** Sustituir `imagen.png` por la ruta del archivo. Si se decodifica correctamente, el comando muestra el ancho y la altura y devuelve 0 si coinciden o 1 si difieren. Si el archivo es ilegible o falta Pillow, queda pendiente comprobarlo por otro medio.

```sh
python -B -c "import sys; from PIL import Image; im = Image.open(sys.argv[1]); im.load(); print(im.size); sys.exit(int(im.size != (1600, 900)))" "imagen.png"
```

## REG-36 · Caracteres de Blogger en scripts

Aplicar COD-08 y TRA-05. Las pruebas sintéticas de tools/test_blogger.py cubren dos idiomas, escapes conservados, texto vulnerable y entidades transformadas. La exportación real, el DOM SVG y el HTML publicado requieren comprobaciones independientes.

## REG-37 · Cantidades en HTML sin cuerpo explícito

Con `--pair-numbers`, comparar `<html lang="es"><span>10 W</span></html>` con `<html lang="en"><span>90 W</span></html>`. Debe devolver 1 con el aviso de cifras y unidades. Con 10 W en ambos casos debe devolver 0. La comparación básica no exige paridad numérica. El texto de títulos del documento, plantillas, estilos y scripts queda fuera del recuento de texto suelto. Las pruebas `DocumentPairTests` del [validador](../tools/test_validate_local.py) cubren también el modo estricto.

## REG-38 · Orden de las cantidades cuando solo un idioma declara `<body>`

Comparar `<html lang="es"><body><span>10 W</span><p>7 W</p></body></html>` con `<html lang="en"><span>10 W</span><p>7 W</p></html>` y repetir con `<body>` solo en inglés. Con `--pair-numbers`, ambos pares deben devolver 0. Si se cambia una cantidad, su unidad o el orden de los valores, deben devolver 1 con el aviso de cifras y unidades. El modo estricto debe conservar además la comparación de fórmulas. Las cantidades del título de un SVG cuentan aunque se omita el cuerpo. El título del documento queda fuera. Véanse las pruebas `test_optional_body_*` del [validador](../tools/test_validate_local.py).

## REG-39 · Potencias, monedas con signo, orden y precisión en parejas ES/EN

Usar `DocumentPairTests.page` de [test_validate_local.py](../tools/test_validate_local.py) con cada par en ambos órdenes. En párrafos, `10<sup>−3</sup>` frente a `10<sup>+3</sup>`, `10 m<sup>2</sup>` frente a `10 m<sup>3</sup>`, `€−10` frente a `$−10` y `1,001` frente a `1.002` deben dar salida 1 con el diagnóstico `TRA-05: cifras/unidades` en los modos `--pair-numbers` y `--strict-pair`. También debe detectarse el desplazamiento de `10 W` desde antes hasta después de `<p>5 W</p>` dentro de un `div`. La comparación básica debe seguir dando 0 en estos ejemplos.

Comprobar salida 0 para `10<sup>&minus;<b>3</b></sup>` y `10⁻³`, `10 km<sup>2</sup>` y `10 km²`, `−10 €` y `€-10`, `1,001` y `1.0010`. La prueba de precisión debe fallar si se trunca la fracción a dos cifras. Se admite espacio entre signo y cifra en `€− 10`. No se convierten unidades ni se evalúan expresiones.

Con `10<sup><a href="#n">2</a></sup> W` y destino `#n` existente, intercambiar el anidamiento de `a` y `sup` debe dar 0. Cambiar solo el 2 a 3, suprimir W o cambiar W a V debe dar 1 en ambos modos numéricos. Repetir con la llamada tras W y con millones de euros frente a euros. Si cambia únicamente el destino entre dos anclas existentes, se exige el aviso de enlace interno en modo estricto. Comprobar también el orden con párrafos dentro de listas, celdas, cabeceras y pies.

El comparador separa las cifras de una llamada marcada del texto que contiene la medida. Reconoce enlaces dentro de `sup`, superíndices al comienzo de un enlace interno y marcas explícitas como `role="doc-noteref"`. Si el enlace ya contiene la medida, conserva su potencia. Un entero sin marca de nota en `sup` contiguo a una cifra o unidad reconocida se interpreta como exponente. Las notas ambiguas requieren revisión humana.

En `10 W<sup><a href="#n">2</a></sup> y 20 W`, trasladar la llamada a la segunda medida debe producir un aviso de cifras en ambos modos opcionales, aunque se conserven el número y el destino. Una llamada entre la cifra y su unidad o escala sigue asociada a esa medida. En `P = <span class="formula">V</span> × I`, cambiar solo × por / debe producir un aviso de fórmula exclusivamente en modo estricto. Repetir en ambos sentidos y comprobar que la comparación básica no informa de estos dos cambios.

En epígrafes con sangría y llamadas enlazadas, comparar `3.10. T` consigo mismo y con `3.1. T` en ambos sentidos. Solo el segundo par debe avisar en los dos modos opcionales. Conservar las llamadas al recortar espacios exteriores y al reconocer el epígrafe. Como control, en un párrafo ordinario `3,10 W` y `3.1 W` representan la misma cantidad.

Dentro de `div.formula`, un salto con sangría entre `<p>10 W</p><p>20 W</p>` debe dar 0. En `<p>10 W</p>20 W`, cambiar 20 por 30 debe avisar de cifras en ambos modos opcionales y de fórmula en estricto. Contar una sola vez cada medida en orden de lectura, conservar las unidades en línea y comprobar en estricto los operadores y la estructura de los párrafos.

En una fórmula con otra fórmula en línea, probar `10 V<span class="formula">−3 V</span>` frente a +3 V y `2x<span class="formula">10 W</span>` frente a 20 W. En ambos sentidos deben avisar los dos modos opcionales. Repetir con el primer término marcado y con dos hermanos. Un espacio entre los términos debe ser inocuo. Conservar unidades, exponentes y separadores decimales repartidos entre nodos.

Repetir la prueba de la unidad con `10<sup class="badge"><a href="#n">2</a></sup> W`. Probar también la clase `badge` en el enlace que envuelve `sup` y en un `span` que rodea la llamada. En ambos sentidos, cambiar W por V, millones de euros por euros o euros por dólares debe dar 1 en los dos modos opcionales. Aplicar el estilo sin modificar la nota, la cifra o la unidad debe dar 0. Comprobar además llamadas anidadas y llamadas junto a una versión visible.

En «En 2025¹, 10 €²» la primera nota corresponde al año y la segunda al importe. Con llamadas numéricas enlazadas, «€10¹ in 2025²» debe dar 1 en ambos modos opcionales. «€10² in 2025¹» debe dar 0 en `--pair-numbers`. En `--strict-pair` el cambio de orden de los destinos internos puede generar un aviso de enlaces independiente, sin avisar de cifras. Con varias llamadas consecutivas deben conservarse tanto la cantidad a la que acompañan como el orden entre ellas.

También debe contarse una sola vez cada medida en `10 W<span class="badge"><span class="formula">5 W</span></span>`. Al anidar dos insignias que contienen medidas adyacentes, modificar la segunda debe producir un aviso. En `10 m<sup>2<sup role="doc-noteref">1</sup></sup>` deben distinguirse tanto los cambios del exponente como los del número de nota. En modo estricto, comprobar también el cambio de × a / en `P = V × I` si la insignia envuelve la fórmula inicial `P`, con y sin una llamada de nota.
