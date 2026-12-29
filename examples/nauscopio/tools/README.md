# Herramientas comunes de Nauscopio — edición pública

## Herramientas de V11.2.4

El núcleo comprueba series del INE, la integridad de la configuración, los scripts de Blogger y la conservación del contenido al comparar ediciones. Los ejemplos de validación funcionan sin red. El auditor HTTP es independiente.

Ejecuta los comandos desde `examples/nauscopio/`. La batería local usa Python 3.11 o posterior, Node.js y Git. Al ejecutarla desde un ZIP necesitarás Git para las pruebas que crean repositorios temporales. Las comprobaciones del índice real requieren un clon.

## Series territoriales del INE

[`check_ine_series.py`](check_ine_series.py) aplica [REG-32 a REG-34](../docs/regresiones.md) al empleo y las horas de la Contabilidad Regional de España. Usa solo la biblioteca estándar de Python. Lee ficheros locales y devuelve un código de salida. No modifica datos ni requiere conexión.

Guardar los CSV españoles del INE con separador de punto y coma y codificación UTF-8. Usar [82000, personas ocupadas](https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/82000.csv) y [82002, horas trabajadas](https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/82002.csv) de la misma revisión. Ambas magnitudes se expresan en miles. Desde la raíz del proyecto, con los ficheros en el directorio actual, ejecutar

```powershell
python -B tools/check_ine_series.py --empleo 82000.csv --horas 82002.csv --serie Contabilidad-regional-2000-2025.csv
python -B -m unittest -v tools/test_check_ine_series.py
```

- **Antes de importar**, se puede omitir `--serie` para comprobar los dos originales. **Antes de entregar**, incluir el CSV del informe para detectar errores introducidos al extraer o transformar los datos. El CSV debe contener las columnas `Territorio`, `Año`, `Ocupación miles de personas` y `Horas en miles`. El programa no inspecciona el HTML ni el Excel. Verificar por separado la procedencia y la revisión de las descargas.
- **Alcance predeterminado.** De 2000 a 2025, España, Cataluña, C. Valenciana, Madrid y País Vasco. Para acotarlo o ampliarlo, usar por ejemplo `--desde 2023 --hasta 2025 --territorio "10 Comunitat Valenciana"`. Repetir `--territorio` sustituye la selección predeterminada. Se exige el rótulo completo de la comunidad, con código y acentos. Se normalizan espacios, mayúsculas y composición Unicode. En la exportación, los cinco nombres breves anteriores y sus rótulos completos se reducen a la misma clave antes de buscar duplicados. Fuera de esos cinco territorios, usar también allí el rótulo del INE.
- **Integridad y cobertura.** El lector comprueba esquema, formato, cifras ausentes y claves repetidas en todo el archivo antes de usar las series. La cobertura, los límites físicos y las comparaciones se aplican al territorio y los años solicitados. Nunca se sustituye una comunidad ausente por una provincia con el mismo código. Para Cataluña, Comunidad Valenciana y País Vasco se contrasta el empleo agregado con la suma de sus provincias. Se admite un máximo de 0,05 miles por cada sumando y por el total, debido al redondeo a una décima de millar.
- **Horas por ocupado.** El cociente se calcula en los originales y en la exportación. De 500 a 3.000 horas anuales es un intervalo de revisión elegido para este control, sin carácter oficial. Puede ajustarse con `--min-horas` y `--max-horas`. Siempre se rechazan datos no positivos y cocientes superiores a las horas del año, incluidos los bisiestos.
- **Salidas.** `0` indica que se ha comprobado el alcance solicitado sin incidencias. `1` señala datos inválidos, discrepancias o alertas que requieren revisión. `2` señala una comprobación incompleta o una invocación incorrecta. Detener la importación o la entrega con cualquier salida distinta de cero y revisar la causa. Conservar periodo, versión y huella de cada fuente junto al informe.

## Validador estático y pruebas

Con `--pair`, añade `--pair-numbers` para comparar cantidades y unidades, o `--strict-pair` para revisar también la estructura, las versiones y las referencias. La [guía de paridad documental](../docs/paridad-documental.md) detalla ejemplos y límites. Estas opciones son voluntarias.

