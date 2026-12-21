# Plan técnico: Filtros del kardex

- **Especificación:** [spec.md](spec.md)
- **Estado:** aprobado

## Resumen

`GET /api/kardex/<id>` acepta tres parámetros opcionales: `desde`, `hasta` y `tipo`. La consulta filtra los movimientos por su fecha y su tipo, y devuelve cada uno con el saldo que ya tiene guardado; no se recalcula nada. Cuando hay alguna fecha, la respuesta trae además un bloque `periodo` con:

- saldo inicial y saldo final, que se leen del movimiento anterior al rango y del último del rango;
- totales de entradas y de salidas, sumados en SQL;
- un indicador de movimientos fuera de orden.

En la web, Kardex suma al buscador de producto:

- los filtros: fechas, tipo y los atajos «Este mes», «Mes anterior» y «Limpiar»;
- una franja de resumen y la nota de movimientos fuera de orden.

No hay cambios en la base de datos.

## Cumplimiento de la constitución

- [x] **Alcance mínimo.** Solo se agregan los filtros de la spec. Proveedor, factura, exportación y filtros en la URL quedan fuera. La herramienta `ver_kardex` del asistente no cambia, porque las fechas ya las resuelve con `buscar_movimientos`.
- [x] **Exactitud del inventario.** No se recalcula el promedio ponderado.
  - Las filas y los saldos inicial y final salen de las columnas `saldo_*` que guardó `services/inventario.py` al registrar cada movimiento.
  - Los totales del periodo son `SUM(cantidad)` y `SUM(costo_total)` de columnas `NUMERIC`, convertidas a `Decimal`.
  - No se escribe nada, así que no se puede afectar el stock.
- [x] **Reglas en el servidor.** La API valida las fechas, el rango y el tipo, y calcula el periodo y el indicador. La web solo llena las fechas de los atajos y muestra lo que llega.
- [x] **Pruebas sobre las reglas críticas.** Cada regla tiene una prueba de integración con el ejemplo de la spec. CA-14 se prueba con un movimiento registrado fuera de orden.

## Modelo de datos

Sin cambios ni migraciones. `movimiento` ya guarda `fecha`, `tipo` y los saldos de cada fila. El índice `ix_movimiento_producto (producto_id, id)` acota todas las consultas a un producto, que tiene pocos cientos de filas.

## API

| Método | Ruta | Entrada | Respuesta | Errores |
|---|---|---|---|---|
| GET | `/api/kardex/<producto_id>` | `pagina`, `desde` y `hasta` (AAAA-MM-DD) y `tipo` (`entrada` o `salida`), todos opcionales | `{"producto", "movimientos", "periodo"}` | 400 `VALIDACION` en `desde`, `hasta` o `tipo`; 404 si el producto no existe |

El bloque `periodo` es `null` si no se envía ninguna fecha (RN-11). Si se envía alguna, tiene esta forma:

```json
{
  "saldo_inicial": {"cantidad": 15, "costo_promedio": "3.50", "valor": "52.50"},
  "entradas": {"cantidad": 10, "valor": "41.00"},
  "salidas": {"cantidad": 6, "valor": "22.44"},
  "saldo_final": {"cantidad": 19, "costo_promedio": "3.74", "valor": "71.06"},
  "fuera_de_orden": false
}
```

- Un `tipo` vacío equivale a «Todos». Cualquier otro valor da el error «Valor no permitido».
- Si `desde` es posterior a `hasta`, el error va en `desde` con el texto «La fecha Desde no puede ser posterior a Hasta» (RN-3).
- El listado de la herramienta del asistente y el formato de `movimientos` no cambian.

## Backend

**`schemas.py`**
- Nuevo `ParametrosKardex(ParametrosLista)` con:
  - `desde: date | None` y `hasta: date | None`; un valor vacío equivale a `None`;
  - `tipo: Literal["entrada", "salida"] | None`;
  - un `model_validator` para el rango.
- `kardex_a_dict` recibe el periodo opcional y lo serializa con `monto()`.

**`services/consultas.py`**
- `kardex(producto_id, pagina=1, desde=None, hasta=None, tipo=None)` devuelve `(producto, saldo, pagina, periodo)`.
  - El filtro por fecha es `Movimiento.fecha BETWEEN desde AND hasta`, con límites abiertos si faltan.
  - El filtro por tipo traduce `entrada` a `'E'` y `salida` a `'S'`.
  - El orden sigue siendo `Movimiento.id` (RN-5).
- Nuevo `_periodo(producto_id, desde, hasta)`, que solo se llama si hay alguna fecha. Ignora el tipo (RN-7) y hace una consulta agregada sobre el rango por fecha `R`: `min(id)`, `max(id)`, `count(*)`, y las cantidades y valores sumados por tipo.
  - **Saldo inicial:** el movimiento con mayor `id` menor que `min(id)` de `R`; si no existe, `SALDO_INICIAL` de `inventario.py`.
  - **Saldo final:** el movimiento `max(id)` de `R`.
  - **Rango sin movimientos (RN-6):** inicial y final son el último movimiento registrado con `fecha < desde`. Sin `desde`, son 0.
  - **`fuera_de_orden` (RN-12):** es verdadero si se cumple cualquiera de estas dos condiciones:
    - (a) hay otros movimientos del producto con `id` entre `min(id)` y `max(id)` de `R`, es decir, su cantidad es mayor que `count(*)` de `R`;
    - (b) algún movimiento de `R` tiene una fecha anterior a la de un movimiento del producto registrado antes que él (`EXISTS` con autocombinación sobre `producto_id`, `id <` y `fecha >`).
- Nuevo dataclass `Periodo` y conversión de un `Movimiento` a `Saldo` con `inventario.saldo_desde_movimiento`, que ya existe.

