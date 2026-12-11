# Validación local de CoS — edición pública

Python 3.10+; Node.js para las comprobaciones JavaScript y la batería completa. No hay instalación automática ni ejecución del JavaScript de un candidato. El adaptador utiliza el motor compartido de Antigravity.

## Desde el repositorio completo

Desde `profiles/chat-on-steroids/`:

```bash
python -B tools/validate_local.py ../../global/plugins/base-workflow/assets/logo.svg
python -B -m unittest -b -v tools/test_validate_local.py
```

## Desde una instalación separada

Establece `NAUSCOPIO_MASTER` en la raíz del maestro autorizado (no en su subcarpeta tools). Por ejemplo, PowerShell:

```powershell
$env:NAUSCOPIO_MASTER = 'C:/ruta/al/proyecto-maestro'
python -B tools/validate_local.py informe.html --check-js
python -B tools/validate_local.py informe-es.html --pair informe-en.html --base base-es.html --check-js
```

Sustituye los nombres de archivo de los ejemplos por los candidatos reales. El motor incluido en `examples/nauscopio/` se usa automáticamente desde el repositorio. Si se copia a otra raíz y no se indica una ruta explícita, el adaptador conserva la búsqueda de la estructura convencional Antigravity/Nauscopio y el respaldo cotejado de `docs/candidatos/`, si se dispone de él. No se distribuyen respaldos operativos en este repositorio. Una ruta explícita incorrecta da error; no se sustituye silenciosamente. El motor y sus pruebas se cargan desde archivos Python, así que deben proceder de una fuente de confianza.

| Opción | Cobertura |
| --- | --- |
| Sin opciones | Controles estáticos HTML, XML y SVG del motor maestro, más controles CoS aplicables. |
| --check-js | Sintaxis de bloques JavaScript embebidos con Node.js; no ejecuta el código del candidato. |
| --pair | Cotejo de IDs, SVG, metadatos/idiomas y versiones declaradas, imágenes; no acredita equivalencia semántica. |
| --base | Conservación de identificadores, idioma y ausencia de pérdida total de bloques JS/style respecto a una edición anterior del mismo idioma. |
| --strict-base | Con --base, exigir también no reducir el número de bloques JS/style. No equivale a identidad literal. |

Salidas: 0 sin hallazgos aplicables; 1 hallazgos (incluso si hay pruebas incompletas); 2 comprobación incompleta o invocación incorrecta. El adaptador informa del origen y SHA-256 del motor. El JSON-LD ilegible por profundidad no equivale a metadatos ausentes. Los controles estáticos no acreditan renderizado, interacción, exactitud científica, accesibilidad completa ni producción. No debilitar aserciones; registrar evidencias y repetir las pruebas afectadas al cambiar de motor. Ver también [validación y evidencias](../.agents/skills/nauscopio-on-steroids/references/validacion-y-evidencias.md) y [motor maestro](../../../examples/nauscopio/tools/README.md).

La variante pública conserva su resolución de la ruta del motor compartido en el repositorio y su prueba específica; el adaptador común mantiene la compatibilidad con motores históricos. Las huellas de respaldo del código corresponden a revisiones públicas del motor, no a datos privados.

## Motor común actualizado

La edición candidata incorpora en el maestro la comprobación completa de imagesrcset y las referencias SVG, rutas privadas decodificadas (incluidas UNC/file:) y raíces JSON-LD incorrectas. El adaptador detecta esta capacidad del motor para evitar repetir avisos; conserva las ramas históricas para motores anteriores. --base mantiene el control básico. --strict-base (junto con --base) detecta además reducciones del número de bloques JS/style; no acredita identidad de sus contenidos y puede señalar consolidaciones legítimas. La comprobación de privacidad tampoco sustituye REG-25 integral.
