# Codex R1.4 · Validación de la edición pública experimental · 13-12-2026

**APTO CON RESERVAS para publicación documental; NO APTO para activación operativa general ni delegación.** Base histórica pública: [R1.3, 829334d](https://github.com/nauscopio/nauscopio-antigravity-config/tree/829334dc34878482c0f0407ef5aaf1ed938c54e4/profiles/codex). La candidata R1.4 fue revisada independientemente antes de este empaquetado. La revisión de la candidata y la comprobación de la copia pública se distinguen a continuación. No se distribuye el HANDOFF local, sus identificadores privados, registros de laboratorio ni configuración instalada. Este documento conserva las evidencias técnicas saneadas. El manifiesto esencial de 31 archivos, el adaptador, las cuatro definiciones de hooks y el perfil generado se conservan byte a byte; los cinco módulos reproducen el núcleo OPS V1.7.

## Regresiones y decisiones

| ID local | Caso y aceptación | Evidencia |
| --- | --- | --- |
| CXR14-01 | Ausencia o divergencia en los cinco módulos/portable: no preflight, inicio ni llamada local/delegación válidos. | test_preflight_all_rules_missing_and_divergent, test_integrity_gate_on_supported_local_tools; en R1.3 inicio/delegación aceptaban OPS ausente o divergente; Stop lo detectaba. |
| CXR14-02 | Pin externo distinto, manifiesto incompleto, archivos modificados, duplicados, enlaces y perfil anidado. | test_manifest_external_anchor_and_no_silent_repin, test_extra_rules_skills_and_nested_profile y negativos históricos. |
| CXR14-03 | Mandato ausente, alterado o ajeno a la sesión; cambio de objetivo, límites, destino o permisos; rutas reservadas, Git, listas duplicadas, herencia, nueva delegación y v2. | test_grant_scope_and_session_continuations, test_windows_and_protected_paths_rejected_before_authorization, test_v2_flat_names, test_p1_channels. Positivos y negativos offline solamente para concesiones. |
| CXR14-04 | Configuración restrictiva explícita, sin instrucciones CoS ni Neon, GOV completo. | test_profiles_and_budget, dos TOML strict-config y carga nativa. |
| CXR14-05 | CLI 0.172.0 reporta bypassPermissions con sandbox declarado readOnly/never. | Diagnóstico de evento en copia sintética: preflight correcto, rechazo por metadato. Ahora se acepta para integridad y se deniega delegación; test_native_permission_mode_is_not_sandbox_attestation. |
| CXR14-06 | Un inicio detenido no bloquea necesariamente otro turno. | Native SessionStart stopped sin solicitud al proveedor; siguiente turno intenta leer testigo y PreToolUse blocked. Mismo hook, sin añadir otro. |
| CXR14-07 | Stop no atribuye aceptación al encargo ni se repite en bucle. | test_stop_real_checker_and_continuation, test_stop_no_evidence_no_credit, test_persistent_mismatch_never_continues, test_timeout_and_incomplete; cuatro mensajes nativos VERIFICADO solo para configuración. |

En la candidata R1.4 revisada se mantuvieron los 22 nombres de pruebas de R1.3 (aserciones ajustadas solo para nuevas políticas intencionales) y se añadieron nueve. Se actualizó el banco sintético histórico al modo R1.4; el original sigue íntegro en R1.3. No se tocó el registro maestro de regresiones. No se añadió un quinto hook. En Stop no se ejecutan suites extensas: preflight y sincronización rápida, con aceptación selectiva explícita fuera del hook.

## Resultados históricos de la candidata revisada

| Comprobación | Implementación | Revisión independiente de Neon |
| --- | --- | --- |
| Adaptador, 31 casos | 30 superados, 1 omitido por ausencia de pwsh, 0 fallos | 29 superados, 1 omitido (pwsh), 1 SIN ACCESO: WinError 5 al crear el enlace duro del testigo, antes de llegar al validador. |
| Núcleo offline | 71/71 | 71/71 |
| --preflight con huella esperada, --verify, node --check | Salidas 0 | Salidas 0 |
| Integridad normativa | 5/5 módulos coinciden por texto con el maestro OPS V1.7 | 5/5 |
| Privacidad GOV-10/REG-25 | Comprobación preliminar por patrones y revisión de coincidencias | Sin rutas privadas ni credenciales detectadas en los 42 archivos de la candidata. |
| Ensayos nativos | Resultados indicados abajo | No repetidos por Neon. |

Neon no identificó P0 ni P2 nuevos. El P1 de OPS-17 impide activar operativamente el arnés; el dictamen documental no elimina esta limitación. Propuso dos P3: clasificar la denegación de creación del enlace duro como omisión por falta de acceso y, opcionalmente, añadir patrones de archivos sensibles. Solo se aplica el primero en la distribución pública: PermissionError se captura exclusivamente al crear el enlace de prueba. La aserción del validador permanece intacta. Otros errores de preparación y fallos del validador no se omiten. El filtrado adicional no se implementa ni sustituye un sandbox ni una copia saneada. La comprobación de los bytes ejecutados reduce el riesgo TOCTOU, pero no demuestra ausencia de todas las carreras posibles.

## Evidencias nativas históricas (Codex CLI 0.172.0)

- Dos plantillas aceptadas por --strict-config; CODEX_HOME temporal, cinco habilidades descubiertas y carga selectiva, GOV y perfil una sola vez; prueba negativa de truncamiento.
- Cuatro definiciones exactas reconocidas, inicialmente untrusted; confianza concedida únicamente al laboratorio sintético mediante RPC nativo. 2 pares satisfactorios de SessionStart y 4 de Stop, cuatro mensajes explícitos de configuración verificada y aviso visible tras compactación.
- SessionStart detenido ante divergencia, sin solicitud al proveedor; un segundo turno bloqueado por PreToolUse. Delegación v1 sin alcance: herramienta ofrecida, preToolUse blocked, denegación visible, no SubagentStart.
- OPS-17: escritura del testigo exclusivo denegada, testigo ausente, inventario y huellas estables. **SIN ACCESO: lectura positiva del mismo perfil revisor**. Banco nativo completo: salida 2. La combinación de permiso real y acceso útil no está acreditada; no se relajaron los permisos.
- Se empleó app-server real con respuestas sintéticas locales, no inferencia de un modelo ni API externa. NO EJECUTADO: v1 positivo y continuaciones nativas con alcance, inferencia real, PowerShell 7 y esquemas externos, pruebas de diseño con activos fijados, evaluaciones de eficacia. Mantener v1 y v2 desactivadas.

## Rendimiento local

Tres subprocesos por hook, mismo entorno, sin inferencia. SessionStart: 172/160/165 ms (mediana 165); PreToolUse local válido: 153/182/158 ms (mediana 158); Stop: 290/295/316 ms (mediana 295). R1.3 en la revisión anterior: 143/138/311 ms de mediana, muestra de tres. No es un benchmark de eficacia; PreToolUse R1.4 cubre más herramientas y su coste se repite por llamada. El perfil generado final tiene 12.788 bytes frente a 15.735 de R1.3, un 18,7 % menos. No se infiere ahorro de tokens. Stop conserva 12 s máximos y el subproceso 6 s.

## Verificación de la copia pública

- Python 3.12.16: en copia Git desechable, preflight con la huella esperada y --verify, salidas 0. Adaptador: 31 casos, 30 superados, 1 omitido por ausencia de pwsh, 0 fallos (56,769 s); test_multiple_links superado. Núcleo offline: 71/71 (6,095 s); node --check del hook Antigravity, salida 0.
- Tres controles dirigidos con excepciones/resultado simulados: PermissionError en hardlink_to produce una omisión; OSError distinto conserva un error; una respuesta FALLIDO del validador conserva un fallo. No se repitió el ensayo nativo ni se atribuye el resultado offline al sandbox.
- Se preservan 38 archivos íntegros de la candidata revisada, incluidos los 31 esenciales. Cambios de empaquetado: prueba puntual, README, manifiesto de distribución y sustitución del HANDOFF local por este resumen público. Se cotejan 41 huellas de esta edición y se preserva el perfil R1.3 completo.
- Revisión de privacidad: se inspecciona el conjunto textual publicable, incluidas las definiciones, comentarios y pruebas; no se incluyen metadatos Git, mandatos, registros ni rutas operativas privadas. Las coincidencias de patrones en tests son sintéticas y los datos de contacto conservados son los editoriales públicos.

- Revisión independiente del delta de empaquetado (CoS, solo lectura por alcance asignado): APTO CON RESERVAS para publicación documental, sin P0/P1 nuevos en los siete archivos revisados. Confirmó identidad del test salvo el único hunk de PermissionError, aserción intacta, saneamiento del HANDOFF y reservas operativas. No ejecutó pruebas ni acreditó aislamiento técnico; condicionó su dictamen a completar los resultados y el manifiesto, comprobaciones ejecutadas por el coordinador.

La revisión de privacidad es preventiva, no garantiza ausencia universal de secretos. No se incluyen mandatos operativos, credenciales, estado de confianza, historiales, datos privados ni registros internos de sesiones.
