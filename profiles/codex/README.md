# Nauscopio · Codex R1.3

**Instantánea experimental pública · 13-12-2026.** R1.3 fue ensayada el 12-12-2026. **APTO CON RESERVAS para revisión local restringida mediante v1 y solo lectura; NO APTO para activación operativa general ni para delegar mediante la ruta v2 ensayada.** No es una instalación automática.

## Configuración y procedencia

Esta copia conserva los bytes de los archivos técnicos seleccionados de la candidata R1.3 archivada: el perfil generado, los hooks, el adaptador, las reglas, el portable, las habilidades y los validadores y pruebas. El núcleo congelado usa GOV/COD/CNT V11.2.3, TRA V1.0.1 y **OPS V1.6**. El [núcleo público vigente](../../examples/nauscopio/README.md) ya usa OPS V1.7: no mezclar ambos ni sustituir archivos fijados sin regeneración, revisión y pruebas. Las habilidades y los hooks de Antigravity o CoS que se conservan son referencias del núcleo, no funciones nativas de Codex.

| Archivo | Función |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Entrada ligera de la candidata original. |
| [AGENTS.override.md](AGENTS.override.md) | Perfil Codex generado a partir de AGENTS.md y GOV. |
| [hooks.json](.codex/hooks.json) | SessionStart, SubagentStart, PreToolUse y Stop con lanzadores fijados por SHA-256. |
| [nauscopio.py](.codex/nauscopio.py) | Adaptador local que valida el mandato de delegación y la sincronización. |
| [config.example.toml](.codex/config.example.toml) | Plantilla restrictiva posterior al archivo R1.3, con delegación desactivada; no es la configuración instalada ni un resultado de los ensayos nativos. |
| [test_adaptador.py](pruebas/test_adaptador.py) | Pruebas originales offline en árboles desechables. |
| [SHA256SUMS.txt](SHA256SUMS.txt) | Huellas de los archivos técnicos de esta distribución pública, excepto el propio manifiesto. |

Los cuatro hooks no constituyen una barrera de seguridad completa. El control de delegación exige un objeto JSON serializado en `message`, con objetivo, modo, rutas de lectura/escritura, límites, módulos, pruebas, red y publicar=false. Bloquea mensajes opacos, incompletos o ambiguos y no otorga permisos. El hook Stop comprueba la sincronización; un retorno sin mensaje no certifica por sí solo el trabajo realizado. El aislamiento depende del sandbox de Codex y de las herramientas realmente disponibles.

## Uso limitado y reproducción sin inferencia

No ejecutar la configuración desde dentro de la raíz Git del repositorio de distribución: el lanzador busca la raíz Git más cercana. Copiar el contenido de este perfil (incluidos los archivos ocultos) a una carpeta independiente desechable y preparar allí su propia raíz Git. No sobrescribir un proyecto existente ni usar credenciales, TOML global o decisiones de confianza de otra instalación.

Con Git y Python 3.11 o posterior, en esa carpeta independiente, se pueden ejecutar los siguientes controles locales sin iniciar Codex, sin conceder confianza a hooks y sin llamar a un modelo.

```text
git init --template=
python -I -B -X utf8 .codex/nauscopio.py --check
python -I -B -X utf8 .codex/nauscopio.py --verify
python -I -B -X utf8 pruebas/test_adaptador.py -v
```

El comprobador de perfil no sustituye la auditoría de permisos. Las pruebas que requieren PowerShell 7 se ejecutan solo en Windows con pwsh disponible. [esquemas.ps1](pruebas/esquemas.ps1) necesita por separado los nueve esquemas de [Codex rust-v0.172.0](https://github.com/openai/codex/tree/rust-v0.172.0/codex-rs/hooks/schema/generated). [cliente.py](pruebas/cliente.py) es un banco sintético histórico con cliente nativo, que activa v2 exclusivamente para el ensayo con respuestas locales ficticias; no es una configuración de uso operativo, no utilizarlo como prueba de inferencia ni activar automáticamente su modo de confianza.

Para una revisión real, la CLI y el modelo deben corresponder a la combinación probada y revisarse con /status y /hooks. En el laboratorio se empleó Codex CLI 0.172.0, gpt-5.6-luna (protocolo v1), sandbox read-only, aprobaciones never y búsqueda web desactivada. No se garantiza disponibilidad posterior. No delegar si el cliente no expone el mensaje en claro al hook; no reintentar ni eludir la denegación. Revisar la raíz, las cuatro definiciones, permisos y sandbox antes de confiar en ellas. La decisión de confianza pertenece al usuario.

## Resultados históricos (12-12-2026)

- En v1 real se acreditaron una creación completa, la denegación de una incompleta, dos continuaciones válidas y la denegación intermedia sin turno del hijo. En v2 se bloquearon ambas peticiones probadas porque el hook recibió un mensaje opaco. No se infiere su algoritmo de cifrado.
- En la raíz revisora y el hijo ensayado se comprobó lectura permitida, escritura de testigo denegada y huellas estables. No se acreditó confinamiento de lectura a todas las rutas declaradas.
- Tres fallos auxiliares de Stop (retorno 1, JSON inválido y tiempo agotado) produjeron eventos de fallo; ninguno acredita validación.
- El cotejo histórico cubrió 70 pares de eventos de hooks R1.3, no 70 pruebas independientes. Los registros originales privados no se redistribuyen y estas afirmaciones son un resumen fechado de la guía de entrega, no una repetición de la prueba nativa.

## Exclusiones y límites de la distribución pública

Se excluyen registros de sesiones, evidencias operativas brutas, perfiles y decisiones de confianza, credenciales, respaldos, rutas personales, guías anteriores, material privado y los activos CSS/JS del laboratorio. El README público, la plantilla TOML, las huellas públicas, .gitattributes y las notas en tools/README.md son documentación nueva o saneada; no son archivos originales validados de R1.3. No se distribuyen los CHANGELOG/HANDOFF privados ni los informes auxiliares citados en el AGENTS original; la revisión de producción y la regeneración de reglas requieren la raíz maestra correspondiente. Para las pruebas de diseño se necesitan las cuatro fuentes externas con las huellas de esta instantánea, documentadas en [DESIGN.md](DESIGN.md); no confundirlas con otros activos ni con una auditoría de Blogger real. No se instala nada ni se cambia la configuración operativa.

[Validación pública y límites](../VALIDACION.md).
