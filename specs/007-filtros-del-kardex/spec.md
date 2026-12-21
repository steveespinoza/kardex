# Especificación: Filtros del kardex

- **ID:** 007
- **Estado:** implementada
- **Fecha:** 2026-12-21

## Objetivo

Hoy el kardex de un producto muestra todos sus movimientos desde el primero. Para revisar un mes o un periodo, el encargado tiene que pasar páginas hasta encontrarlo, y no tiene los saldos con los que empieza y termina el periodo ni lo que entró y salió en él. Esta funcionalidad agrega dos filtros al kardex: un **rango de fechas** con saldo inicial, totales y saldo final del periodo, y el **tipo de movimiento**.

## Historias de usuario

- **HU-1.** Como encargado, quiero ver el kardex de un producto entre dos fechas para revisar un periodo sin pasar páginas.
- **HU-2.** Como encargado, quiero ver con qué saldo empieza y termina el periodo, y cuánto entró y salió en él, para cuadrar el inventario del periodo.
- **HU-3.** Como encargado, quiero elegir «Este mes» o «Mes anterior» con un clic, porque son los periodos que más reviso.
- **HU-4.** Como encargado, quiero ver solo las entradas o solo las salidas de un producto para responder rápido «¿cuándo lo compré y a cuánto?» o «¿cuánto salió?».

## Reglas de negocio

1. **RN-1 Filtros.** En Kardex, además del producto, se pueden elegir:
   - una fecha «Desde» y una fecha «Hasta», ambas opcionales;
   - el tipo de movimiento: «Todos» (por defecto), «Entradas» o «Salidas».
2. **RN-2 Fecha que se filtra.** Se usa la fecha del movimiento: la fecha de compra en las entradas y la fecha de salida en las salidas. Un movimiento entra en el rango si su fecha está entre «Desde» y «Hasta», ambas incluidas. Sin «Desde» no hay límite inferior y sin «Hasta» no hay límite superior.
3. **RN-3 Rango válido.** Si «Desde» es posterior a «Hasta», no se consulta y se muestra «La fecha Desde no puede ser posterior a Hasta» junto al campo «Desde».
4. **RN-4 Atajos.** Hay dos botones:
   - «Este mes» llena «Desde» con el día 1 del mes actual y «Hasta» con hoy;
   - «Mes anterior» llena el primer y el último día del mes anterior.

   Ambos usan la fecha de la tienda. Un botón «Limpiar» vacía las fechas y vuelve el tipo a «Todos».
5. **RN-5 Saldos sin recalcular.** Los movimientos filtrados se muestran en orden de registro (RN-13 de la spec 001). Cada uno conserva el saldo que tiene en el kardex completo. Filtrar oculta filas; no recalcula cantidades, costos promedio ni valores.
6. **RN-6 Resumen del periodo.** Cuando hay al menos una fecha elegida, sobre la tabla se muestra un resumen. Todo sale del servidor y no depende de la página que se vea:
   - **Saldo inicial:** cantidad, costo promedio y valor del producto justo antes del primer movimiento del rango. Si no hay movimientos anteriores, es 0.
   - **Entradas del periodo:** cantidad total y valor total de las entradas del rango.
   - **Salidas del periodo:** cantidad total y valor total (al costo de salida) de las salidas del rango.
   - **Saldo final:** cantidad, costo promedio y valor justo después del último movimiento del rango.

   Si el rango no tiene movimientos, el saldo inicial y el final son el saldo vigente en «Desde», y las entradas y salidas del periodo son 0.
7. **RN-7 Tipo de movimiento.** El tipo solo oculta las filas del otro tipo. No cambia los saldos de las filas (RN-5), ni el saldo inicial, ni el saldo final. Las entradas y salidas del periodo siguen mostrando ambos totales.
8. **RN-8 Paginación.** La lista filtrada se muestra de 20 en 20, como el kardex completo (spec 005). Al cambiar el producto o cualquier filtro, se vuelve a la página 1.
9. **RN-9 Saldo actual.** El saldo actual del producto (spec 005, RN-7) se sigue mostrando, sea cual sea el filtro.
10. **RN-10 Producto nuevo.** Al elegir otro producto se conservan las fechas y el tipo elegidos, para comparar varios productos en el mismo periodo.
11. **RN-11 Sin filtros.** Si no se elige fecha ni tipo, el kardex se ve exactamente como hoy y no se muestra el resumen del periodo.

12. **RN-12 Fechas fuera de orden.** Un movimiento está fuera de orden si su fecha es anterior a la de algún movimiento registrado antes que él. Si algún movimiento del rango está fuera de orden, o algún movimiento fuera del rango quedó registrado entre el primero y el último del rango, se muestra la nota «Hay movimientos registrados fuera de orden de fecha en este periodo». Así se sabe por qué «saldo inicial + entradas − salidas» puede no dar el saldo final.

## Datos

No hay datos nuevos: los filtros solo consultan los movimientos existentes.

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Desde | fecha | no | RN-2, RN-3 |
| Hasta | fecha | no | RN-2, RN-3 |
| Tipo | «Todos» / «Entradas» / «Salidas» | sí, por defecto «Todos» | RN-7 |