**`blueprints/kardex.py`**
- Usa `ParametrosKardex` y pasa los filtros a `consultas.kardex`.

**`asistente_herramientas.py`**
- Ajusta `_ver_kardex` al nuevo valor de retorno (desempaqueta y pasa `periodo=None`). No cambia la herramienta.

No hay transacciones ni bloqueos: es solo lectura.

## Frontend

**`api/kardex.js` y `hooks/consultas.js`**
- `obtenerKardex(productoId, pagina, filtros)` agrega `desde`, `hasta` y `tipo` solo si tienen valor, con `conParametros`.
- La clave de `useKardex` incluye los filtros. `placeholderData` solo conserva los datos anteriores si el producto y los filtros son los mismos, para no mostrar un resumen de otro periodo.

**`utils/formato.js`**
- `esteMes(hoy)` y `mesAnterior(hoy)` devuelven `{desde, hasta}` en AAAA-MM-DD a partir de `hoyIso()` (RN-4).
- Son funciones puras con pruebas unitarias, incluidos enero (el mes anterior es diciembre del año previo) y los meses de 28, 30 y 31 días.

**`pages/Kardex.jsx`**
- Los filtros viven en el estado de la página y no se reinician al elegir otro producto (RN-10).
- Cualquier cambio de filtro o de producto vuelve a la página 1 (RN-8).
- Debajo del buscador, una fila de filtros:
  - «Desde» y «Hasta» (`<input type="date">` con `FormField`);
  - «Tipo», un `<select>` con «Todos», «Entradas» y «Salidas»;
  - los botones «Este mes», «Mes anterior» y «Limpiar».
- Si `desde > hasta`, el error se muestra en el campo «Desde» y no se consulta, porque la consulta se desactiva (RN-3). Es la misma comprobación que hace la API, solo para no enviar la petición.
- Nuevo componente `ResumenPeriodo`, que se muestra sobre la tabla cuando `periodo` no es `null`:
  - cuatro bloques en una franja: «Saldo inicial», «Entradas», «Salidas» y «Saldo final»;
  - las cantidades con su unidad y los montos con `Moneda`;
  - debajo, si `fuera_de_orden` es verdadero, la nota de RN-12 con `role="note"`.
- Mensaje de tabla vacía: «No hay movimientos en este periodo.» si hay filtros, o el actual si no los hay.
- En móvil, la fila de filtros y la franja se apilan. Los estilos siguen `estilo-vintage`: borde y fondo de los paneles existentes y cifras con `.cifra`.

## Pruebas

**API: `tests/integracion/test_kardex.py`.** Prepara el ejemplo de la spec registrando con las fechas de la tabla.
- CA-1 y CA-2: diciembre trae los movimientos 3 y 4 con sus saldos y un `periodo` con los montos exactos.
- CA-3: solo `desde` o solo `hasta`; con solo `hasta`, el saldo inicial es 0.
- CA-4: un rango sin movimientos trae inicial y final 15 · 52.50 y totales en 0.
- CA-7 y CA-8: el `tipo` filtra las filas sin cambiar el `periodo`.
- CA-9: 25 movimientos en el rango dan dos páginas con el mismo `periodo`.
- CA-11 y RN-11: sin fechas, `periodo` es `null`; con `tipo` y sin fechas, también.
- CA-13: fecha inválida, rango invertido o tipo inválido dan 400 en el campo correcto, y un producto que no existe da 404.
- CA-14: con un movimiento fuera de orden, `fuera_de_orden` es verdadero en noviembre y falso en diciembre. Hay casos separados para la condición (a) y para la (b).

**Web.**
- `utils/formato.test.js`: `esteMes` y `mesAnterior`, con los bordes de mes y de año.
- `pages/Kardex.test.jsx`, con MSW y una respuesta del kardex con `periodo` agregada a `respuestas.json`:
  - los filtros envían `desde`, `hasta` y `tipo` en la petición;
  - se ven el resumen y la nota;
  - un rango invertido no consulta y muestra el error;
  - «Este mes» y «Mes anterior» llenan las fechas;
  - «Limpiar» vacía todo y oculta el resumen;
  - al cambiar de producto se conservan los filtros;
  - al cambiar un filtro se vuelve a la página 1;
  - el saldo actual sigue visible.

**Navegador.** Revisión manual de Kardex con la base de desarrollo, en escritorio y en móvil.

## Riesgos y decisiones

- **Filtrar sin recalcular** (RN-5). Recalcular el promedio desde el inicio del rango daría saldos distintos de los del kardex completo y del stock real. Mostrar los saldos guardados es coherente con RN-13 de la spec 001 y no cuesta nada.
- **El periodo ignora el tipo** (RN-7). Así el resumen siempre cuadra con el kardex completo, aunque se vean solo entradas o solo salidas.
- **Periodo calculado en el servidor.** La web solo ve 20 filas, así que no podría sumar el periodo completo.
- **Fechas fuera de orden.** Se avisa y no se corrige (decisión de la spec). La condición (a) detecta movimientos de otra fecha registrados entre los del rango. La (b) detecta un movimiento con fecha anterior a otro ya registrado. Juntas cubren los casos en que «inicial + entradas − salidas» podría no dar el saldo final. El indicador cuesta dos consultas agregadas por producto, lo que es aceptable con el índice existente.
- **Atajos en la web.** «Este mes» usa la fecha del navegador, como el resto de la web (`hoyIso`). La API solo valida el formato y el rango, no la fecha de hoy, porque filtrar fechas futuras simplemente no trae nada.
- **El asistente no cambia.** Darle filtros a `ver_kardex` sería alcance extra; `buscar_movimientos` ya cubre las fechas.
