# Plantilla opcional de revisión de arquitectura · V1.0

Usar cuando haya un problema medible o una decisión de diseño que merezca un experimento. Aplicar OPS-02, OPS-10 y OPS-15. Definir el alcance y trabajar sobre copias de prueba.

## 1. Pregunta y punto de partida

- Problema, efecto observable y alcance.
- Versión de referencia, entorno y procedimiento actual.
- Funciones que deben conservarse, restricciones y decisiones previas que cabe reconsiderar.
- Pruebas comunes, mejora mínima que justificaría el cambio y límite de tiempo o intentos.

## 2. Alternativas

| Opción | Qué se conserva o cambia | Hipótesis que se quiere comprobar |
| --- | --- | --- |
| Solución actual | | |
| Mejora incremental | | |
| Rediseño, si aporta una ventaja plausible | | |

Comprueba primero si se puede eliminar el paso costoso o reutilizar una herramienta existente. Para cada alternativa, estima el esfuerzo de migración, mantenimiento y vuelta atrás.

## 3. Experimento y decisión

Ejecuta las mismas pruebas con entradas y condiciones comparables. Registra versión, riesgo, prueba, resultado y evidencia. Indica qué sigue siendo una hipótesis. Decide si conviene conservar la solución actual, adoptar una mejora o ampliar el experimento. Si propones migrar, indica cómo comprobar la equivalencia y restaurar el estado anterior.

## Ejemplo · Validación bilingüe

En una pareja ES–EN identificada por versión, compara la revisión actual con otra que aproveche los validadores existentes para contrastar cifras, anclas y metadatos. Usa también copias con fallos deliberados y una pareja de control revisada. Registra tiempo por pareja validada, fallos detectados, fallos omitidos y falsas alarmas. Mantén el cotejo del significado. Por ejemplo, verifica que una cifra siga asociada al mismo concepto y periodo en ambos idiomas.
