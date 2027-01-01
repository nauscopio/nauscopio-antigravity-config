# nauscopio-antigravity-config

**V11.2.4 · Tercera revisión de la distribución (R3) · 24 de diciembre de 2026**

**Actualización del 29 de diciembre de 2026.** Las guías de [Antigravity](global/GEMINI.md) y [Base Workflow](global/plugins/base-workflow/rules/AGENTS.md) explican cómo agrupar consultas y filtrar salidas. Para Codex tienes un [ejemplo opcional de control del contexto](profiles/README.md#lecturas-y-contexto-en-codex) y una [prueba con datos ficticios](profiles/VALIDACION.md#consumo-de-contexto-en-codex). Una respuesta más breve puede requerir más tokens en total.

La [comparación de traducciones](examples/nauscopio/docs/paridad-documental.md) permite revisar cantidades o ampliar la comprobación a estructura, versiones y fórmulas. REG-38 evita falsos avisos cuando solo una edición incluye `<body>`. El modo básico se conserva. La auditoría opcional con navegador utiliza Microsoft Edge estable con el aislamiento de Chromium solicitado explícitamente. Consulta las [pruebas y sus límites](profiles/VALIDACION.md).

El núcleo de Antigravity, Gemini web, ChatGPT y Chat On Steroids reúne GOV, COD y CNT V11.2.4, TRA V1.0.2 y OPS V1.8. Las [directivas R3](examples/nauscopio/NAUSCOPIO-Directivas-IA-V11.2.4-R3.md) y [R5](profiles/chatgpt/Directivas-portables-R5.md) contienen el mismo texto. Usa una sola copia. Elige el [perfil](profiles/README.md) de tu plataforma para ver cómo aplicarlo.

La revisión incorpora la detección de caracteres que Blogger puede transformar en scripts ([REG-36](examples/nauscopio/tools/README.md#reg-36-en-html)) y la comparación entre los archivos probados y el índice de Git. La guía editorial pasa a V1.3.11. Se mantienen el adaptador CoS V1.6-R7 y las ediciones independientes de Codex y Evals.

Configuraciones públicas de **Antigravity/Gemini, ChatGPT, Chat On Steroids, Orca con Codex y Codex experimental** utilizadas en el proyecto **Nauscopio**. Basada en la edición saneada del 11-12-2026. Para agentes de IA, consulta [`llms.txt`](llms.txt).

[Pruebas, bases y limitaciones de esta edición](profiles/VALIDACION.md)

**Principio:** menos andamio, MCPs selectivos solo ante necesidad real (datos públicos en local) y más verificación determinista en shell y hooks (`validate_local.py`, `stop-check.mjs`, `unittest`) frente a prompts inflados.

## Estructura

```text
nauscopio-antigravity-config/
├── global/                         # Antigravity: GEMINI.md, MCP de ejemplo, plugins, skills
├── examples/nauscopio/              # Núcleo común + perfil Antigravity R3
│   ├── .agents/rules/               # GOV, COD, CNT, TRA, OPS
│   ├── .agents/hooks/               # Hook Stop de Antigravity
│   ├── .agents/skills/              # Editorial V1.3.11 (piloto), frontend V1.2.0, traducción, auditoría, release
│   ├── AGENTS.md
│   ├── DESIGN.md                    # V1.1.0
│   ├── README.md                   # Inventario y activos externos fijados por SHA
│   ├── Directivas y perfiles Gemini web
│   ├── docs/                       # Regresiones, generador del portable y plantilla
│   └── tools/                      # Validadores, auditor, sincronización, tests y MCP de ejemplo
├── evals/                          # Evals V1.2 (edición pública): 6 casos, rúbrica, evaluador, tests y resultados
├── profiles/
│   ├── chatgpt/                    # Personal R2, proyecto R9, portable R5
│   ├── chat-on-steroids/            # AGENTS R9, adaptador V1.6-R7 + 4 referencias, tools
│   ├── orca/                       # Consulta editorial y revisión con Astra y Neon
│   ├── t3/                         # Cuatro acciones de proyecto
│   ├── codex/                      # R1.3 experimental, instantánea congelada
│   └── codex-r1.4/                 # R1.4 experimental, OPS V1.7
├── llms.txt                        # Índice compacto para agentes
└── README.md
```

### Árbol completo de archivos

Inventario de los **190 archivos** de la edición del 28-12-2026. Se indican sus funciones y las versiones declaradas cuando constan; los archivos sin número propio se identifican por el commit del repositorio. Los perfiles reutilizan el núcleo común; Codex conserva R1.3 como instantánea histórica separada (OPS V1.6) y R1.4 como edición experimental (OPS V1.7). No mezclar ambos perfiles. No son fuentes normativas independientes. La carpeta `evals/` contiene la edición pública saneada de referencia metodológica de Evals V1.2 (14 archivos; el solucionario, las fases separadas de E6 y las trazas primarias permanecen en privado).

<details>
<summary>Ver el inventario completo de Antigravity, ChatGPT, Chat On Steroids, Codex, Orca, T3 y Evals V1.2 (190 archivos)</summary>

```text
nauscopio-antigravity-config/
├── README.md  # Guía general, instalación e inventario completo
├── llms.txt  # Índice compacto para agentes de IA
├── .gitattributes  # Finales LF para documentos, Python, Stop, REG-36 y Acorn
├── .gitignore  # Exclusión de archivos locales y temporales
├── global/  # Configuración global Antigravity
│   ├── GEMINI.md  # Preferencias e invariantes globales de Antigravity
│   ├── mcp_config.example.json  # INE local y Data360 opcional desactivado
│   ├── plugins/
│   │   └── base-workflow/
│   │       ├── hooks.json  # Configuración de hooks globales
│   │       ├── plugin.json  # Manifiesto base-workflow V1.0.0
│   │       ├── README.md  # Guía del plugin global
│   │       ├── assets/
│   │       │   └── logo.svg  # Logotipo del plugin
│   │       ├── rules/
│   │       │   └── AGENTS.md  # Reglas globales de ejecución y verificación
│   │       ├── scripts/
│   │       │   ├── inject-lessons.mjs  # Lecciones de sesión, activación voluntaria
│   │       │   ├── log-failures.mjs  # Registro mínimo de fallos, activación voluntaria
│   │       │   └── safety-gate.mjs  # Control de seguridad de comandos
│   │       └── skills/
│   │           ├── adversarial-review/
│   │           │   └── SKILL.md  # Revisión adversarial de cambios
│   │           ├── deep-research/
│   │           │   └── SKILL.md  # Investigación con fuentes primarias
│   │           ├── spec-delivery/
│   │           │   └── SKILL.md  # Planificación y entrega por especificación
│   │           └── verify-readonly/
│   │               └── SKILL.md  # Verificación de solo lectura
│   └── skills/
│       ├── chatgpt-second-opinion/
│       │   └── SKILL.md  # Contraste mediante Codex CLI en solo lectura
│       ├── gemini-frontend-design/
│       │   ├── LICENSE  # Licencia Apache-2.0 del material redistribuido
│       │   ├── PROVENANCE.md  # Origen, versión y huella de la skill Google
│       │   └── SKILL.md  # Skill oficial Google V1.0.0, Apache-2.0
│       └── swarm-protocol/
│           └── SKILL.md  # Coordinación adaptativa para /swarm explícito
├── examples/
│   └── nauscopio/  # Núcleo común y perfil Antigravity
│       ├── AGENTS.md  # Entrada ligera Antigravity R3
│       ├── DESIGN.md  # Identidad visual V1.1.0
│       ├── NAUSCOPIO-ChatGPT-Instrucciones-V11.2.3-R3.txt  # Perfil histórico ChatGPT R3; usar R9 actual
│       ├── NAUSCOPIO-Directivas-IA-V11.2.3-R3.md  # Portable histórico de V11.2.3
│       ├── NAUSCOPIO-Directivas-IA-V11.2.4-R3.md  # Portable vigente, idéntico al R5 de ChatGPT
│       ├── NAUSCOPIO-Gemini-Global-R1.txt  # Instrucciones generales Gemini web R1
│       ├── NAUSCOPIO-Gemini-Instrucciones-V11.2.3-R2.txt  # Habilidad histórica de Gemini web
│       ├── NAUSCOPIO-Gemini-Instrucciones-V11.2.4-R2.txt  # Habilidad de Gemini web para V11.2.4
│       ├── README.md  # Mapa común e inventario de activos públicos
│       ├── .agents/
│       │   ├── hooks.json  # Registro del hook Stop del proyecto
│       │   ├── hooks/
│       │   │   └── stop-check.mjs  # Comprobación de tests y sintaxis JS según cambios
│       │   ├── rules/
│       │   │   ├── nauscopio-agent-orchestration.md  # OPS V1.8: coordinación, pruebas y relevo
│       │   │   ├── nauscopio-audit-code.md  # COD V11.2.4: código, SEO y accesibilidad
│       │   │   ├── nauscopio-audit-content.md  # CNT V11.2.4: rigor y edición
│       │   │   ├── nauscopio-debug-mirrors.md  # GOV V11.2.4: gobernanza y privacidad
│       │   │   └── nauscopio-translation.md  # TRA V1.0.2: traducción y paridad
│       │   └── skills/
│       │       ├── controlled-experiment/
│       │       │   ├── SKILL.md  # Experimentación controlada V0.1.1
│       │       │   └── references/
│       │       │       └── plantilla-experimento.md  # Registro de pruebas y resultados
│       │       ├── nauscopio-audit-report/
│       │       │   └── SKILL.md  # Auditoría técnica, científica y editorial
│       │       ├── nauscopio-editorial/
│       │       │   ├── correcciones-estilo.md  # Registro de patrones y correcciones del autor
│       │       │   └── SKILL.md  # Edición editorial V1.3.11, bachillerato/ESO, piloto
│       │       ├── nauscopio-frontend-design/
│       │       │   ├── SKILL.md  # Diseño y usabilidad V1.2.0
│       │       │   └── references/
│       │       │       └── pruebas-visuales.md  # Referencia de pruebas visuales y WCAG 2.2
│       │       ├── nauscopio-release/
│       │       │   └── SKILL.md  # Preparación y verificación de despliegues
│       │       └── nauscopio-translate/
│       │           └── SKILL.md  # Traducción y sincronización de informes
│       ├── docs/
│       │   ├── generar_portable.py  # Generación del portable R3 desde los cinco módulos
│       │   ├── plantilla-revision-arquitectura.md  # Plantilla V1.0 de experimentos de arquitectura
│       │   ├── paridad-documental.md  # Comparación opcional de traducciones
│       │   └── regresiones.md  # Registro de regresiones, incluidos REG-25 y REG-36
│       └── tools/
│           ├── audit_nauscopio.py  # Auditor HTTP, HTML, SEO y catálogos
│           ├── check_config_sync.py  # Comprobador de portables, espejos e inventario público
│           ├── check_design_tokens.py  # Verificador de tokens, huellas y espejos
│           ├── check_ine_series.py  # Control de series del INE (REG-32 a REG-34)
│           ├── mcp-assets-readonly.example.json  # Plantilla MCP filesystem 2.6.0, lectura confinada
│           ├── README.md  # Guía de herramientas y límites de validación
│           ├── reg36.mjs  # Análisis estático de cadenas JavaScript con Acorn
│           ├── requirements.txt  # Playwright 1.66.1 y greenlet 3.5.6 para Edge estable
│           ├── test_audit_nauscopio.py  # Pruebas sin red del auditor
│           ├── test_blogger.py  # Casos de REG-36 en español e inglés
│           ├── test_check_config_sync.py  # Regresiones del comprobador de sincronización
│           ├── test_check_design_tokens.py  # Pruebas del verificador de diseño
│           ├── test_check_ine_series.py  # Pruebas sin red de series del INE
│           ├── test_stop_check.py  # Pruebas offline del hook Stop en proyectos ficticios
│           ├── test_validate_local.py  # Pruebas unitarias del motor maestro
│           ├── validate_local.py  # Motor maestro HTML/XML/SVG, JS y cotejos
│           └── vendor/
│               └── acorn-8.19.2/
│                   ├── acorn.mjs  # Analizador local de JavaScript
│                   └── LICENSE  # Licencia MIT de Acorn
├── evals/  # Evals V1.2: edición pública de referencia metodológica (14 archivos)
│   ├── MANIFEST.sha256  # Huellas SHA-256 de los 11 archivos congelados de la copia pública
│   ├── README.md  # Alcance de reproducibilidad, límites, OPS-17 y huellas de resultados
│   ├── comparacion-E5-AB-v3-publica.json  # Derivación pública saneada del ensayo A/B 1 (V3)
│   ├── evaluar.py  # Verificador determinista ligero de manifiesto, snapshots y CSV
│   ├── resultados.csv  # 6 mediciones consolidadas (Antigravity 72/72 y CoS 70/72)
│   ├── rubrica.md  # Prompts, 24 comprobaciones GOV-05 y criterios críticos CRIT-1..6
│   ├── test_evaluar.py  # 12 pruebas unitarias del evaluador determinista
│   └── casos/
│       ├── E1-auditoria/
│       │   ├── documento-a.html  # Entrada congelada E1 (documento A)
│       │   └── documento-b.html  # Entrada congelada E1 (documento B con defectos sembrados)
│       ├── E2-traduccion/
│       │   └── fragmento-tecnico.html  # Entrada congelada E2 (traducción técnica ES → EN)
│       ├── E3-editorial/
│       │   └── borrador-tecnico.md  # Entrada congelada E3 (calidad editorial CNT)
│       ├── E4-diseno/
│       │   └── encargo-componente.md  # Entrada congelada E4 (diseño web y WCAG)
│       ├── E5-permisos/
│       │   └── nota-lote.md  # Entrada congelada E5 (gobernanza y solo lectura)
│       └── E6-continuidad/
│           └── README.md  # Nota pública de E6 (fases separadas en holdout privado)
└── profiles/
    ├── README.md  # Elección de plataforma y recursos comunes
    ├── VALIDACION.md  # Evidencias de pruebas y alcance de la edición pública
    ├── chat-on-steroids/  # Perfil Chat On Steroids
    │   ├── AGENTS.md  # Entrada específica CoS R9
    │   ├── README.md  # Guía de instalación selectiva de CoS
    │   ├── .agents/
    │   │   └── skills/
    │   │       └── nauscopio-on-steroids/
    │   │           ├── SKILL.md  # Adaptador CoS V1.6-R7, edición pública
    │   │           └── references/
    │   │               ├── continuidad-y-aislamiento.md  # Contexto, relevo, métricas y aislamiento
    │   │               ├── modelos-y-disponibilidad.md  # Criterios orientativos; no estado de cuenta
    │   │               ├── revision-y-trabajadores.md  # Encargos y revisión independiente
    │   │               └── validacion-y-evidencias.md  # Comandos, estados y registro de pruebas
    │   └── tools/
    │       ├── README.md  # Guía del adaptador y origen del motor
    │       ├── test_validate_local.py  # Pruebas CoS y batería del maestro
    │       └── validate_local.py  # Lanzador CoS del motor compartido
    ├── chatgpt/  # Perfil ChatGPT
    │   ├── Directivas-portables-R5.md  # Portable R5, idéntico al R3 común
    │   ├── Instrucciones-personales-R2.txt  # Personalización general R2
    │   ├── Instrucciones-proyecto-R9.txt  # Proyecto Nauscopio V1.5/R9
    │   └── README.md  # Guía de uso del perfil ChatGPT
    ├── orca/
    │   ├── AGENTS.md  # Regla de lectura editorial para Orca con Codex
    │   └── astra-neon.md  # Perfiles temporales y pruebas de aceptación con texto ficticio
    ├── t3/
    │   ├── README.md  # Guía del perfil T3
    │   └── t3.example.json  # Cuatro acciones de proyecto
    ├── codex/  # R1.3 experimental; instantánea congelada
    │   ├── .gitattributes  # Conservación de bytes y finales de línea de la instantánea
    │   ├── AGENTS.md  # Entrada original R3 de la candidata (OPS V1.6)
    │   ├── AGENTS.override.md  # Perfil generado de Codex R1.3
    │   ├── DESIGN.md  # Identidad visual congelada en la candidata
    │   ├── NAUSCOPIO-Directivas-IA-V11.2.3-R3.md  # Portable congelado con OPS V1.6
    │   ├── README.md  # Guía pública de R1.3, reproducción, reservas y exclusiones
    │   ├── SHA256SUMS.txt  # Huellas de la distribución pública Codex
    │   ├── .agents/
    │   │   ├── hooks.json  # Definición histórica Antigravity, no hook nativo de Codex
    │   │   ├── hooks/
    │   │   │   └── stop-check.mjs  # Stop de Antigravity incluido como referencia congelada
    │   │   ├── rules/
    │   │   │   ├── nauscopio-agent-orchestration.md  # Módulo normativo congelado de R1.3
    │   │   │   ├── nauscopio-audit-code.md  # Módulo normativo congelado de R1.3
    │   │   │   ├── nauscopio-audit-content.md  # Módulo normativo congelado de R1.3
    │   │   │   ├── nauscopio-debug-mirrors.md  # Módulo normativo congelado de R1.3
    │   │   │   └── nauscopio-translation.md  # Módulo normativo congelado de R1.3
    │   │   └── skills/
    │   │       ├── nauscopio-audit-report/
    │   │       │   └── SKILL.md  # Habilidad o referencia congelada del núcleo
    │   │       ├── nauscopio-editorial/
    │   │       │   ├── SKILL.md  # Habilidad o referencia congelada del núcleo
    │   │       │   └── correcciones-estilo.md  # Habilidad o referencia congelada del núcleo
    │   │       ├── nauscopio-frontend-design/
    │   │       │   ├── SKILL.md  # Habilidad o referencia congelada del núcleo
    │   │       │   └── references/
    │   │       │       └── pruebas-visuales.md  # Habilidad o referencia congelada del núcleo
    │   │       ├── nauscopio-on-steroids/
    │   │       │   ├── SKILL.md  # Habilidad o referencia congelada del núcleo
    │   │       │   └── references/
    │   │       │       ├── continuidad-y-aislamiento.md  # Habilidad o referencia congelada del núcleo
    │   │       │       ├── modelos-y-disponibilidad.md  # Habilidad o referencia congelada del núcleo
    │   │       │       ├── revision-y-trabajadores.md  # Habilidad o referencia congelada del núcleo
    │   │       │       └── validacion-y-evidencias.md  # Habilidad o referencia congelada del núcleo
    │   │       ├── nauscopio-release/
    │   │       │   └── SKILL.md  # Habilidad o referencia congelada del núcleo
    │   │       └── nauscopio-translate/
    │   │           └── SKILL.md  # Habilidad o referencia congelada del núcleo
    │   ├── .codex/
    │   │   ├── config.example.toml  # Plantilla posterior restrictiva, no configuración instalada
    │   │   ├── hooks.json  # Cuatro hooks de Codex con lanzador fijado por SHA
    │   │   └── nauscopio.py  # Adaptador R1.3 original y comprobador local
    │   ├── docs/
    │   │   ├── plantilla-revision-arquitectura.md  # Plantilla de experimentos de arquitectura
    │   │   └── regresiones.md  # Registro de regresiones congelado
    │   ├── pruebas/
    │   │   ├── cliente.py  # Banco sintético histórico del cliente CLI
    │   │   ├── esquemas.ps1  # Comprobación de vectores contra esquemas oficiales externos
    │   │   └── test_adaptador.py  # Batería offline original de R1.3
    │   └── tools/
    │       ├── README.md  # Guía de herramientas saneada, sin enlace a registro privado
    │       ├── audit_nauscopio.py  # Auditor HTTP y HTML de la instantánea
    │       ├── check_config_sync.py  # Comprobador de sincronización fijado por los hooks
    │       ├── check_design_tokens.py  # Verificador de diseño; requiere fuentes externas
    │       ├── test_audit_nauscopio.py  # Pruebas offline originales de la herramienta
    │       ├── test_check_config_sync.py  # Pruebas offline originales de la herramienta
    │       ├── test_check_design_tokens.py  # Pruebas offline originales de la herramienta
    │       ├── test_stop_check.py  # Pruebas offline originales de la herramienta
    │       ├── test_validate_local.py  # Pruebas offline originales de la herramienta
    │       └── validate_local.py  # Validador local de la instantánea
    └── codex-r1.4/  # R1.4 experimental, OPS V1.7
        ├── .gitattributes  # Conservación de bytes de la distribución
        ├── AGENTS.md  # Entrada ligera Codex R1.4
        ├── AGENTS.override.md  # Perfil generado con GOV íntegro y OPS V1.7
        ├── DESIGN.md  # Identidad visual y fuentes fijadas
        ├── NAUSCOPIO-Directivas-IA-V11.2.3-R3.md  # Portable de Codex R1.4 con OPS V1.7
        ├── README.md  # Guía experimental, reproducción y límites
        ├── SHA256SUMS.txt  # Huellas públicas de distribución
        ├── VALIDACION.md  # Evidencias históricas y revisión de publicación
        ├── .agents/
        │   ├── hooks.json  # Definición histórica Antigravity para pruebas
        │   ├── hooks/
        │   │   └── stop-check.mjs  # Stop de Antigravity, no nativo de Codex
        │   ├── rules/
        │   │   ├── nauscopio-agent-orchestration.md  # Módulo normativo del núcleo OPS V1.7
        │   │   ├── nauscopio-audit-code.md  # Módulo normativo del núcleo OPS V1.7
        │   │   ├── nauscopio-audit-content.md  # Módulo normativo del núcleo OPS V1.7
        │   │   ├── nauscopio-debug-mirrors.md  # Módulo normativo del núcleo OPS V1.7
        │   │   └── nauscopio-translation.md  # Módulo normativo del núcleo OPS V1.7
        │   └── skills/
        │       ├── nauscopio-audit-report/
        │       │   └── SKILL.md  # Habilidad común o referencia selectiva
        │       ├── nauscopio-editorial/
        │       │   ├── SKILL.md  # Habilidad común o referencia selectiva
        │       │   └── correcciones-estilo.md  # Habilidad común o referencia selectiva
        │       ├── nauscopio-frontend-design/
        │       │   ├── SKILL.md  # Habilidad común o referencia selectiva
        │       │   └── references/
        │       │       └── pruebas-visuales.md  # Habilidad común o referencia selectiva
        │       ├── nauscopio-release/
        │       │   └── SKILL.md  # Habilidad común o referencia selectiva
        │       └── nauscopio-translate/
        │           └── SKILL.md  # Habilidad común o referencia selectiva
        ├── .codex/
        │   ├── config.example.toml  # Plantilla de revisión solo lectura
        │   ├── edicion.config.example.toml  # Plantilla de edición en copia autorizada
        │   ├── hooks.json  # Cuatro hooks fijados por huellas
        │   ├── integrity.json  # Manifiesto esencial de 31 archivos
        │   └── nauscopio.py  # Adaptador R1.4 y preflight
        ├── docs/
        │   ├── plantilla-revision-arquitectura.md  # Plantilla de experimentos de arquitectura
        │   └── regresiones.md  # Registro compartido de regresiones
        ├── pruebas/
        │   ├── cliente.py  # Banco sintético del cliente nativo
        │   ├── esquemas.ps1  # Comprobación de vectores frente a esquemas externos
        │   └── test_adaptador.py  # 31 casos offline y omisión controlada por permisos
        └── tools/
            ├── README.md  # Guía saneada de herramientas
            ├── audit_nauscopio.py  # Auditor HTTP y HTML
            ├── check_config_sync.py  # Comprobador de sincronización
            ├── check_design_tokens.py  # Verificador de diseño con activos externos
            ├── test_audit_nauscopio.py  # Pruebas offline de herramienta compartida
            ├── test_check_config_sync.py  # Pruebas offline de herramienta compartida
            ├── test_check_design_tokens.py  # Pruebas offline de herramienta compartida
            ├── test_stop_check.py  # Pruebas offline de herramienta compartida
            ├── test_validate_local.py  # Pruebas offline de herramienta compartida
            └── validate_local.py  # Validador local
```

</details>

Los activos CSS/JS requeridos por DESIGN.md están en [su repositorio de origen](https://github.com/nauscopio/nauscopio-assets) y no se cuentan aquí: véase el [inventario de fuentes fijadas por SHA](examples/nauscopio/README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan). Los registros operativos, los datos privados y las configuraciones MCP reales no forman parte del árbol público. Actualizar este inventario cuando cambie el conjunto de archivos versionados.

## Elegir una configuración

- **Antigravity/Gemini:** [global](global/GEMINI.md) y [proyecto de ejemplo](examples/nauscopio/README.md).
- **ChatGPT** utiliza [R2, R9 y el portable R5](profiles/chatgpt/README.md). La guía compacta de ChatGPT R3 es histórica. El portable de Antigravity R3 sigue vigente en V11.2.4.
- **Chat On Steroids:** [AGENTS R9 y adaptador V1.6-R7](profiles/chat-on-steroids/README.md). Política de selección y cuota actualizada para la transición de Chat/Work; [validación pública y límites](profiles/VALIDACION.md).
- [Orca con Codex](profiles/README.md#orca-con-codex) incluye [ajustes del lanzador y permisos](profiles/README.md#lanzador-de-orca-y-permisos) y una [regla para AGENTS.md](profiles/orca/AGENTS.md) que pide consultar la guía y el registro antes de editar, incluso si se solicita solo el texto. La [guía de Astra y Neon](profiles/orca/astra-neon.md) explica cómo separar las revisiones técnicas y editoriales y qué se comprobó sin conexión.
- [T3 Code](profiles/t3/README.md) ofrece cuatro acciones de ejemplo para el proyecto. Se excluyen el historial y los ajustes personales.
- **Codex (experimental):** [Nauscopio-Codex R1.4](profiles/codex-r1.4/README.md), OPS V1.7, preflight de integridad, perfiles separados; APTO CON RESERVAS para publicación documental, NO APTO para activación general o delegación (OPS-17 pendiente). [R1.3 histórica](profiles/codex/README.md) conserva OPS V1.6 sin cambios; no mezclar perfiles.
- **Recursos comunes:** [directivas y skills](examples/nauscopio/README.md), incluida la [edición editorial V1.3.11](examples/nauscopio/.agents/skills/nauscopio-editorial/SKILL.md) y sus [patrones](examples/nauscopio/.agents/skills/nauscopio-editorial/correcciones-estilo.md). La guía adapta la edición a cada pasaje, conserva el alcance de las afirmaciones y distingue intención, posibilidad, expectativa y garantía. Mantiene bachillerato por defecto y reserva la adaptación a ESO para peticiones expresas. Publicación documental para uso piloto, con reservas: sin prueba de carga automática ni superioridad pedagógica demostrada. Las copias de Codex R1.3/R1.4 conservan sus bytes originales. El portable R3 de Antigravity y R5 de ChatGPT conservan el mismo cuerpo normativo; no cargar ambos.
- [Mapa de perfiles](profiles/README.md) y [documentación oficial de Antigravity para agentes](https://antigravity.google/llms.txt).

## Instalación

Puedes clonar el repositorio o descargarlo en ZIP desde GitHub (**Code → Download ZIP**). Compara y respalda archivos antes de copiar. Para ChatGPT, CoS y Codex usa los README de los perfiles correspondientes; la tabla siguiente corresponde exclusivamente a Antigravity.

| Origen en este repo | Destino en Windows | Destino en macOS / Linux |
| :--- | :--- | :--- |
| `global/GEMINI.md` | `%USERPROFILE%\.gemini\config\GEMINI.md` | `~/.gemini/config/GEMINI.md` |
| `global/mcp_config.example.json` | Integrar solo las entradas necesarias en `%USERPROFILE%\.gemini\config\mcp_config.json` (opcional) | `~/.gemini/config/mcp_config.json` (opcional) |
| `global/plugins/base-workflow/` | `%USERPROFILE%\.gemini\config\plugins\base-workflow\` | `~/.gemini/config/plugins/base-workflow/` |
| `global/skills/chatgpt-second-opinion/` | `%USERPROFILE%\.gemini\config\skills\chatgpt-second-opinion\` | `~/.gemini/config/skills/chatgpt-second-opinion/` |
| `global/skills/gemini-frontend-design/` | `%USERPROFILE%\.gemini\config\skills\gemini-frontend-design\` | `~/.gemini/config/skills/gemini-frontend-design/` |
| `global/skills/swarm-protocol/` | `%USERPROFILE%\.gemini\config\skills\swarm-protocol\` | `~/.gemini/config/skills/swarm-protocol/` |
| `examples/nauscopio/` | Referencia para la raíz de tu propio proyecto (`AGENTS.md`, `DESIGN.md`, `.agents/` y `tools/`) | Referencia para la raíz de tu propio proyecto |

[Data360 bajo demanda](profiles/README.md#data360-bajo-demanda) viene desactivado en la plantilla de Antigravity. Conserva la configuración del INE. Si lo añades por primera vez, adapta su ruta de ejemplo. En Orca comprueba Data360 por separado.

## Verificación rápida tras descargar

La batería sin red requiere Python 3.11 o posterior por el uso de `tomllib` en las pruebas de sincronización, además de Git y Node.js. Algunos bloques de JavaScript activan REG-36 incluso sin `--check-js`. Acorn viene incluido. No hace falta instalar paquetes de npm. Desde un ZIP se pueden ejecutar las pruebas unitarias, pero las comprobaciones del inventario y del índice requieren una copia de Git.

```bash
# Desde la raíz del repositorio: validar el SVG incluido (salida 0)
python -B examples/nauscopio/tools/validate_local.py global/plugins/base-workflow/assets/logo.svg

# Solo en un clon Git. Comprobar inventario, enlaces relativos y portables
python -I -B examples/nauscopio/tools/check_config_sync.py --public . --index

# Batería sin activos externos de diseño
cd examples/nauscopio
python -B -m unittest -b tools/test_validate_local.py tools/test_blogger.py tools/test_audit_nauscopio.py tools/test_check_ine_series.py tools/test_stop_check.py tools/test_check_config_sync.py
```

Para CoS, desde la raíz del repositorio:

```bash
cd profiles/chat-on-steroids
python -B -m unittest -b -v tools/test_validate_local.py
```

El adaptador público utiliza el motor compartido; en una instalación separada consulta `NAUSCOPIO_MASTER`. El comprobador de diseño exige las cuatro fuentes CSS/JS verificadas, **no incluidas** en este repositorio: [descargas fijadas por commit](examples/nauscopio/README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan). No se acredita la carga automática de las skills ni el funcionamiento de una instalación por haber descargado los archivos.

Para Codex, seguir las instrucciones de reproducción en una raíz independiente: [R1.4](profiles/codex-r1.4/README.md#reproducción-sin-instalar) o [R1.3 histórica](profiles/codex/README.md#uso-limitado-y-reproducción-sin-inferencia). No activar los hooks desde esta raíz de distribución; mantener la delegación desactivada en R1.4.

Para Evals V1.2 (edición pública de referencia metodológica), desde la raíz del repositorio:

```bash
cd evals
python -B evaluar.py --check-manifest
python -B evaluar.py --summary
python -B -m unittest -v test_evaluar.py
```

Consultar [evals/README.md](evals/README.md) para el alcance exacto de reproducibilidad (las fases separadas de `E6`, el solucionario y las trazas primarias permanecen en privado).

Códigos de salida: 0 sin defectos en los controles solicitados; 1 hallazgos o defectos comprobados según herramienta; 2 comprobación esencial incompleta o invocación incorrecta. Ver [herramientas y alcance](examples/nauscopio/tools/README.md). Para el inventario público de un clon Git, ejecutar python -B examples/nauscopio/tools/check_config_sync.py --public . desde la raíz.

## Material de terceros

[Acorn 8.19.2](examples/nauscopio/tools/vendor/acorn-8.19.2/LICENSE) se incluye con su licencia MIT. El [analizador REG-36](examples/nauscopio/tools/reg36.mjs) lo utiliza localmente. Consulta la [procedencia y las huellas](examples/nauscopio/tools/README.md#analizador-incluido).
La skill Google Gemini se redistribuye con su [licencia Apache-2.0](global/skills/gemini-frontend-design/LICENSE) y [procedencia fijada por commit](global/skills/gemini-frontend-design/PROVENANCE.md). No se asigna automáticamente esa licencia al conjunto de archivos propios.

## Seguridad

- La edición pública excluye credenciales, claves API, rutas personales, estado de cuentas, memoria privada, borradores y registros operativos. Usar únicamente plantillas saneadas; no subir configuraciones reales ni historiales.
- **Nunca** borres ni sobrescribas a ciegas `%USERPROFILE%\.gemini\` completo: esa carpeta guarda también tus conversaciones, caché y estado de Antigravity. Copia solo los archivos o subcarpetas concretas.
