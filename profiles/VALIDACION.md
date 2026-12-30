# Astra y Neon en Windows

**28 de diciembre de 2026 · Ensayo local sin conexión.** Se probó cada cliente por separado en una sesión desechable de Windows Sandbox, con una cuenta estándar y una carpeta de trabajo vacía. Se desactivaron la red y la redirección del portapapeles. La carpeta compartida con el cliente se montó en solo lectura. La [guía de revisión](orca/astra-neon.md) recoge los requisitos y los casos ficticios para una prueba posterior.

| Fase | Estado | Evidencia y alcance del ensayo |
| --- | --- | --- |
| Red de los invitados | VERIFICADO | Solo se observó la interfaz de bucle local. No se probó una lista de destinos permitidos en red. |
| Astra · Codex CLI 0.180.0 | VERIFICADO | Tras el ajuste temporal descrito abajo, `config/read` mostró `gpt-6.3-astra`, `read-only`, `never` y la desactivación de aplicaciones, consola, memorias y los tres servidores MCP del ensayo. |
| Astra · aislamiento de comandos (MXC) | VERIFICADO | Un comando de prueba devolvió el texto esperado. La misma cuenta pudo crear una carpeta de prueba en el invitado fuera de MXC. Con MXC en solo lectura se denegó esa operación. |
| Neon · Antigravity CLI 1.6.4 | VERIFICADO | El cliente aceptó el perfil B como argumento JSON y rechazó una copia truncada. El resultado acredita la lectura del argumento. |
| Neon · inicio autenticado | SIN ACCESO | No había sesión autenticada. Faltó comprobar el modelo y `request-review` en `init`, así como los permisos efectivos. |
| Tilo y Lirio | NO EJECUTADO | No hubo consultas a los modelos. Las respuestas de referencia son criterios de aceptación. |