```bash
python -B tools/validate_local.py informe.html --check-js
python -B tools/validate_local.py informe-es.html --pair informe-en.html --base base-es.html --check-js
python -B -m unittest -b tools/test_validate_local.py tools/test_blogger.py tools/test_audit_nauscopio.py tools/test_check_ine_series.py tools/test_stop_check.py tools/test_check_config_sync.py
```

Usar rutas reales en los ejemplos. Comprueba HTML/XML/SVG, anclas, metadatos, reglas de privacidad y sintaxis según el alcance. `--pair` y `--base` no sustituyen la comprobación científica/semántica ni el navegador. Salidas: 0 sin hallazgos; 1 hallazgos; 2 prueba incompleta según diagnóstico. No dar por ejecutado el JavaScript del candidato. Las comprobaciones de privacidad incluyen entidades HTML/XML, codificaciones XML admitidas, rutas Windows fuera de Users, UNC y file:; no garantizan la ausencia universal de datos privados. En XML se comprueba la primera línea decodificada: esto no acredita que Blogger acepte esa codificación. Para conservación sin consolidación de bloques, añadir --strict-base a --base: exige que no disminuya su número, sin acreditar identidad literal ni equivalencia funcional.

## REG-36 en HTML

El validador envía a Node por entrada estándar los bloques JS internos que contienen uno de los símbolos, una entidad buscada o una barra inversa. Se abre un proceso de REG-36 por documento que requiera este análisis. Acorn analiza cada bloque por separado según su tipo, script clásico o módulo. El analizador devuelve códigos de estado. No ejecuta el código examinado, resuelve importaciones ni descarga scripts externos. La opción `--check-js` mantiene la comprobación adicional de sintaxis en Node para todos los bloques JS internos.

Para comparar una edición con su base, `--base` reutiliza los metadatos obtenidos al validar el HTML principal. Esto también se aplica con `--pair` y `--strict-base`. Si el HTML principal es ilegible, el validador indica que el cotejo quedó incompleto. Si la base apunta al propio archivo, conserva el error de ruta incluso cuando falla la lectura. La comprobación de sintaxis con `--check-js` es independiente de REG-36.

Si interesa la sintaxis o los avisos de la edición anterior, validarla también como archivo principal con `--check-js`. Usarla como `--base` no cubre por sí sola esas dos comprobaciones.

- **Error** si una cadena o un fragmento fijo de una plantilla ordinaria contiene € o ’ sin proteger, una entidad vulnerable o un escape que queda literal tras interpretar la cadena. Los escapes correctos `\u20AC` y `\u2019` se aceptan. El JSON-LD continúa analizándose en Python.
- **Aviso** si la coincidencia solo afecta a un comentario, una expresión regular o el texto de una plantilla etiquetada. Las expresiones internas de una plantilla se inspeccionan por separado. Un error confirmado en el mismo bloque tiene prioridad.
- **SIN ACCESO** si el bloque relevante no se puede analizar, falta Node o falla la comprobación del analizador. La salida es 2 salvo que exista además un defecto demostrado, que da 1. Los avisos solos dan 0.

Los diagnósticos señalan la línea inicial del bloque. El análisis estático no calcula concatenaciones ni ejecuta funciones de plantilla. Confirmar los valores mostrados, las descripciones SVG y el JSON-LD tras exportar según COD-08. Las pruebas que ejecutan JS usan únicamente ejemplos sintéticos propios.

### Analizador incluido

