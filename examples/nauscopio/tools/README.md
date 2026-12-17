# Herramientas comunes de Nauscopio — edición pública

## Cambios del 12 de diciembre de 2026

El auditor compara esquema, servidor y puerto efectivo antes de contrastar las páginas del catálogo. La comprobación de entorno se ejecuta en test_stop_check.py. La pareja de prueba debe conservar las variables vacías de procesos posteriores. El auditor, el validador y el cierre mantienen sus códigos de salida.

Python 3.10+; Node.js para sintaxis de JavaScript y las pruebas que lo requieren. Ejecutar desde la raíz de este proyecto de ejemplo (`examples/nauscopio/`). Los programas no publican ni modifican los candidatos.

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

```bash
python -B tools/validate_local.py informe.html --check-js
python -B tools/validate_local.py informe-es.html --pair informe-en.html --base base-es.html --check-js
python -B -m unittest -v tools/test_validate_local.py tools/test_audit_nauscopio.py tools/test_stop_check.py tools/test_check_config_sync.py
```

Usar rutas reales en los ejemplos. Comprueba HTML/XML/SVG, anclas, metadatos, reglas de privacidad y sintaxis según el alcance. `--pair` y `--base` no sustituyen la comprobación científica/semántica ni el navegador. Salidas: 0 sin hallazgos; 1 hallazgos; 2 prueba incompleta según diagnóstico. No dar por ejecutado el JavaScript del candidato. Las comprobaciones de privacidad incluyen entidades HTML/XML, codificaciones XML admitidas, rutas Windows fuera de Users, UNC y file:; no garantizan la ausencia universal de datos privados. En XML se comprueba la primera línea decodificada: esto no acredita que Blogger acepte esa codificación. Para conservación sin consolidación de bloques, añadir --strict-base a --base: exige que no disminuya su número, sin acreditar identidad literal ni equivalencia funcional.

## Auditor HTTP/HTML/SEO

```bash
python -B tools/audit_nauscopio.py --limit 5
python -B tools/audit_nauscopio.py --out tools/informe-auditoria.md
python -B tools/audit_nauscopio.py --verify-sha 363a1c8452e057bc29d7b0c9ec3c0c9426424ca4 --verify-asset report-core.min.css --verify-digest v7.9/report-core.min.css=1e24b40995661ff9d61a22a75f2e7ee78160137e593cbc74b733b08b935d64ef
```

Las órdenes de auditoría acceden al sitio público; no confundir resultados actuales con el inventario histórico ni inferir la indexación a partir de HTTP 200. La opción `--browser` requiere Playwright y Chromium ya instalados y autorizados; [requirements.txt](requirements.txt) identifica la dependencia opcional. Los tests del auditor son sin red. Salidas: 0 sin defectos en los controles exigidos; 1 defectos; 2 comprobación esencial incompleta. Si hay defectos y pruebas incompletas, prevalece 1. La fase de navegador omitida es opcional; al solicitarla, pasa a ser esencial. El dictamen y la salida no acreditan las fases no ejecutadas. En una auditoría completa, el control de páginas huérfanas exige acceso HTTP 200 a todos los índices y portadas configurados; si faltan, se registra comprobación esencial incompleta. El control de CDN exige los bytes y tipo esperados, no solo HTTP 200: aporta SHA-256 por ruta relativa mediante --verify-digest y delimita las páginas requeridas con --verify-page URL (repetible). Sin una huella esperada, la comprobación de integridad queda incompleta. No ejecutar contra terceros sin alcance autorizado.

## Verificador de diseño

Consultar el [inventario y las cuatro descargas](../README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan). Las hojas CSS/JS no están incluidas en el repositorio. Con las fuentes presentes, ejecutar `python -B tools/check_design_tokens.py` y `python -B -m unittest -v tools/test_check_design_tokens.py`. El verificador revisa declaraciones seleccionadas, referencias YAML y huellas, no toda la cascada ni el DOM. Sin activos, el control queda incompleto. El código de prueba no instala dependencias ni descarga archivos.

## Ejemplo MCP opcional

[mcp-assets-readonly.example.json](mcp-assets-readonly.example.json) es una plantilla con ruta ficticia para un cliente compatible con el transporte local. Versión fijada 2.4.3 (registro npm, 11-12-2026). No instalar paquetes ni habilitar herramientas sin autorización. Esta plantilla no modifica la configuración operativa; probar lectura, ausencia de herramientas de escritura y confinamiento en una raíz ficticia antes de activar. Verifica los flags y los permisos efectivos antes de usarla; una instrucción de solo lectura no garantiza aislamiento técnico.

La [skill de release](../.agents/skills/nauscopio-release/SKILL.md) y [REG](../docs/regresiones.md) definen cuándo son necesarias las pruebas adicionales. Nunca publicar por el mero resultado de un validador.

## Sincronización de configuraciones

Desde esta raíz, python -B tools/check_config_sync.py comprueba que el portable R3 reproduce los cinco módulos; añadir --mirror RUTA_COS para cotejar los 19 archivos compartidos y el portable R5. Añadir --public RUTA_REPO para validar el inventario del README y sus enlaces relativos, y la paridad de portables en la edición pública. No escribe, publica ni regenera archivos. Las diferencias específicas de plataforma quedan fuera del cotejo byte a byte; los manifiestos históricos no se rebaselinan.
El hook Stop incorpora las baterías de diseño, sincronización y sus propias regresiones cuando procede. Una parada por límite, ausencia de herramientas o error no acredita aceptación. El código de prueba opera sobre temporales.
