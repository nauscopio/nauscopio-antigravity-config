# Paridad documental de HTML bilingüe

En la distribución V11.2.4 R3, desde `examples/nauscopio/`, con los nombres de las dos ediciones adaptados a sus rutas, se puede ejecutar una de estas órdenes.

~~~powershell
python -I -B tools/validate_local.py es.html --pair en.html --strict-pair
python -I -B tools/validate_local.py es.html --pair en.html --pair-numbers
~~~

Ambas conservan los controles individuales y la comparación básica. Sin opciones nuevas, se mantiene el comportamiento anterior. Se puede combinar con `--base` del idioma principal y `--check-js`. La interfaz Python admite `compare_pair(..., strict_pair=True)` o `pair_numbers=True`.

## Alcance

- `--pair-numbers` compara cifras en orden por bloques, con signos, exponentes y una selección de unidades y monedas. Normaliza punto decimal en inglés, coma en español, catalán y alemán, agrupaciones de millares y ceros decimales finales. No convierte unidades. Una página que cambie de 10 W a 90 W debe dar salida 1, mientras que 1.234,50 € y €1,234.5 deben coincidir.
- `--strict-pair` incluye el control numérico. Compara secuencias de secciones, párrafos, listas, desplegables y figuras, estructura de tablas, celdas vacías, tipos de cabecera y extensiones de celdas. Revisa atributos geométricos SVG, fórmulas marcadas mediante MathML o clases como formula y ecuaciones simples de bloque. Compara anclas internas, citas, DOI y enlaces en bibliografías identificables por sus atributos.
- Para informes estrictos se exige una versión en JSON-LD y una versión visible con prefijo V en cabecera o .badge y en footer. Las tres deben concordar en cada idioma. En otras plantillas puede convenir la opción exclusivamente numérica.

El diagnóstico indica la primera diferencia por categoría, posición y líneas disponibles en ambos archivos. La salida 0 significa que pasaron los controles solicitados, 1 señala diferencias o defectos y 2 indica una comprobación incompleta o argumentos incorrectos cuando no hay un defecto probado.

## Interpretación y límites

Revisar las diferencias antes de editar. Reordenar un glosario, localizar una referencia, mover etiquetas SVG o cambiar el formato de una ecuación puede provocar avisos con salida 1. Una coincidencia no acredita traducción, veracidad, equivalencia matemática, cobertura de unidades arbitrarias ni funcionamiento en Blogger. No se evalúan scripts del candidato ni se descargan referencias. Las dos ediciones pueden compartir el mismo error.

## Criterios de comparación

Con REG-38, `<span>10 W</span><p>7 W</p>` mantiene ese orden tanto si se escribe `<body>` como si se omite. El control numérico avisa si se intercambian los valores, se cambia una unidad o se altera una cantidad en el título accesible de un SVG. El título de la página queda fuera de este recuento. Consulta el [caso de prueba](regresiones.md).

Los saltos `br` separan cifras. Se incluyen cabeceras, pies, celdas con contenido anidado y paneles que se pueden desplegar. Para acreditar versiones visibles se descartan `hidden` y los estilos en línea reconocidos de ocultación. Una insignia del pie no acredita la cabecera. El análisis estático no calcula CSS ni ejecuta JavaScript.

Se comparan la estructura y los textos de MathML, el contenido de fórmulas marcadas y los enlaces de entradas bibliográficas. En una ecuación simple seguida de una explicación se intenta separar la primera expresión. Cuando hay prosa traducida dentro de la expresión se pueden cotejar solo los operadores y las cifras. Marcar las fórmulas con `class="formula"` para comparar el texto matemático completo.

Se reconocen algunos epígrafes, escalas de millones y grafías monetarias. En párrafos puede cambiar de posición un importe único junto al primer año. La interpretación de décadas escritas requiere varias fechas del mismo siglo y puede generar avisos. Escribir un espacio antes de la unidad de segundos evita confundirla con una década en inglés. Revisar siempre fechas, unidades, correspondencia entre cantidades y términos traducidos.

## Qué añade REG-39

Con `--pair-numbers` y `--strict-pair`, el validador distingue los exponentes de las llamadas de nota, conserva el signo de las cantidades monetarias y sigue el orden de lectura cuando se intercalan cifras y párrafos. Compara los decimales sin redondearlos. Una nota numérica enlazada se contrasta junto a la medida a la que acompaña.

| Español | Inglés | Resultado esperado |
| --- | --- | --- |
| `10 km<sup>2</sup>` | `10 km²` | Coinciden. |
| `1,001` | `1.0010` | Coinciden. |
| `−10 €` | `€-10` | Coinciden. |
| `10<sup>−3</sup>` | `10<sup>+3</sup>` | Difiere el exponente. |
| `€−10` | `$−10` | Difiere la moneda. |
| `1,001` | `1.002` | Difiere la cantidad. |

En modo estricto se examina también la expresión que rodea a una fórmula en línea. En `P = <span class="formula">V</span> × I`, cambiar `×` por `/` debe producir un aviso de fórmula. El modo numérico por sí solo deja pasar ese cambio de operador. El modo básico conserva su comportamiento anterior.

Consulta las [pruebas de REG-39](regresiones.md#reg-39--potencias-monedas-con-signo-orden-y-precisión-en-parejas-esen) y revisa cada aviso en su contexto. El validador no calcula la expresión ni decide si las magnitudes son correctas.

## Pruebas sin red

Desde `examples/nauscopio/` ejecuta `python -B -m unittest -b tools/test_validate_local.py`. Para comprobar el adaptador de Chat On Steroids repite la orden desde `profiles/chat-on-steroids/` con el motor incluido.

Compara dos versiones que indiquen 10 W en el mismo párrafo. El control numérico debe aceptar la coincidencia. Si en una edición aparece 90 W, debe señalar el bloque y devolver 1. Si se solicita el cotejo sin `--pair`, debe devolver 2. Consulta la [guía del validador](../tools/README.md#validador-estático-y-pruebas).