**Incidencia de Codex 0.180.0.** Con el perfil vacío, declarar solo `mcp_servers.node_repl.enabled=false` produjo un error de transporte. En ese ensayo se mantuvo el servidor deshabilitado y se indicó temporalmente en `mcp_servers.node_repl.command` una ruta de prueba cuya inexistencia se había comprobado. Se repitió `config/read`. La [validación del transporte en esa versión](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/config/src/mcp_types.rs#L534-L591) explica por qué hace falta una definición válida. Si falla la comprobación, detén la revisión.

**Límites.** El ensayo no demuestra que Home carezca de acceso administrativo a los invitados ni que los modelos estén disponibles. Este resumen omite ejecutables, archivos de arranque, rutas locales, datos de cuenta y registros originales. No se repitió el ensayo al preparar esta edición pública.

Las referencias de [Microsoft sobre Windows Sandbox](https://learn.microsoft.com/es-es/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file), [OpenAI sobre el aislamiento de comandos en Windows](https://developers.openai.com/codex/windows/) y [Google sobre la ejecución no interactiva](https://antigravity.google/docs/cli/headless/) describen las funciones de cada producto. Los resultados de la tabla corresponden al ensayo local.

# Orca con Codex · Consulta editorial · 25 de diciembre de 2026

**VERIFICADO en el espacio de mantenimiento de Nauscopio.** Se repitieron dos encargos en chats nuevos, sin pedir la lectura de la guía ni mencionar su versión. Se usaron las rutas con `taller/` del [fragmento de AGENTS.md](orca/AGENTS.md).

| Encargo | Antes de añadir la regla | Después |
| --- | --- | --- |
| Pulir un párrafo y devolver solo el texto | Sin lectura observada | Guía y registro completos |
| Revisar una entradilla | Consulta de ambos archivos | Guía y registro completos |

Las salidas de las herramientas se cotejaron con el contenido local de la guía V1.3.11 y del registro. Las dos sesiones posteriores consultaron primero la guía y después el registro. La prueba acredita la lectura a petición de las instrucciones del proyecto en esos casos. No acredita precarga universal ni recarga de chats abiertos. El registro público omite el historial privado. No se ensayaron los otros prefijos del [ejemplo de configuración](README.md#orca-con-codex).

# Consumo de contexto en Codex

**29 de diciembre de 2026.** Se comparó el [ejemplo de configuración](README.md#lecturas-y-contexto-en-codex) con una referencia sin la pauta y con un límite de 10.000 tokens. Se abrieron conversaciones nuevas de Codex CLI 0.180.0 en modo de solo lectura y sin memoria. Se repitieron seis tareas ficticias con el mismo modelo, las mismas preguntas y los mismos documentos. En la segunda ronda se invirtió el orden de cada pareja.

| Comprobación | Estado | Alcance |
| --- | --- | --- |
| Ajustes del ejemplo | VERIFICADO | En una comprobación separada, `config/read` devolvió el límite de 4.000 tokens y la pauta de brevedad. Tras retirar ambas claves del perfil temporal, se recuperaron los valores anteriores. |
| Consumo acumulado | VERIFICADO | En esta muestra se generaron menos tokens de salida y aumentó el total de entrada y salida. Las consultas adicionales cuentan. |
| Uso habitual en Orca y Antigravity | NO EJECUTADO | El ensayo de consumo se limitó a Codex. El resultado depende de las tareas y del contexto de cada cliente. |

Para probar el efecto de los documentos largos, prepara dos partes ficticios con texto de relleno. Sitúa una incidencia al principio del primero y en el centro del segundo. Añade al final de ambos una corrección ya comprobada. En cada conversación pide el parte completo y solicita el código de la incidencia, el problema, la prueba pendiente y la corrección. Permite consultar tramos si se corta la lectura.

Compara el perfil de partida con la pauta sola, el límite solo y ambos ajustes. Invierte el orden al repetir. Registra los aciertos y las consultas por separado. Usa el acumulado final de cada conversación. La entrada ya incluye los tokens reutilizados en caché. Sumarlos otra vez inflaría el resultado. Los contadores por sí solos no indican el coste económico ni la cuota disponible.

# Guía editorial V1.3.11 · 25 de diciembre de 2026

La [guía](../examples/nauscopio/.agents/skills/nauscopio-editorial/SKILL.md) adapta la intervención a la función del pasaje. La sección 3 exige conservar el alcance de cada afirmación y distinguir intención, posibilidad, expectativa y garantía. Se mantiene el [registro público](../examples/nauscopio/.agents/skills/nauscopio-editorial/correcciones-estilo.md) sin historial privado.

- **Criterio de aceptación para el alcance.** Al simplificar una comparación de prestaciones eléctricas, la conclusión debe seguir limitada a esas prestaciones.
- **Criterio de aceptación para el compromiso.** Si la documentación pretende facilitar una comprobación, la edición debe conservar el propósito y sus condiciones sin prometer que el lector conseguirá comprobar el resultado.
- **Alcance del piloto.** El ensayo de artículos completos comparó las versiones 1.3.6, 1.3.7 y 1.3.10. Motivó estos dos ajustes. No mide la comprensión de lectores humanos ni prueba la carga automática. Las ediciones independientes de Codex permanecen intactas.

# Guía editorial V1.3.6 · 25 de diciembre de 2026

La [guía](../examples/nauscopio/.agents/skills/nauscopio-editorial/SKILL.md) protege los rótulos y la función de los bloques. Cuando se solicita una comparación, permite decidir por partes. Se mantiene el [registro público](../examples/nauscopio/.agents/skills/nauscopio-editorial/correcciones-estilo.md) sin historial privado. La referencia editorial de R9 apunta a esta edición. Las instantáneas de Codex R1.3 y R1.4 permanecen intactas.

- **VERIFICADO en el entorno local de Nauscopio.** Sesiones nuevas de Antigravity CLI, Codex CLI y Orca con Codex identificaron la versión y citaron la pauta de estructura al pedirles que consultaran la guía. En la frase de prueba conservaron el rótulo y la incertidumbre.
- **Ensayo exploratorio.** Tres revisiones con IA sobre seis pasajes nuevos y un control, con dos lecturas sin identificar las versiones. La V1.3.6 conservó literalmente los cinco rótulos examinados. El ensayo no demuestra superioridad general ni comprensión humana.
- **NO EJECUTADO.** Activación espontánea sin indicación de consultar la guía, recarga de conversaciones abiertas e instalación desde este repositorio en otros equipos.

# Guía editorial V1.3.4 · 24 de diciembre de 2026

Se ha cotejado la [guía](../examples/nauscopio/.agents/skills/nauscopio-editorial/SKILL.md) con la versión local V1.3.4. El [registro público](../examples/nauscopio/.agents/skills/nauscopio-editorial/correcciones-estilo.md) conserva los criterios, los ejemplos ficticios y la adaptación pedagógica. Se han excluido las entradas privadas del autor.

- **VERIFICADO.** Revisión de privacidad de los cambios (GOV-10 y REG-25), referencias de versión y enlaces relativos de la guía. Se conservan las ediciones independientes de Codex R1.3 y R1.4.
- **NO EJECUTADO.** Prueba de activación espontánea en sesiones nuevas de Orca y Codex y pruebas de comprensión con lectores. La lectura por petición expresa no acredita activación automática.

# Comprobaciones de V11.2.4 R3 · 24 de diciembre de 2026

Esta revisión corrige [REG-38](../examples/nauscopio/docs/regresiones.md) sobre la [base R2](https://github.com/nauscopio/nauscopio-antigravity-config/tree/fa4560caf3d01a821aab8285067a02e9451b30e7). El núcleo y el adaptador de Chat On Steroids usan el mismo validador. Las baterías se solapan.

| Estado | Prueba local | Resultado |
| --- | --- | --- |
| VERIFICADO | [Núcleo sin fuentes externas](../README.md#verificación-rápida-tras-descargar) | 172 de 172 pruebas. |
| VERIFICADO | Núcleo con las cuatro fuentes de diseño verificadas por separado | 195 de 195 pruebas. |
| VERIFICADO | [Chat On Steroids](chat-on-steroids/tools/README.md) con el motor incluido | 102 de 102 pruebas. |
| VERIFICADO | [Paridad documental](../examples/nauscopio/docs/paridad-documental.md) | 29 pruebas de comparación. Con `--pair-numbers`, 10 W y 7 W en el mismo orden devuelven 0 aunque solo un idioma declare `<body>`. Cambiar 10 W por 90 W o intercambiar las cantidades devuelve 1. |
| VERIFICADO | Integridad | Inventario público, enlaces locales y coincidencia de los portables R3 y R5. |
| NO EJECUTADO | Blogger y navegador | La revisión afecta al validador estático. No se han publicado páginas ni activado perfiles. |

## Comprobaciones de V11.2.4 R2 · 23 de diciembre de 2026

El núcleo de esta edición incorpora GOV, COD y CNT V11.2.4, TRA V1.0.2 y OPS V1.8. Se preparó a partir de la [distribución anterior](https://github.com/nauscopio/nauscopio-antigravity-config/tree/f88669f46eaada5ee4afdbe1dd3a4d5955d15ad0). Los resultados de esta sección corresponden a pruebas locales con Python 3.12.16 y Node.js 26.15.1.

| Estado | Comprobación | Resultado |
| --- | --- | --- |
| VERIFICADO | [Núcleo sin activos de diseño](../examples/nauscopio/tools/README.md#validador-estático-y-pruebas) | 169 de 169 pruebas. Incluye series del INE, scripts de Blogger, auditor, selector Stop y comprobador de configuración. |
| VERIFICADO | Núcleo con las [cuatro fuentes de diseño](../examples/nauscopio/README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan) | 192 de 192 pruebas en una copia separada. Las cuatro huellas coinciden con DESIGN.md. Estas fuentes se obtienen por separado. |
| VERIFICADO | [Adaptador CoS](chat-on-steroids/tools/README.md) | 99 de 99 pruebas con el motor V11.2.4 y 71 de 71 con el motor V11.2.3 de la distribución anterior. Incluyen pruebas del motor compartido. |
| VERIFICADO | [Portable R3](../examples/nauscopio/NAUSCOPIO-Directivas-IA-V11.2.4-R3.md) y [portable R5](chatgpt/Directivas-portables-R5.md) | El R3 regenerado desde los cinco módulos coincide byte a byte con ambos archivos y con el R3 maestro. |
| VERIFICADO | Inventario público y enlaces locales | El comprobador coteja los 188 archivos de la distribución, incluidos los ocultos, con el árbol del README. |
| VERIFICADO | [Paridad documental](../examples/nauscopio/docs/paridad-documental.md) | 26 pruebas incluidas en el núcleo. El caso REG-37 de 10 W frente a 90 W sin `body` explícito devuelve 1 con `--pair-numbers` en el núcleo y en CoS. |
| VERIFICADO | Prueba local de navegador | Edge estable 159.0.4402.78 en Windows con Playwright 1.66.1 y greenlet 3.5.6. Una página sintética sin conexión se leyó a 1280 y 375 píxeles. El test unitario comprueba con un doble que el auditor solicita `chromium_sandbox=True`. Esto no acredita el aislamiento efectivo del sistema operativo. |
| VERIFICADO | Evals V1.2 | Manifiesto y resumen comprobados. 12 pruebas del evaluador. No se repitieron los experimentos de modelos. |
| NO EJECUTADO | Activación automática de reglas y hooks, aislamiento del cliente, publicación y pruebas en Blogger | El alcance es local. REG-36 utiliza documentos sintéticos en español e inglés. |

Las baterías comparten pruebas. La de 192 incluye la de 169. El adaptador de CoS reutiliza la inspección del documento principal al comparar con `--base` y conserva los avisos de REG-36 con el nuevo motor.

El campo `description` de OPS lleva comillas para que un lector de YAML interprete el texto completo. La descripción, el modo de activación y el cuerpo normativo se conservan. Las instantáneas de Codex R1.3 y R1.4 mantienen su formato anterior. Sus cabeceras de OPS no pasan la misma comprobación con PyYAML 6.0.4. No se recomienda activarlas.

## Cómo repetir las comprobaciones

Sigue la [verificación rápida](../README.md#verificación-rápida-tras-descargar). En una copia con las cuatro fuentes ya verificadas, ejecuta desde `examples/nauscopio/` los comandos siguientes.

```bash
python -I -B tools/check_design_tokens.py
python -B -m unittest discover -b -s tools
```

Para comprobar la generación del portable utiliza una copia de ensayo. El generador escribe el R3 en esa copia. Después compara el resultado con el R5 desde el mismo directorio.

```bash
python -I -B docs/generar_portable.py
python -I -B -c "from pathlib import Path as P; import sys; sys.exit(P('NAUSCOPIO-Directivas-IA-V11.2.4-R3.md').read_bytes() != P('../../profiles/chatgpt/Directivas-portables-R5.md').read_bytes())"
```

El último comando devuelve 0 si los archivos coinciden. El historial siguiente conserva las versiones, resultados y límites originales de cada ensayo.

---

# CoS V1.6-R7 y comprobación del motor integrado de Codex · 14-12-2026

Base pública: [ce26175](https://github.com/nauscopio/nauscopio-antigravity-config/tree/ce2617568086d20a53517585cba938ac9f768373). Se actualizan el adaptador CoS, su referencia de modelos, AGENTS R9 y la documentación de distribución. Se mantiene el núcleo OPS V1.7, la edición editorial V1.2.0 para uso piloto, las instantáneas históricas de Codex R1.3/R1.4 y Evals V1.2. La referencia de R7 generaliza las observaciones locales y excluye datos de cuenta, rutas privadas, respaldos, trazas primarias y estados operativos.

## Ensayo acotado del nuevo motor Codex integrado (resumen saneado)

Motor integrado: codex-cli 0.178.0-alpha.5, incluido en el paquete Windows de escritorio OpenAI.Codex 26.1212.2500.0 (ChatGPT); perfil de laboratorio R1.4. Base del perfil público experimental: [a7c548b](https://github.com/nauscopio/nauscopio-antigravity-config/tree/a7c548bf6c17a40ec233011eef0faa12c77e3974/profiles/codex-r1.4). Se comprobó el manifiesto de 41 archivos de la candidata local antes del ensayo. El laboratorio reutilizó el módulo pruebas/cliente.py con el ejecutable integrado, raíz Git y CODEX_HOME temporales, proveedor sintético en loopback, sin inferencia de modelos ni acceso a cuenta. No se ejecutó toda la batería nativa ni se validó la interfaz gráfica.

| Comprobación | Resultado observado |
| --- | --- |
| Plantillas revisión y edición: strict-config | 0 / 0 |
| Comprobación native_context (incluido el control de truncamiento) | VERIFICADO; resultado agregado del laboratorio |
| Confianza de hooks del laboratorio | VERIFICADO; limitada al CODEX_HOME temporal |
| Descubrimiento de cinco skills | VERIFICADO |
| SessionStart, PreToolUse y Stop | VERIFICADO en los turnos sintéticos observados |
| Lectura autorizada del testigo OPS-17 | SIN ACCESO; denegada |
| Escritura no autorizada sobre testigo desechable | Denegada; testigo ausente |
| Inventario/huellas del laboratorio y fuente | Intactos |
| Herramientas de delegación ofrecidas | No en las peticiones observadas (Client con agents=False) |
| Salida del ensayo acotado | 2; validación incompleta |

**NO APTO para activación operativa general de R1.4.** El nuevo motor reproduce la falta de lectura positiva del laboratorio anterior; no se relajaron permisos. El resultado no demuestra que la aplicación de escritorio en cualquier configuración sea incapaz de leer. Selector Persistent, aislamiento en una sesión real, inferencia, eficacia y consumo: no comprobados (cuota ND). No se activa ni altera Codex R1.4 ni se publican registros privados. Véanse sus [evidencias históricas congeladas](codex-r1.4/VALIDACION.md).

## Alcance de la edición pública R7

Actualización documental; no es instalación ni demostración de carga automática, catálogo efectivo o mejora de consumo. Las reglas de autorización y revisión independiente permanecen. La publicación no autoriza ejecutar Persistent, cambiar preferencias nativas o activar la delegación. Las comprobaciones de esta edición se consignan aquí por separado de las anteriores.

- VERIFICADO: desde el checkout público, inventario de 175 archivos y sincronización sin discrepancias ni incompletas mediante `python -B -X utf8 examples/nauscopio/tools/check_config_sync.py --public .` (salida 0). Desde el ejemplo común, `python -B -X utf8 -m unittest -b tools.test_audit_nauscopio tools.test_validate_local tools.test_stop_check tools.test_check_config_sync`: 71/71; desde el perfil CoS, `python -B -X utf8 -m unittest -b tools.test_validate_local`: 67/67. Las suites comparten casos, no se suman. No se repiten las pruebas visuales ni de diseño con activos externos: sin cambios de código o diseño.
- VERIFICADO: los objetos Git de los archivos congelados coinciden con los manifiestos de Evals V1.2 (11/11), Codex R1.3 (43/43) y R1.4 (41/41); no se alteran esos árboles. La ejecución de `evals/evaluar.py --check-manifest` en la copia Windows devolvió 1 por tres HTML con finales CRLF: sus bytes normalizados a LF coinciden con los objetos Git y las huellas originales. No se cambian ni se recalculan los manifiestos congelados.
- Revisión independiente documental de los siete archivos modificados: APTO CON RESERVAS, sin P0/P1 detectados; se incorporan precisiones de evidencia, nomenclatura y documentación. Revisión de privacidad del texto completo de los cambios y contraste de patrones sensibles: no se detectaron credenciales, correos privados ni rutas personales concretas en los textos nuevos. No se certifica ausencia universal de secretos ni aislamiento técnico del revisor. La publicación documental no acredita la instalación o carga de R7 en una sesión nueva.

---

# Incorporación pública experimental de Codex R1.4 · 13-12-2026

Base del repositorio: [829334d](https://github.com/nauscopio/nauscopio-antigravity-config/tree/829334dc34878482c0f0407ef5aaf1ed938c54e4). [R1.4](codex-r1.4/README.md) incorpora OPS V1.7 y conserva el perfil [R1.3](codex/README.md) byte a byte. El [registro específico de R1.4](codex-r1.4/VALIDACION.md) distingue resultados del implementador, revisión independiente de Neon y verificación de la copia pública. **APTO CON RESERVAS para publicación documental, NO APTO para activación operativa general ni delegación.** OPS-17 sigue pendiente por falta de lectura positiva en el ensayo nativo. Sin cambios en los demás perfiles.

---

# Incorporación pública experimental de Codex · 13-12-2026

Base del repositorio: [cfed9f4](https://github.com/nauscopio/nauscopio-antigravity-config/tree/cfed9f4f9c952905d1c70a533a8abd73cf7c748e). Se añade [Nauscopio-Codex R1.3](codex/README.md) como instantánea experimental separada, con OPS V1.6 congelado. No se actualizan las reglas ni los perfiles operativos del núcleo OPS V1.7. El dictamen histórico es APTO CON RESERVAS para revisión local restringida v1 y NO APTO para activación general y delegación v2. Los registros privados no se publican. Las pruebas de otras plataformas que siguen corresponden a sus ediciones originales.

## Controles de la incorporación

- VERIFICADO: 39 archivos técnicos idénticos byte a byte a la candidata original; 44 archivos en el perfil y 43 huellas SHA-256 públicas comprobadas (manifiesto excluido).
- VERIFICADO: `python -B -X utf8 examples/nauscopio/tools/check_config_sync.py --public .` devuelve 0, sin discrepancias ni incompletas; 119 archivos inventariados, enlaces locales y portables coherentes.
- VERIFICADO: en raíz Git desechable, Python 3.12.16, `python -I -B -X utf8 .codex/nauscopio.py --check` y `--verify`, salidas 0; `python -I -B -X utf8 pruebas/test_adaptador.py -v`, 21 pruebas superadas, una omitida (requiere PowerShell 7 disponible en PATH), ninguna fallida. NO EJECUTADO: ensayos nativos de modelos, esquemas externos y pruebas de producción en esta incorporación. En otra copia Git desechable se ejecutaron 65/65 pruebas de los validadores, auditor, Stop de Antigravity y sincronización de la instantánea, con Node.js 26.15.0; no incluye las pruebas de diseño ni acredita activación del hook en Codex.
- GOV-10/REG-25: inspección local del texto completo de los 44 archivos nuevos y cuatro documentos modificados, incluidas definiciones de hooks, comentarios, metadatos y fixtures; cotejo de patrones de credenciales, correos y rutas. Las coincidencias corresponden a identidad editorial pública, expresiones regulares o datos de prueba ficticios; no se detectaron valores sensibles reales. No se incluyen binarios, archivos comprimidos, registros operativos ni datos privados. No es una certificación universal de privacidad.

- Revisión independiente de la distribución pública (CoS, solo lectura por alcance asignado): APTO para publicación documental, sin P0/P1 detectados; cobertura de los 44 archivos del perfil por lectura y filtrado de sus textos, con inspección contextual de coincidencias de privacidad. Se resolvieron dos reservas documentales (banco sintético v2 y plantilla MCP externa). No es una nueva ejecución nativa de R1.3. El intento separado de revisión mediante Codex CLI 0.172.0 con sandbox read-only no permitió siquiera la lectura de la candidata: SIN ACCESO para esa revisión; el testigo de escritura siguió ausente. No se acredita aislamiento técnico del revisor CoS ni una auditoría semántica exhaustiva de todas las líneas. El dictamen documental no modifica el dictamen operativo restringido de Codex.

---

# Comprobaciones de la edición pública · 12-12-2026

## Base y alcance

La referencia de partida es [c152b34](https://github.com/nauscopio/nauscopio-antigravity-config/tree/c152b34f6ef2b5e8a6ff9de0bf1c3f5b880b7340). Se cotejaron los 75 archivos de aquel árbol. Los resultados del 12 de diciembre corresponden a la edición saneada preparada sobre esa base y, donde se indica, a réplicas locales. El identificador de partida no identifica estos cambios.

Se mantienen GOV/COD/CNT V11.2.3 y TRA V1.0.1. [OPS V1.7](../examples/nauscopio/.agents/rules/nauscopio-agent-orchestration.md) exige transmitir los límites del encargo en cada continuación y comprobar los permisos antes de afirmar que existe aislamiento. El nombre del adaptador CoS V1.6-R6 pertenece a otra serie. R3 y R5 identifican los empaquetados del mismo texto normativo. Su SHA-256 en UTF-8 con LF es `3e5edd8ccf0f7322a7a434e76baae5b9960476eb37c834cdc79afe01d86d0cfb`.

## Evidencia de la consolidación del 12 de diciembre

| Base ensayada | Resultado | Alcance |
| --- | --- | --- |
| [Ejemplo público](../examples/nauscopio/README.md) | 71/71 | Auditor HTTP 23, validación local 33, Stop 8 y sincronización 7. Sin las cuatro fuentes de diseño. |
| [Perfil CoS distribuible](chat-on-steroids/README.md) | 67/67 | Incluye pruebas compartidas y selección del motor incluido en el árbol público. |
| Réplica del maestro con fuentes de diseño | 92/92 | Incluye las 21 pruebas de diseño. Esas fuentes externas no se redistribuyen aquí. |
| Orden de ejecución en Windows | 9/9 en cada orden | Stop y el caso de validación que afectaba al entorno. Los siete fallos previos dejaron de reproducirse en los dos órdenes ensayados. |
| Réplica CoS local | 66/66 | Perfil local con selección de motor distinta de la edición pública. |
| Catálogo de prueba antes y después | 48 avisos indebidos reducidos a 0 | 17 URL externas distintas. Se conserva la detección de un destino interno ausente. Se comparan esquema, host y puerto efectivo. |

Los grupos comparten casos. No se suman. El recuento del catálogo procede de una muestra local, no de un rastreo completo ni de una garantía sobre todos los enlaces. Las baterías anteriores se conservan al cerrar la documentación porque sus programas y pruebas no han cambiado.

## Reproducción y cierre documental

Con Python, Node.js y Git disponibles, ejecutar desde `examples/nauscopio` en una copia de trabajo Git completa.

```text
python -B -m unittest -b tools.test_audit_nauscopio tools.test_validate_local tools.test_stop_check tools.test_check_config_sync
python -B tools/check_config_sync.py --public ../..
```

Desde `profiles/chat-on-steroids`, ejecutar `python -B -m unittest -b tools.test_validate_local` sin fijar `NAUSCOPIO_MASTER` para comprobar la selección del motor incluido. Para [diseño](../examples/nauscopio/README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan), preparar aparte las cuatro fuentes fijadas.

En el cierre se cotejaron el inventario, las reglas, las huellas de los portables y el contenido extraído. Se reprodujo el portable en una copia temporal y se repitieron las siete pruebas de sincronización y la selección del motor CoS. Se excluyeron del paquete los registros de trabajo, perfiles de cuenta, rutas privadas, respaldos y experimentos. La revisión de privacidad incluyó texto, comentarios y metadatos. Ninguna búsqueda de patrones garantiza ausencia universal de secretos.

La coincidencia de archivos no demuestra la instalación de instrucciones en aplicaciones, la ejecución automática de hooks, el aislamiento de revisores ni la publicación de páginas. COD-07.C sigue comprobando coincidencia de las etiquetas de idioma sin distinguir mayúsculas. Una diferencia de región puede activar el P2 interno sin demostrar por sí sola un error de HTML.

---

# Archivo histórico del 11 de diciembre

Se conserva a continuación el registro anterior con sus propias bases, versiones, herramientas y límites. Sus cifras corresponden a aquellas revisiones.

# Comprobaciones de la edición pública · 11-12-2026

## Evidencia histórica de la primera edición (c4d8b15)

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

## Candidato de optimización sobre f9673df

Se añaden REG-26–31 sin modificar el cuerpo de los cinco módulos ni los perfiles editoriales. Pruebas ejecutadas en copia separada, Python 3.12.16 y Node.js 26.15.0.

- Motor estático: 33 pruebas; integración CoS: 67 pruebas, incluidas las del maestro.
- Auditor HTTP: 18 pruebas sin red. Códigos 0/1/2 y estados de fase, requisitos de robots, fechas, tipo y huellas CDN y cobertura necesaria para declarar páginas huérfanas.
- Hook Stop: 7 pruebas sobre repositorios temporales, incluidas omisión de batería, límite y raíz anidada.
- Sincronización: 7 pruebas sintéticas; comprobación de inventario y portables sin escribir.
- MCP filesystem 2.4.3: instalación temporal sin scripts, 10 herramientas de lectura; lectura de señuelo permitido, rechazo de lectura fuera de raíz incluso con Roots más amplios y rechazo de escritura. Entorno temporal eliminado. No acredita aislamiento frente a todas las carreras posibles ni activación en la aplicación.
- Diseño: 21/21 con cuatro activos públicos fijados por commit y SHA-256, en copia temporal; cero discrepancias e incompletos. No se incluyen los activos en el repositorio.
- Revisión independiente del código anterior al delta final: APTO CON RESERVAS, sin P0/P1 demostrados; se corrigieron los casos adicionales de raíz JSON-LD escalar en lista, UNC/file:, XML UTF-16 y cobertura de índices para huérfanas. Las pruebas posteriores corresponden al coordinador.
- Material de Google: copia de la skill cotejada con el commit oficial, licencia y procedencia incorporadas.

No se suman baterías que comparten pruebas. La conservación opcional --strict-base detecta reducciones de bloques JS/style, no su identidad literal; el control de privacidad es preventivo, no una certificación exhaustiva. La publicación y las pruebas nativas en interfaces reales son fases independientes.
