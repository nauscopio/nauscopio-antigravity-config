# Nauscopio — recursos comunes del proyecto

**V11.2.4 · 23 de diciembre de 2026.** [AGENTS.md](AGENTS.md) es la entrada de Antigravity. Elige el [perfil de tu plataforma](../../profiles/README.md) si utilizas ChatGPT, Chat On Steroids o T3. Este ejemplo conserva la estructura del núcleo. Los registros de trabajo y los archivos `CHANGELOG.md` y `HANDOFF.md` corresponden a cada instalación.

## Normativa, skills y herramientas

- [GOV](.agents/rules/nauscopio-debug-mirrors.md), [COD](.agents/rules/nauscopio-audit-code.md), [CNT](.agents/rules/nauscopio-audit-content.md), [TRA](.agents/rules/nauscopio-translation.md), [OPS](.agents/rules/nauscopio-agent-orchestration.md). GOV/COD/CNT V11.2.4, TRA V1.0.2, OPS V1.8. Fuente normativa compartida; consulta los módulos completos aplicables.
- [Portable R3](NAUSCOPIO-Directivas-IA-V11.2.4-R3.md) para entornos sin carpetas de reglas; idéntico al [portable R5](../../profiles/chatgpt/Directivas-portables-R5.md) de ChatGPT. El generador [generar_portable.py](docs/generar_portable.py) concatena los cinco cuerpos para R3; mantener el portable R5 como copia comprobada en futuras actualizaciones. No duplicar la carga.
- [Edición editorial V1.3.11 (piloto)](.agents/skills/nauscopio-editorial/SKILL.md) y [correcciones de estilo](.agents/skills/nauscopio-editorial/correcciones-estilo.md); [frontend V1.2.0](.agents/skills/nauscopio-frontend-design/SKILL.md) y [DESIGN.md](DESIGN.md); [auditoría](.agents/skills/nauscopio-audit-report/SKILL.md), [traducción](.agents/skills/nauscopio-translate/SKILL.md) y [release](.agents/skills/nauscopio-release/SKILL.md).
- [Experimentación controlada V0.1.1](.agents/skills/controlled-experiment/SKILL.md) y [plantilla de experimento](.agents/skills/controlled-experiment/references/plantilla-experimento.md).
- [Regresiones](docs/regresiones.md), [plantilla de revisión](docs/plantilla-revision-arquitectura.md), [validadores y auditor](tools/README.md). Los historiales operativos, borradores y registros privados no se incluyen.
- Para Gemini web, combina el [perfil global R1](NAUSCOPIO-Gemini-Global-R1.txt) con la [habilidad R2 de V11.2.4](NAUSCOPIO-Gemini-Instrucciones-V11.2.4-R2.txt) y el [portable R3](NAUSCOPIO-Directivas-IA-V11.2.4-R3.md). Para ChatGPT, sigue la [guía de R9](../../profiles/chatgpt/README.md).

El [portable V11.2.3](NAUSCOPIO-Directivas-IA-V11.2.3-R3.md), la [habilidad anterior de Gemini](NAUSCOPIO-Gemini-Instrucciones-V11.2.3-R2.txt) y la [guía compacta antigua de ChatGPT](NAUSCOPIO-ChatGPT-Instrucciones-V11.2.3-R3.txt) se mantienen para reproducir ediciones anteriores. En una instalación nueva usa solo el núcleo V11.2.4.

La V1.3.11 conserva rótulos y referencias. Al simplificar mantiene el criterio de comparación y el grado de compromiso del autor. Cuando el autor pide comparar, identifica los cambios y señala los riesgos relevantes. Mantiene bachillerato como nivel general y reserva la adaptación a 3.º–4.º de ESO para peticiones expresas. Conserva significado, evidencia y autoría transparente. Publicación documental para uso piloto, con reservas: el ensayo exploratorio no demuestra superioridad y no se ha verificado carga automática ni comprensión con lectores reales. No sustituir las skills congeladas de Codex R1.3/R1.4.

## Inventario de activos de referencia

Las siguientes revisiones públicas se han cotejado con las huellas SHA-256 de DESIGN.md. No se afirma que Blogger sirva estas versiones hoy. Los activos no se duplican en este repositorio: residen en nauscopio/nauscopio-assets y se obtienen solo para pruebas o instalación autorizada.

| Activo | Revisión de referencia |
| --- | --- |
| `v7.9/report-core.min.css` | `363a1c8452e057bc29d7b0c9ec3c0c9426424ca4` |
| `v7.8/initP52.js` | `7d611570804ee642d224c0c94165f713514d527f` |
| `v7.9/portada.min.css` | `7ef53d18ac6510e9be34e359d89cf0d106e7a7f4` |
| `v7.9/portada.css` | `7ef53d18ac6510e9be34e359d89cf0d106e7a7f4` |

## Diseño: obtener las cuatro fuentes si se necesitan

Descarga estos archivos, sin modificar sus bytes, a las rutas relativas de la columna izquierda en una copia de trabajo del proyecto. No se necesita hacerlo para los validadores HTML/XML/SVG. No sobrescribas activos preexistentes sin comprobar su versión y autorización.

| Ruta en esta raíz | Fuente pública fijada por SHA |
| --- | --- |
| assets/v7.9/report-core.min.css | [CSS core](https://raw.githubusercontent.com/nauscopio/nauscopio-assets/363a1c8452e057bc29d7b0c9ec3c0c9426424ca4/v7.9/report-core.min.css) |
| assets/v7.8/initP52.js | [JS](https://raw.githubusercontent.com/nauscopio/nauscopio-assets/7d611570804ee642d224c0c94165f713514d527f/v7.8/initP52.js) |
| assets/v7.9/portada.min.css | [CSS minificado](https://raw.githubusercontent.com/nauscopio/nauscopio-assets/7ef53d18ac6510e9be34e359d89cf0d106e7a7f4/v7.9/portada.min.css) |
| assets/v7.9/portada.css | [CSS fuente](https://raw.githubusercontent.com/nauscopio/nauscopio-assets/7ef53d18ac6510e9be34e359d89cf0d106e7a7f4/v7.9/portada.css) |

Desde esta raíz, con las cuatro fuentes presentes:

```bash
python -B tools/check_design_tokens.py
python -B -m unittest -v tools/test_check_design_tokens.py
```

El verificador también admite `--master <raíz>` y `--mirror <raíz-CoS>`, si las fuentes y documentos correspondientes están disponibles. Detecta divergencias documentales y huellas, no reproduce la cascada completa ni la interfaz. Sin las fuentes, registrar prueba incompleta, no certificar diseño. Consultar [procedimientos de herramientas](tools/README.md).
