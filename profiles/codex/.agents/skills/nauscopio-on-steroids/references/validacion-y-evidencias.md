# Validación y evidencias en CoS

## Validación local de candidatos

Trabajar desde la raíz de Nauscopio en CoS. Consultar [la guía de uso](../../../../tools/README.md) y comprobar las rutas y versiones de los archivos. Usar `tools/validate_local.py` para HTML, XML y SVG. Pasar varias rutas para un lote simple. Para cotejar ediciones, indicar un solo HTML principal y añadir las opciones pertinentes.

```powershell
python tools/validate_local.py docs/candidatos/Tema-Blogger-V9_0_105.xml
python tools/validate_local.py docs/candidatos/configuracion-antigravity-nauscopio-V.23.8-ES-Blogger.html --pair docs/candidatos/configuracion-antigravity-nauscopio-V.23.8-EN-Blogger.html --base docs/candidatos/configuracion-antigravity-nauscopio-V.23.7-ES-Blogger.html --check-js
python tools/validate_local.py docs/candidatos/configuracion-antigravity-nauscopio-V.23.8-EN-Blogger.html --base docs/candidatos/configuracion-antigravity-nauscopio-V.23.7-EN-Blogger.html
```

En PowerShell, consultar `$LASTEXITCODE` después de cada orden. El segundo ejemplo comprueba el JavaScript de ambos idiomas. Añadir `--check-js` al tercero si se ejecuta por separado, si cambió el archivo inglés o si quedó pendiente esa prueba.

- Usar `--pair` para cotejar identificadores, recuentos de SVG y bloques JSON-LD, fuentes de imágenes, idiomas y versiones declaradas. Revisar aparte la equivalencia de textos, cifras y gráficos según TRA-01 a TRA-06.
- Usar `--base` con una edición anterior distinta y del mismo idioma. Revisar los identificadores perdidos, la desaparición total de scripts incrustados o bloques de estilo y los cambios o pérdidas del idioma. Comparar cada idioma con su propia base. Añadir --strict-base si se exige mantener el número de bloques JavaScript/estilo; revisar cualquier consolidación legítima. El recuento no acredita identidad literal ni comportamiento equivalente.
- Usar `--check-js` para comprobar con Node.js la sintaxis del JavaScript incrustado. No se ejecuta el código del candidato ni se descargan recursos. Distinguir un error de sintaxis de la falta de Node y de un documento sin bloques aplicables.

Registrar objeto, versión, archivos de entrada, comando, origen y SHA-256 del motor, salida, diagnósticos, código de salida real y límites. Omitir rutas privadas y datos sensibles al compartir las evidencias. Mantener el resultado original al clasificar las coincidencias documentales.

| Salida | Interpretación |
| --- | --- |
| 0 | Los controles aplicables terminaron sin hallazgos. Conservar las indicaciones de `NO APLICABLE`. |
| 1 | Hay al menos un hallazgo. Registrar también las comprobaciones incompletas. |
| 2 | Comprobación incompleta o invocación incorrecta. Revisar el diagnóstico y los argumentos. |

Si el límite de anidación impide leer el JSON-LD, registrar `SIN ACCESO` para el cotejo afectado. Evitar atribuir una ausencia de idioma o versión a datos que no se pudieron leer. Si además se demuestra que falta un identificador, conservar el hallazgo y la salida 1. Tratar el JSON-LD vacío o mal formado como defecto comprobable.

La entrada local utiliza el maestro de Antigravity. Si falta en su ubicación habitual y no se indicó una raíz explícita, acepta solo las dos copias de `docs/candidatos/` que superen el cotejo de huellas. Una ruta explícita errónea en `NAUSCOPIO_MASTER` requiere corregir esa ruta. Al cambiar el motor o la integración, ejecutar `python -B -X utf8 -m unittest -b tools/test_validate_local.py` con Node.js disponible. Para tareas del maestro, consultar sus instrucciones vigentes.

## Límites y comprobaciones adicionales

El análisis estático no acredita presentación, interacción, disponibilidad HTTP, páginas huérfanas ni el estado publicado en Blogger.

Cambios de presentación/interacción: pruebas de navegador aplicables (COD-08), con criterios e imágenes o evidencias suficientes. Reutilizar ventanas y perfiles; no sustituir una comprobación visual esencial por un resumen. No aplicar umbrales de capturas, líneas o turnos tomados de otra plataforma.

## Cálculos, documentos y regresiones

Si código y documentación discrepan, registrar ambos y sus versiones; contrastarlos con los criterios de aceptación. El código existente no demuestra corrección.

Datos/MCP: CNT-03. Localizar y conservar la descarga primaria, código de serie, periodo, unidades, fecha y provisionalidad. Fórmulas visibles en `.xlsx` cuando proceda y recálculo independiente. Separar estados GOV de tipos de evidencia CNT; coincidencia entre modelos no verifica cifras.

OPS-10: comparar línea base/candidato, separar estructura y semántica, usar pruebas existentes y conservar aserciones. Cálculos independientes de la implementación: casos nominales, límites, entradas inválidas y tolerancias cuando sean aplicables. Automatizar regresiones repetibles si aporta valor; repetir solo pruebas afectadas o necesarias por independencia. Mantener exactitud, integridad, funcionalidad y accesibilidad por encima del ahorro.
