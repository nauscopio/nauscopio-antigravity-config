# Nauscopio · Codex R1.4 — edición pública experimental

13-12-2026. **APTO CON RESERVAS para publicación documental; NO APTO para activación operativa general o delegación.** Distribución experimental revisada de forma independiente, no una instalación operativa. Parte de [R1.3 congelada](https://github.com/nauscopio/nauscopio-antigravity-config/tree/829334dc34878482c0f0407ef5aaf1ed938c54e4/profiles/codex) y usa los cinco módulos maestros vigentes: GOV/COD/CNT V11.2.3, TRA V1.0.1, OPS V1.7. No modifica la instalación ni otorga permisos.

## Piezas principales

| Archivo | Función |
| --- | --- |
| [AGENTS.md](AGENTS.md) y [AGENTS.override.md](AGENTS.override.md) | Perfil Codex ligero; el generado incluye GOV íntegro una vez. |
| [.codex/nauscopio.py](.codex/nauscopio.py) | Generación exclusiva en copia limpia, preflight, validación de mandato, Stop acotado. |
| [.codex/integrity.json](.codex/integrity.json) | 31 archivos esenciales fijados por SHA-256. |
| [.codex/hooks.json](.codex/hooks.json) | Cuatro hooks: SessionStart, SubagentStart, PreToolUse y Stop. La definición fija los hashes del adaptador, manifiesto y alcance opcional. |
| [config.example.toml](.codex/config.example.toml) | Ejemplo revisor read-only, never, web desactivada, agente único. |
| [edicion.config.example.toml](.codex/edicion.config.example.toml) | Ejemplo workspace-write solo para una raíz desechable y autorizada; red del sandbox desactivada. |
| [test_adaptador.py](pruebas/test_adaptador.py) | Pruebas offline en copias temporales. |
| [cliente.py](pruebas/cliente.py) | Banco sintético con cliente Codex CLI 0.172.0 y proveedor loopback; confianza exclusiva en CODEX_HOME temporal mediante el RPC nativo. No es una ejecución de inferencia. |
| [VALIDACION.md](VALIDACION.md) | Evidencias públicas, regresiones, revisión independiente y limitaciones. |

La fuente del arnés común sigue siendo [examples/nauscopio](https://github.com/nauscopio/nauscopio-antigravity-config/tree/829334dc34878482c0f0407ef5aaf1ed938c54e4/examples/nauscopio). La instantánea R1.4 incorpora los módulos y el portable vigentes sin cambiarlos, actualiza el auditor y tres suites compartidas al mismo commit, conserva cinco habilidades comunes y retira de la copia el adaptador CoS y sus cuatro referencias. Los archivos .agents/hooks de Antigravity se conservan para reproducir sus pruebas, no como hooks nativos de Codex.

## Reproducción sin instalar

Trabajar desde una raíz Git propia, no desde dentro de otro checkout. Python 3.11+ para la batería completa (adaptador 3.10+), Git y Node.js para suites comunes. Verificar el manifiesto de distribución SHA256SUMS.txt y cotejar el hash esperado del manifiesto esencial por un canal independiente de la copia que se comprueba:

```text
python -I -B -X utf8 .codex/nauscopio.py --preflight 4761266566044ec0c629e5b82a822c80f36c3433a7cca27f179094679e0f09ed
python -I -B -X utf8 .codex/nauscopio.py --verify
python -I -B -X utf8 pruebas/test_adaptador.py -v
python -B -X utf8 -m unittest -b tools.test_audit_nauscopio tools.test_validate_local tools.test_stop_check tools.test_check_config_sync
python -I -B -X utf8 pruebas/cliente.py
```

El hash impreso aquí identifica el manifiesto esencial de esta edición, no certifica una aprobación por sí solo. --check y --verify sin pin externo comprueban autoconsistencia; no autenticidad. --generate solo crea AGENTS.override.md, integrity.json y hooks.json cuando no existen, en una copia limpia, tras verificar la coherencia del portable. No usarlo para bendecir automáticamente un cambio ni reescribir originales. Los hooks confiados cotejan bytes exactos antes de ejecutar el adaptador; el adaptador coteja el manifiesto, los archivos, las definiciones y el alcance. Stop ejecuta únicamente el verificador de sincronización fijado (timeout interno 6 s, externo 12 s). Declara expresamente no ejecutada la aceptación del encargo por Stop; las pruebas selectivas de los archivos afectados se realizan explícitamente en la fase de cierre.

## Restricciones de ejecución

Las plantillas son ejemplos, no configuraciones efectivas. Ambas dejan agents.enabled=false y multi_agent_v2=false. Usar una sesión raíz independiente con copia saneada, comprobar el sandbox y las aprobaciones efectivos, /status, /hooks, ausencia de capas adicionales, MCPs y plugins no autorizados. No reutilizar la configuración o confianza global sin inspección. No usar bypass de confianza. La política del sandbox no equivale a confinamiento de lectura por archivo. El modo edición autoriza únicamente el destino explícito, nunca publicación automática.

SessionStart detiene su turno cuando falla la integridad. Como otro turno puede iniciarse posteriormente, PreToolUse repite el preflight antes de shell, apply_patch, MCP y canales conocidos de delegación. Para llamadas locales válidas devuelve {}, no permissionDecision: allow: no reemplaza permisos nativos. Herramientas hospedadas, rutas especializadas o no cubiertas pueden no emitir el hook. Un hook ausente, no confiado, fallido, o un intérprete indisponible no constituye una denegación garantizada. Las comprobaciones de archivos no garantizan protección contra todas las carreras de acceso: mantener una copia estable y permisos externos.

## Delegación experimental, no activar

Por defecto el pin de alcance es "-" y no existe .codex/alcance.json. Una mera presencia de ese archivo no habilita delegación. El contrato experimental v1 exige un documento externo preparado y aprobado por el operador (no el agente) con version=1, session_id exacto y calls, lista de hasta 16 pares tool/input completos aprobados. Se fija la huella de ese documento mediante --generate --scope SHA256, solo en una copia aislada; exige nueva revisión de las definiciones nativas. El contenido debe limitarse a revisión, rutas relativas regulares, sin Git, enlaces ni dispositivos reservados, escribir=[], red=false, publicar=false, delegar=false, GOV y OPS y pruebas explícitas. Se rechazan argumentos extra, herencia de historial y cambios de destinatario o mensaje. Solo se reconocen nombres explícitamente asociados a multi_agent_v1. El contrato actual permite repeticiones idénticas dentro de la sesión: no es un contador ni una autorización de una sola ejecución. El flujo nativo de creación/revisión del mandato ligado a una sesión y continuaciones positivas sigue pendiente.

En el laboratorio CLI 0.172.0, el campo del evento permission_mode fue bypassPermissions aun con sandbox declarado readOnly y aprobación never. Ese metadato no acredita el sandbox real: se admite para comprobaciones de integridad, pero se deniega delegación bajo ese valor. Los perfiles no habilitan v1 ni v2. No habilitar v1 hasta validar los permisos efectivos y el flujo de autorización; no eludir denegaciones. SubagentStart solo aporta contexto; no establece aislamiento. Para revisión, utilizar una sesión independiente técnicamente restringida.

## Evidencia y límites

Las pruebas offline y nativas están detalladas en [VALIDACION.md](VALIDACION.md). El banco nativo devuelve 2 porque falta el control positivo de lectura en el sandbox; la escritura se denegó y no apareció el testigo. La confianza temporal del laboratorio no es confianza de instalación, y la validación sintética no mide comportamiento del modelo. La revisión independiente de la candidata previa y el ajuste de portabilidad están documentados por separado. Quedan pendientes pruebas nativas positivas de v1/continuaciones, PowerShell 7 y esquemas externos, pruebas de diseño con activos fijados, y los Evals de eficacia. No se han distribuido registros privados, credenciales, configuraciones operativas ni datos de sesión.

Documentación oficial: [hooks](https://learn.chatgpt.com/docs/hooks), [configuración](https://learn.chatgpt.com/docs/config-file/config-reference), [subagentes](https://learn.chatgpt.com/docs/agent-configuration/subagents).
