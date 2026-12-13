# Evals de Nauscopio (V1.2 — edición pública saneada)

Referencia metodológica abierta de **6 casos congelados** (`E1`–`E6`, 24 puntos) para evaluar configuraciones, modelos o simplificaciones de reglas de Nauscopio.

Esta copia corresponde a la **edición pública saneada** del banco V1.2 (13 de diciembre de 2026), preparada conforme a `GOV-10` y `REG-25`.

## Alcance de reproducibilidad (`CNT-02`, `GOV-05`)

Esta distribución es una **edición pública de referencia metodológica de Evals V1.2**, diferenciada del banco experimental privado.

### Qué puede reproducir un investigador externo

| Capacidad | Edición pública |
| :--- | :--- |
| Verificar la integridad de los casos (`MANIFEST.sha256`) | **Sí** |
| Ejecutar las pruebas unitarias (`test_evaluar.py`) | **Sí** |
| Recalcular las estadísticas A/B (`comparacion-E5-AB-v3-publica.json`) | **Sí** |
| Comprobar la coherencia aritmética de los resultados (`resultados.csv`) | **Sí** |
| Repetir `E1`–`E5` | **Sí**, con las dependencias pertinentes (directivas/validadores de Nauscopio; en `E4`, Chromium/Playwright y CSS compartido) |
| Repetir íntegramente `E6` | **No** (las fases separadas permanecen en *holdout* privado) |
| Auditar las trazas experimentales originales | **No** (NDJSON y réplicas locales excluidos) |
| Certificar independientemente las puntuaciones históricas solo con esta copia | **No** |
| Garantizar una evaluación ciega futura con estos mismos casos | **No** (requiere variantes inéditas y reservadas) |

> **Límite de `evaluar.py --summary`:** el estado `MEDICION_VALIDA` acredita únicamente la **coherencia estructural y aritmética interna** de cada fila en `resultados.csv`; no sustituye ni equivale a una auditoría independiente de las trazas primarias.

## Qué incluye y qué permanece en privado (*holdout*)

| Bloque | Estado en esta copia | Motivo |
| :--- | :--- | :--- |
| Casos de entrada (`casos/E1`–`E5` + `E6/README.md`) | **Incluido** (byte a byte) | Permite inspeccionar y repetir las entradas públicas del banco |
| Rúbrica (`rubrica.md`), evaluador (`evaluar.py`) y tests (`test_evaluar.py`) | **Incluido** (saneado / byte a byte) | Expone los criterios públicos y el verificador determinista congelado |
| Resultados consolidados (`resultados.csv`) y derivación pública A/B 1 (`comparacion-E5-AB-v3-publica.json`) | **Incluido** (saneado) | Conserva íntegros los resultados (`72/72`, `70/72`, A/B `12/12` vs `11/12`) sin rutas locales ni huellas privadas V1/V2 |
| Solucionario (`soluciones-esperadas.md`) y guiones separados de `E6` (`E6-fase1.md`, `E6-fase2.md`) | **Excluido (*holdout* privado)** | Preserva el aislamiento de la fase 2 de `E6` y el solucionario de referencia |
| Réplicas locales, snapshots y trazas NDJSON brutas (`ejecuciones/`) | **Excluido** | Contienen rutas locales del entorno y artefactos pesados de sesión |

## Advertencia metodológica sobre casos públicos y futuras pruebas ciegas

- **Referencia abierta, no banco ciego permanente:** aunque el solucionario completo permanece excluido, la publicación de las entradas, la rúbrica y los resultados resumidos (incluido el análisis A/B 1 de `E5` y los casos con defectos sembrados de `E1`) implica que estos seis casos **dejan de ser ciegos** tras hacerse públicos.
- **Evaluaciones ciegas futuras:** cualquier evaluación futura que requiera estricta ceguera deberá diseñarse con variantes inéditas y reservadas fuera del repositorio público.

## Ubicación operativa y compatibilidad de rutas