Se incluye [Acorn 8.19.2](https://www.npmjs.com/package/acorn/v/8.19.2) para uso local en `tools/reg36.mjs`, con su [licencia MIT](vendor/acorn-8.19.2/LICENSE). No se instala con npm ni se incorpora a los activos de Blogger. Conservar estos archivos junto a `validate_local.py`. El selector Stop incluye los cambios aislados del analizador y de su copia de Acorn.

- [Paquete de origen](https://registry.npmjs.org/acorn/-/acorn-8.19.2.tgz) con integridad `sha512-UlXz1bm+5jr58+6wbIbp2doUeFW8j+aQzLQjdP5o3jymYJ4GzQcYgqEKrMXG+4GSaQ3UB6pF6TmtxQwLmLq6gA==`.
- `package/dist/acorn.mjs` se copia sin cambios en `tools/vendor/acorn-8.19.2/acorn.mjs`. Antes de invocar Node se comprueba su SHA-256 `7ae995d30aa3613cc5a97642bd65b6fe9416aca8c1f4d2f66bd73b1376360040`.
- `package/LICENSE` se conserva en el mismo directorio. La prueba de distribución verifica su SHA-256 `76a876cf886ff9be2a8b5e2e86514fed06223c8c9f0c1e9ee9606e93841e00b7`.

Para repetir las comprobaciones dirigidas desde la raíz del proyecto, ejecutar `python -B -m unittest tools.test_blogger tools.test_validate_local tools.test_check_config_sync tools.test_stop_check`. Las combinaciones de casos se agrupan en métodos de unittest. No se suman al número de pruebas de la batería.

## Auditor HTTP/HTML/SEO

```bash
python -B tools/audit_nauscopio.py --limit 5
python -B tools/audit_nauscopio.py --out tools/informe-auditoria.md
python -B tools/audit_nauscopio.py --verify-sha 363a1c8452e057bc29d7b0c9ec3c0c9426424ca4 --verify-asset report-core.min.css --verify-digest v7.9/report-core.min.css=1e24b40995661ff9d61a22a75f2e7ee78160137e593cbc74b733b08b935d64ef
```

Las órdenes de auditoría acceden al sitio público; no confundir resultados actuales con el inventario histórico ni inferir la indexación a partir de HTTP 200. Para `--browser` se requiere Microsoft Edge estable y un entorno virtual con las versiones de Playwright y greenlet fijadas en [requirements.txt](requirements.txt). El auditor solicita `channel="msedge"` y `chromium_sandbox=True`. Verifica los módulos y el navegador antes de usarlo. La auditoría básica no necesita estos paquetes. Los tests del auditor son sin red. Salidas: 0 sin defectos en los controles exigidos; 1 defectos; 2 comprobación esencial incompleta. Si hay defectos y pruebas incompletas, prevalece 1. La fase de navegador omitida es opcional; al solicitarla, pasa a ser esencial. El dictamen y la salida no acreditan las fases no ejecutadas. En una auditoría completa, el control de páginas huérfanas exige acceso HTTP 200 a todos los índices y portadas configurados; si faltan, se registra comprobación esencial incompleta. El control de CDN exige los bytes y tipo esperados, no solo HTTP 200: aporta SHA-256 por ruta relativa mediante --verify-digest y delimita las páginas requeridas con --verify-page URL (repetible). Sin una huella esperada, la comprobación de integridad queda incompleta. No ejecutar contra terceros sin alcance autorizado.

## Verificador de diseño

Consultar el [inventario y las cuatro descargas](../README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan). Las hojas CSS/JS no están incluidas en el repositorio. Con las fuentes presentes, ejecutar `python -B tools/check_design_tokens.py` y `python -B -m unittest -v tools/test_check_design_tokens.py`. El verificador revisa declaraciones seleccionadas, referencias YAML y huellas, no toda la cascada ni el DOM. Sin activos, el control queda incompleto. El código de prueba no instala dependencias ni descarga archivos.

## Ejemplo MCP opcional

[mcp-assets-readonly.example.json](mcp-assets-readonly.example.json) es una plantilla con ruta ficticia para un cliente compatible con el transporte local. La [versión 2.6.0](https://github.com/modelcontextprotocol/servers/tree/aeb33c4a7f9761f1428760579209344cbb7cb997/src/filesystem) requiere Node.js 24 o posterior, igual que la 2.4.3. Incluye la [corrección del coste de lectura parcial](https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-rppc-7pwm-qf4p). Según el [registro de cambios](https://github.com/modelcontextprotocol/servers/blob/aeb33c4a7f9761f1428760579209344cbb7cb997/src/filesystem/CHANGELOG.md), `read_text_file` rechaza archivos de más de 4 MiB sin `head` ni `tail`. `read_multiple_files` limita el conjunto a 4 MiB por llamada y señala los archivos que no caben. Ambos rechazan archivos identificados como binarios.

No instalar paquetes ni habilitar herramientas sin autorización. Esta plantilla no modifica la configuración operativa; probar lectura, ausencia de herramientas de escritura y confinamiento en una raíz ficticia antes de activar. Verifica los flags y los permisos efectivos antes de usarla; una instrucción de solo lectura no garantiza aislamiento técnico.

La [skill de release](../.agents/skills/nauscopio-release/SKILL.md) y [REG](../docs/regresiones.md) definen cuándo son necesarias las pruebas adicionales. Nunca publicar por el mero resultado de un validador.

## Sincronización de configuraciones

Desde `examples/nauscopio/` se puede comparar el portable con el cuerpo completo de los cinco módulos sin conexión ni acceso a Git.

```bash
python -I -B tools/check_config_sync.py
```

En un clon de la distribución, ejecuta también estos controles.

```bash
python -I -B tools/check_config_sync.py --integrity
python -I -B tools/check_config_sync.py --index --public ../..
```

- `--integrity` comprueba la entrada, las versiones y el seguimiento de las dependencias en Git.
- `--index` añade la comparación del contenido de la selección técnica con el índice, incluida la normalización de finales de línea de Git. No modifica el índice.
- `--public` contrasta el inventario del README con los archivos del repositorio y comprueba los destinos locales de la documentación. Exige que R3 y R5 sean idénticos y que el R3 coincida con el maestro. Para comparar con otro maestro, indica su raíz mediante `--master RUTA`.
- `--public` también detecta entradas `AGENTS.md`, `AGENTS.override.md` y `SKILL.md` sin contenido aparte de separadores, cabecera de skill, títulos con `#`, comentarios HTML o ejemplos cercados. Reconoce también títulos y cercas con prefijos de lista o cita. Es un control de estructura y no interpreta todo Markdown. En las plantillas MCP comprueba que haya algún servidor con comando o URL y que cada entrada declare uno de ellos. En el ejemplo de activos, si aparece el paquete `@modelcontextprotocol/server-filesystem` en los argumentos, busca `--read-only` y `--confine-roots` después del paquete y antes del delimitador `--`. Omite los valores de `--read-only-dir` y `--transport`. Este control parcial no interpreta el lanzador ni valida las rutas. Comprueba por separado la utilidad de las instrucciones, los servidores ofrecidos y los permisos efectivos.
- Al combinar `--public --index`, también se cotejan con el índice de la distribución los archivos de las carpetas `skills/`, las entradas `AGENTS.md` y `AGENTS.override.md` y las dos plantillas MCP del inventario. La coincidencia de contenido no demuestra que funcionen ni que se hayan activado.
- `--mirror` se utiliza entre dos instalaciones ensambladas con los archivos comunes y el R5. La carpeta `profiles/chat-on-steroids/` contiene únicamente el adaptador y los recursos propios del perfil.
- El modo `--candidate` se reserva para el taller de mantenimiento. El control de Git de esta distribución utiliza `AGENTS.md`.

El selector Stop incluye pruebas de diseño, sincronización y regresiones según los archivos afectados. Las pruebas unitarias utilizan repositorios temporales. Su resultado no acredita que el cliente tenga activo el selector.

Stop concede 60 000 ms al proceso de `unittest` para todas las baterías seleccionadas juntas. El descriptor `.agents/hooks.json` declara 60 s para el selector completo. Si el anfitrión aplica ese plazo, puede interrumpir las pruebas antes de que agoten su tiempo. Primero se ejecutan dos consultas Git (hasta 5 s cada una). Tras las pruebas pueden ejecutarse los controles de diseño y configuración y la comprobación de sintaxis de cada archivo JavaScript afectado (hasta 8 s por proceso). La invocación manual del selector con Node no aplica el plazo del descriptor.
