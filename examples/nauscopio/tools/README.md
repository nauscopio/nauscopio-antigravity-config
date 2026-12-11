# Herramientas comunes de Nauscopio — edición pública

Python 3.10+; Node.js para sintaxis de JavaScript y las pruebas que lo requieren. Ejecutar desde la raíz de este proyecto de ejemplo (`examples/nauscopio/`). Los programas no publican ni modifican los candidatos.

## Validador estático y pruebas

```bash
python -B tools/validate_local.py informe.html --check-js
python -B tools/validate_local.py informe-es.html --pair informe-en.html --base base-es.html --check-js
python -B -m unittest -v tools/test_validate_local.py tools/test_audit_nauscopio.py
```

Usar rutas reales en los ejemplos. Comprueba HTML/XML/SVG, anclas, metadatos, reglas de privacidad y sintaxis según el alcance. `--pair` y `--base` no sustituyen la comprobación científica/semántica ni el navegador. Salidas: 0 sin hallazgos; 1 hallazgos; 2 prueba incompleta según diagnóstico. No dar por ejecutado el JavaScript del candidato.

## Auditor HTTP/HTML/SEO

```bash
python -B tools/audit_nauscopio.py --limit 5
python -B tools/audit_nauscopio.py --out tools/informe-auditoria.md
python -B tools/audit_nauscopio.py --verify-sha 363a1c8452e057bc29d7b0c9ec3c0c9426424ca4 --verify-asset report-core.min.css
```

Las órdenes de auditoría acceden al sitio público; no confundir resultados actuales con el inventario histórico ni inferir la indexación a partir de HTTP 200. La opción `--browser` requiere Playwright y Chromium ya instalados y autorizados; [requirements.txt](requirements.txt) identifica la dependencia opcional. Los tests del auditor son sin red. No ejecutar contra terceros sin alcance autorizado.

## Verificador de diseño

Consultar el [inventario y las cuatro descargas](../README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan). Las hojas CSS/JS no están incluidas en el repositorio. Con las fuentes presentes, ejecutar `python -B tools/check_design_tokens.py` y `python -B -m unittest -v tools/test_check_design_tokens.py`. El verificador revisa declaraciones seleccionadas, referencias YAML y huellas, no toda la cascada ni el DOM. Sin activos, el control queda incompleto. El código de prueba no instala dependencias ni descarga archivos.

## Ejemplo MCP opcional

[mcp-assets-readonly.example.json](mcp-assets-readonly.example.json) es una plantilla con ruta ficticia para un cliente compatible con el transporte local. No instalar paquetes ni habilitar herramientas sin autorización. Verifica los flags y los permisos efectivos antes de usarla; una instrucción de solo lectura no garantiza aislamiento técnico.

La [skill de release](../.agents/skills/nauscopio-release/SKILL.md) y [REG](../docs/regresiones.md) definen cuándo son necesarias las pruebas adicionales. Nunca publicar por el mero resultado de un validador.