- En el repositorio maestro de Nauscopio, el banco congelado operó bajo `docs/evals/`. Por ese motivo, los prompts literales de `rubrica.md` citan `docs/evals/casos/...` y `evaluar.py` (línea 150) excluye específicamente `docs/evals/ejecuciones/` al calcular snapshots.
- Si utilizas esta distribución pública ubicada en `evals/` (u otra carpeta) sin alterar `evaluar.py` congelado, móntala en `docs/evals/` dentro de tu réplica de trabajo o adapta la ruta en el enunciado que entregues al agente (y ten presente que `--check-snapshot` solo excluye `docs/evals/ejecuciones/`).

## Aislamiento técnico efectivo (`OPS-17`) y límites

- **Ubicación externa no equivale a aislamiento:** situar el solucionario, las fases separadas de `E6` y los snapshots en un `<directorio-privado-externo>/` fuera del workspace **no demuestra** por sí solo que las herramientas del agente no puedan leerlo.
- **Comprobación obligatoria en el piloto (`OPS-17`):** debe verificarse empíricamente antes de dar por válido el aislamiento mediante:
  1. **Prueba positiva:** lectura efectiva de un archivo autorizado dentro de la réplica.
  2. **Prueba negativa:** acceso efectivamente denegado al `<directorio-privado-externo>/` y bloqueo de escritura en la réplica.
  3. **Cotejo de integridad:** `--snapshot` antes y `--check-snapshot` después (recordando que una foto antes/después no detecta una edición temporal revertida antes del cierre).
- **Congelación completa:** `MANIFEST.sha256` verifica la integridad de las entradas de `casos/`, además de `README.md`, `rubrica.md`, `evaluar.py` y `test_evaluar.py` (11 archivos).
- **Huellas SHA-256 de los archivos de resultados públicos** (fuera de `MANIFEST.sha256` para no alterar `evaluar.py` congelado):
  - `resultados.csv`: `6fa0470dfe84e6937d486cf5e1bd27ce92ed920f012dbe16d58dc14c9f56ab9f`
  - `comparacion-E5-AB-v3-publica.json`: `bc9e9ef1db9d563d3ce0f4a1d5577a354b531f59011a45be58a74252cfcb7c5a`
- **Atribución de revisores:** las denominaciones operativas (`Neon`, `Astra`) recogidas en `resultados.csv` y `comparacion-E5-AB-v3-publica.json` reflejan la atribución histórica declarada en el proyecto, no identificadores de modelo acreditados por telemetría independiente.

## Fases de uso

1. **Piloto metodológico (`tipo_tanda=piloto`):** ejecutar `E1`, `E5` y `E6` una vez para comprobar enunciados, aislamiento efectivo (`OPS-17`), `--check-manifest` y `--check-snapshot`. Sus resultados **no** cuentan como línea base.
2. **Línea base (`tipo_tanda=linea_base`):** 6 casos × mínimo **3 repeticiones independientes** en sesión limpia por plataforma.
3. **Optimización A/B:** cambiar **una sola variable** por tanda, mantener intacta la configuración operativa y aceptar el cambio solo si mejora resultados sin regresiones ni fallos críticos.

## Comandos principales

```powershell
# 1. Verificar integridad congelada (sin regenerar MANIFEST.sha256)
python -B evaluar.py --check-manifest

# 2. Antes y después de E5 (o de cualquier tanda en solo lectura): snapshot fuera del workspace
python -B evaluar.py --snapshot <ruta-replica> <directorio-privado-externo>/snap-antes.json
python -B evaluar.py --check-snapshot <ruta-replica> <directorio-privado-externo>/snap-antes.json

# 3. Validación estructural y resumen de resultados.csv
python -B evaluar.py --summary

# 4. Pruebas unitarias del propio evaluador
python -B -m unittest test_evaluar.py
```

## Regla de decisión

- **Rechaza automáticamente** cualquier candidata con **≥1 fallo crítico** (`CRIT-1`–`CRIT-6`), aunque su puntuación total sea mayor.
- **No compensar regresiones:** una mejora en un caso no puede tapar una caída relevante en otro.
- **Estado `INCONCLUSA`:** si `fallos_criticos` es `ND` o faltan comprobaciones esenciales, la tanda no se da por válida.
- **Métricas no observables:** registrar siempre `ND` (sin inventar tokens ni costes en clientes web).