## Criterios de aceptación

Ejemplo base: «Arroz extra» con 4 movimientos registrados en este orden:

| Orden | Movimiento | Fecha | Saldo resultante |
|---|---|---|---|
| 1 | Entrada de 20 a S/ 3.50 | 2026-11-10 | 20 · S/ 3.50 · S/ 70.00 |
| 2 | Salida de 5 | 2026-11-25 | 15 · S/ 3.50 · S/ 52.50 |
| 3 | Entrada de 10 a S/ 4.10 | 2026-12-05 | 25 · S/ 3.74 · S/ 93.50 |
| 4 | Salida de 6 | 2026-12-15 | 19 · S/ 3.74 · S/ 71.06 |

- [x] **CA-1.** Dado el ejemplo, cuando elijo Desde 2026-12-01 y Hasta 2026-12-31, entonces veo solo los movimientos 3 y 4, con los mismos saldos que en el kardex completo.
- [x] **CA-2.** Dado lo anterior, entonces el resumen muestra:
  - saldo inicial: 15 · S/ 3.50 · S/ 52.50;
  - entradas del periodo: 10 por S/ 41.00;
  - salidas del periodo: 6 por S/ 22.44;
  - saldo final: 19 · S/ 3.74 · S/ 71.06.
- [x] **CA-3.** Dado el ejemplo, cuando elijo solo Desde 2026-12-01, entonces veo los movimientos 3 y 4. Cuando elijo solo Hasta 2026-11-30, entonces veo los movimientos 1 y 2, con saldo inicial 0 y saldo final 15 · S/ 3.50 · S/ 52.50.
- [x] **CA-4.** Dado el ejemplo, cuando elijo un rango sin movimientos (Desde 2026-11-26 y Hasta 2026-12-04), entonces la tabla dice que no hay movimientos en el periodo. El resumen muestra saldo inicial y final 15 · S/ 3.50 · S/ 52.50, y entradas y salidas en 0.
- [x] **CA-5.** Dado que elijo Desde posterior a Hasta, entonces no se consulta y veo «La fecha Desde no puede ser posterior a Hasta».
- [x] **CA-6.** Dado que hoy es 2026-12-21, cuando pulso «Este mes», entonces Desde es 2026-12-01 y Hasta 2026-12-21. Cuando pulso «Mes anterior», entonces Desde es 2026-11-01 y Hasta 2026-11-30.
- [x] **CA-7.** Dado el ejemplo, cuando elijo el tipo «Entradas», entonces veo solo los movimientos 1 y 3, con sus saldos del kardex completo. Con «Salidas», veo solo los movimientos 2 y 4.
- [x] **CA-8.** Dado diciembre y el tipo «Salidas», entonces veo solo el movimiento 4. El resumen sigue mostrando el saldo inicial 15, entradas del periodo 10, salidas del periodo 6 y saldo final 19.
- [x] **CA-9.** Dado un producto con 25 movimientos en el rango, entonces se ven de 20 en 20. Al cambiar cualquier filtro, vuelvo a la página 1. El resumen es el mismo en las dos páginas.
- [x] **CA-10.** Dado un periodo elegido, cuando elijo otro producto, entonces se conservan las fechas y el tipo, y veo el kardex filtrado del producto nuevo.
- [x] **CA-11.** Dado que pulso «Limpiar», entonces las fechas se vacían, el tipo vuelve a «Todos», el resumen desaparece y el kardex se ve como sin filtros.
- [x] **CA-12.** Dado cualquier filtro, entonces sigue visible el saldo actual del producto (19 · S/ 3.74 · S/ 71.06 en el ejemplo).
- [x] **CA-13.** Dado que la API recibe una fecha con formato inválido, un rango invertido o un tipo distinto de entrada o salida, entonces responde 400 con el campo que falla.
- [x] **CA-14.** Dado el ejemplo, cuando registro hoy una entrada de 5 con fecha 2026-11-20 (movimiento 5) y filtro noviembre, entonces veo los movimientos 1, 2 y 5 en ese orden y la nota de movimientos fuera de orden. Con diciembre no aparece la nota: el movimiento 5 no tiene fecha de diciembre ni quedó registrado entre los movimientos 3 y 4, así que el resumen sigue cuadrando.

## Fuera de alcance

- Filtros por proveedor, n.º de factura o categoría. Kardex muestra un producto a la vez; esos filtros irían en otras pantallas.
- Kardex de varios productos a la vez o de todo el inventario.
- Exportar el kardex (PDF, Excel) o el formato oficial de SUNAT.
- Recordar los filtros al recargar la página o compartirlos en la URL.
- Cambiar el orden del kardex: sigue siendo por orden de registro.

## Preguntas abiertas

Resueltas al aprobar (2026-12-21), con las propuestas:

1. **Fechas registradas fuera de orden** → se acepta. Cuando en el periodo hay movimientos registrados fuera de orden de fecha, se muestra la nota «Hay movimientos registrados fuera de orden de fecha en este periodo» (RN-12).
2. **Periodo por defecto** → sin fechas al entrar (RN-11).
3. **Resumen** → franja sobre la tabla con cuatro bloques: saldo inicial, entradas, salidas y saldo final (RN-6).
