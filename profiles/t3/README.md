# T3 Code para Nauscopio

El [ejemplo de configuración](t3.example.json) reúne cuatro acciones para la raíz del [proyecto de ejemplo](../../examples/nauscopio/README.md). Revisa las órdenes e incorpora las que necesites a la lista de scripts de tu archivo `t3.json`. Conserva las acciones que ya hayas definido.

| Acción | Requisitos y alcance |
| --- | --- |
| Pruebas de herramientas y series del INE | Python 3.10 o posterior y Node.js. Incluye las pruebas sin red de REG-32 a REG-34. |
| Verificar reglas y portable | Compara los cinco módulos del proyecto y la versión portable R3. |
| Comprobar diseño | Requiere las [cuatro fuentes de diseño](../../examples/nauscopio/README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan). Sin ellas la comprobación queda incompleta. |
| Auditar Blogger | Usa la red bajo demanda. Limita la muestra a cinco páginas y genera un informe local. |

La [guía de herramientas](../../examples/nauscopio/tools/README.md) explica las pruebas de diseño adicionales. Se han separado de la primera acción para poder ejecutar las demás pruebas sin los activos del sitio.

Se omiten el historial, los ajustes personales y tres acciones que dependen de utilidades locales de cierre e inspección de HTML. Este ejemplo documental se distribuye sin activar. Su inclusión no acredita la ejecución dentro de T3 ni el aislamiento de revisores.
