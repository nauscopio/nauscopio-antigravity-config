---
name: nauscopio-translate
description: Traducir o sincronizar informes Nauscopio por bloques, con reconstrucción centralizada y validación TRA. Activar para ES/EN/CAT u otros idiomas.
---

# Flujo de traducción Nauscopio

Leer AGENTS.md y GOV/COD/CNT/TRA/OPS. TRA define las once fases y sus criterios; esta skill organiza su ejecución, sin sustituirlas.

1. Preparar: identificar original validado, versión, idioma destino, URL propia y espejo, alcance y permisos. Leer README y regresiones pertinentes. Si falta un dato no esencial, documentar supuesto.
2. Inventariar y extraer: preservar original; listar secciones, anexos, tablas, figuras, IDs, anclas, metadatos, textos visibles, SVG, atributos accesibles y cadenas de interfaz. Separar código protegido de textos; registrar cobertura por bloque.
3. Segmentar y traducir: asignar bloques sin solape; cada trabajador devuelve fragmentos o mapeo de textos con IDs originales, nunca modifica el HTML central. Mantener cifras, fórmulas, fuentes, evidencia y estilo bachillerato. Si agente único, procesar secuencialmente.
4. Reconstruir y localizar: un solo escritor ensambla candidato completo; aplicar TRA-03/04, orden alfabético del glosario, idioma raíz, navegación, JSON-LD, mensajes JS, notación, etiquetas SVG. No modificar tema ni activos globales.
5. Validar: comparar inventario y estructura, sintaxis, IDs/anclas/ARIA, valores, geometría, enlaces y peso; cotejar semántica bloque por bloque. Probar visualización, impresión y controles según TRA-05; comprobar que scripts compartidos no restauren idioma original.
6. Verificar: revisión independiente según OPS-04/17; privacidad GOV-10/REG-25 en textos, anexos, imágenes y metadatos; registrar hallazgos y resolver dentro del alcance. No confundir recuentos con traducción correcta.
7. Entregar HTML versionado, registro de cobertura, pruebas y pendientes. Si incompleto, marcar parcial. No publicar.

## Ejecución dinámica opcional

En Antigravity, solicitar /run-workflow con este procedimiento. Revisar el script generado antes de aprobar: inventario primero, traducción paralela solo de fragmentos independientes, ensamblaje único, validación y revisión secuenciales. No permitir escritura concurrente, instalación ni publicación. En otras plataformas aplicar los mismos pasos con herramientas disponibles. No afirmar que se ejecutó el flujo si solo se leyó esta skill.

Incluye en la matriz de paridad los casos funcionales de TRA-05 y REG-36. Conserva entradas, resultados y diferencias justificadas por idioma.
