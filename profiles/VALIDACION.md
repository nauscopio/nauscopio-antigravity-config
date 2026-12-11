# Comprobaciones de la edición pública · 11-12-2026

Alcance: documentación y código de configuración distribuidos en este repositorio. No se incluyen originales operativos, credenciales, memorias, registros de cuenta, borradores ni historiales privados. Las copias de los perfiles generalizan rutas locales, ejemplos y observaciones de disponibilidad; los nombres de modelos son preferencias orientativas. La única identidad y dirección de contacto conservadas en GOV/CNT son las editoriales públicas. Los ejemplos de rutas de los tests y de las plantillas son ficticios.

## Pruebas ejecutadas

| Comprobación | Resultado |
| --- | --- |
| Motor compartido + auditor, pruebas sin red | 38/38 |
| Adaptador CoS, incluida batería del maestro y prueba de selección de raíz | 60/60 |
| Diseño, con los cuatro activos externos presentes en copia temporal | 21/21; 0 discrepancias y 0 incompletos |
| SVG de ejemplo con ambos validadores | salida 0 |
| Sintaxis del hook Stop (Node.js) | salida 0 |
| Portables R3/R5 y cuerpos de los cinco módulos | coincidencia íntegra |
| Cuatro fuentes de DESIGN.md | HTTP 200 y SHA-256 esperado |

Python 3.12.16; Node.js v26.15.0 en la ejecución de estas pruebas. Las baterías comparten pruebas del motor: no sumar como casos únicos. Las pruebas deliberadamente negativas verifican diagnósticos y códigos de salida.

## Reproducción

- En examples/nauscopio: ejecutar python -B -m unittest -v tools/test_validate_local.py tools/test_audit_nauscopio.py.
- En profiles/chat-on-steroids: ejecutar python -B -m unittest -b -v tools/test_validate_local.py. La variable NAUSCOPIO_MASTER no es necesaria en el checkout completo.
- En una copia del ejemplo con [activos descargados](../examples/nauscopio/README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan): ejecutar python -B tools/check_design_tokens.py y python -B -m unittest -v tools/test_check_design_tokens.py.

GOV-10/REG-25: se revisó el contenido completo de los archivos nuevos o modificados, incluidos comentarios, código y configuración de ejemplo, y se cotejaron coincidencias de patrones sensibles. Una búsqueda de patrones no demuestra ausencia universal de secretos; no se publican registros privados de esa revisión. Los activos externos se conservan en su repositorio de origen.

Estas comprobaciones no acreditan carga automática de skills, conformidad WCAG completa, rendimiento, disponibilidad efectiva de una cuenta ni el estado de Blogger publicado. No se ha instalado software ni cambiado permisos o configuraciones globales.
