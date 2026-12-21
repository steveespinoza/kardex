# Especificación: Kardex base

- **ID:** 001
- **Estado:** implementada
- **Fecha:** 2026-12-20

## Objetivo

La tienda necesita saber en todo momento cuántas unidades tiene de cada producto y cuánto valen, con el historial de compras y retiros que explica ese saldo. Esta especificación cubre el registro de productos, entradas y salidas, y el reporte kardex valorizado por promedio ponderado, para una sola tienda que empieza sin inventario.

## Historias de usuario

- **HU-1.** Como encargado de la tienda, quiero registrar productos con su categoría y unidad, para tener un catálogo sobre el cual registrar movimientos.
- **HU-2.** Como encargado, quiero registrar la compra de un producto con su proveedor, factura, cantidad y costo, para que el stock y su valor aumenten.
- **HU-3.** Como encargado, quiero registrar el retiro de un producto indicando la cantidad, para que el stock disminuya, sin poder retirar más de lo que hay.
- **HU-4.** Como encargado, quiero ver el kardex de un producto, para entender cómo se llegó a su stock y valor actuales.
- **HU-5.** Como encargado, quiero ver la lista de productos con su stock, costo promedio y valor, para conocer el estado del inventario de un vistazo.

## Reglas de negocio

1. **RN-1 Códigos automáticos.** Cada producto, entrada y salida recibe un código único y consecutivo asignado por el sistema: `P-0001`, `E-0001`, `S-0001`. El usuario no los escribe ni los modifica.
2. **RN-2 Inventario inicial.** Todo producto nuevo empieza con stock 0, costo promedio 0 y valor 0.
3. **RN-3 Un producto por movimiento.** Cada entrada y cada salida corresponde a un único producto existente.
4. **RN-4 Cantidades.** La cantidad de una entrada o salida es un número entero mayor que cero.
5. **RN-5 Costo unitario.** El costo unitario de una entrada está en soles, sin IGV, con hasta 2 decimales, y es mayor que cero.
6. **RN-6 Subtotal.** El subtotal de una entrada es cantidad × costo unitario, lo calcula el sistema y no se puede editar.
7. **RN-7 Unidad automática.** La unidad de una entrada es la del producto seleccionado; el usuario no la elige.
8. **RN-8 Promedio ponderado en entradas.** Al registrar una entrada: nuevo costo promedio = (valor del saldo + subtotal) / (cantidad del saldo + cantidad de la entrada).
9. **RN-9 Valorización de salidas.** Una salida se valoriza al costo promedio vigente (costo de la salida = cantidad × costo promedio) y no modifica el costo promedio.
10. **RN-10 Stock suficiente.** Una salida cuya cantidad supera el stock disponible del producto se rechaza, no se registra nada y se informa al usuario el stock disponible.
11. **RN-11 Saldo cero.** Si una salida deja el stock en 0, el valor del saldo queda en 0.
12. **RN-12 Montos exactos.** Los cálculos de dinero no deben acumular errores de redondeo; los montos se muestran con 2 decimales y el símbolo `S/`.
13. **RN-13 Orden de cálculo.** Los movimientos de un producto se calculan y muestran en el orden en que se registran. Cada movimiento se aplica sobre el saldo vigente al momento de guardarlo; la fecha ingresada es informativa y no provoca recálculos.
14. **RN-14 Fechas.** La fecha de compra y la fecha de salida no pueden ser posteriores a la fecha actual.
15. **RN-15 Nombre único.** No puede haber dos productos con el mismo nombre, sin distinguir mayúsculas ni espacios al inicio o al final.
16. **RN-16 Factura repetida.** Se permiten varias entradas con el mismo n.º de factura y proveedor, porque una factura con varios productos se registra como varias entradas.

## Datos

### Producto

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Código | texto | automático | RN-1 (`P-0001`) |
| Nombre | texto libre | sí | No vacío, único (RN-15) |
| Categoría | texto libre | sí | No vacío |
| Unidad | texto libre | sí | No vacío (kg, caja, und…) |

### Entrada

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Código | texto | automático | RN-1 (`E-0001`) |
| Proveedor | texto libre | sí | No vacío |
| Fecha de compra | fecha | sí | RN-14 |
| N.º de factura | texto | sí | No vacío, puede repetirse (RN-16) |
| Producto | producto existente | sí | RN-3 |
| Cantidad | entero | sí | RN-4 |
| Unidad | texto | automático | RN-7 |
| Costo unitario | decimal (S/) | sí | RN-5 |
| Subtotal | decimal (S/) | automático | RN-6 |

### Salida

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Código | texto | automático | RN-1 (`S-0001`) |
| Producto | producto existente | sí | RN-3 |
| Fecha de salida | fecha | sí | RN-14 |
| Cantidad a retirar | entero | sí | RN-4, RN-10 |

### Kardex (reporte por producto)

Una fila por movimiento con: fecha, código, tipo (entrada o salida); cantidad, costo unitario y total del movimiento; y saldo resultante en cantidad, costo promedio y valor.

## Criterios de aceptación

- [x] **CA-1** Dado que no hay productos, cuando registro "Arroz", categoría "Abarrotes", unidad "kg", entonces se crea con código `P-0001`, stock 0, costo promedio S/ 0.00 y valor S/ 0.00.
- [x] **CA-2** Dado un producto registrado, cuando registro otro, entonces recibe el siguiente código consecutivo (`P-0002`).
- [x] **CA-3** Dado un formulario de producto con nombre, categoría o unidad vacíos, cuando intento guardarlo, entonces se rechaza indicando el campo faltante.
- [x] **CA-4** Dado "Arroz" con stock 0, cuando registro una entrada de 10 a S/ 5.00, entonces se crea con código `E-0001`, unidad "kg", subtotal S/ 50.00, y el saldo queda en 10 unidades, promedio S/ 5.00, valor S/ 50.00.
- [x] **CA-5** Dado "Arroz" con saldo 10 a S/ 5.00, cuando registro una entrada de 10 a S/ 6.00, entonces el saldo queda en 20 unidades, promedio S/ 5.50, valor S/ 110.00.
- [x] **CA-6** Dado "Arroz" con saldo 20 a S/ 5.50, cuando registro una salida de 5, entonces se crea con código `S-0001`, se valoriza en S/ 27.50, y el saldo queda en 15 unidades, promedio S/ 5.50, valor S/ 82.50.
- [x] **CA-7** Dado "Arroz" con saldo 15, cuando intento una salida de 16, entonces se rechaza, se informa que el stock disponible es 15, y no se registra ninguna salida ni cambia el saldo.
- [x] **CA-8** Dado "Arroz" con saldo 15 a S/ 5.50, cuando registro una salida de 15, entonces el saldo queda en 0 unidades y valor S/ 0.00.
- [x] **CA-9** Dado un producto con stock 0, cuando intento una salida de cualquier cantidad, entonces se rechaza.
- [x] **CA-10** Dado el formulario de entrada o salida, cuando ingreso una cantidad 0, negativa o con decimales, entonces se rechaza.
- [x] **CA-11** Dado el formulario de entrada, cuando ingreso un costo unitario 0, negativo o con más de 2 decimales, entonces se rechaza.
- [x] **CA-12** Dado el formulario de entrada, cuando selecciono un producto, entonces se muestra su unidad sin poder editarla, y el subtotal se actualiza al cambiar cantidad o costo.
- [x] **CA-13** Dado el formulario de salida, cuando selecciono un producto, entonces se muestra su stock disponible antes de guardar.
- [x] **CA-14** Dado "Arroz" con los movimientos de CA-4 a CA-6, cuando consulto su kardex, entonces veo las tres filas con los valores y saldos indicados en esos criterios.
- [x] **CA-15** Dado varios productos con movimientos, cuando consulto la lista de productos, entonces cada uno muestra su stock, costo promedio y valor actuales.
- [x] **CA-16** Dado dos salidas del mismo producto registradas al mismo tiempo que juntas superan el stock, cuando ambas se procesan, entonces solo se acepta la que cabe en el stock y la otra se rechaza.
- [x] **CA-17** Dado que existe "Arroz", cuando intento registrar otro producto llamado " arroz ", entonces se rechaza por nombre repetido.
- [x] **CA-18** Dado el formulario de entrada o salida, cuando ingreso una fecha posterior a hoy, entonces se rechaza.
- [x] **CA-19** Dado una entrada con factura "F001-123" del proveedor "Distribuidora Sur", cuando registro otra entrada con la misma factura y proveedor para otro producto, entonces se acepta.
- [x] **CA-20** Dado "Arroz" con una entrada registrada hoy con fecha 2026-12-20, cuando registro después otra entrada con fecha 2026-12-15, entonces el kardex la muestra después de la primera y su saldo se calcula sobre el saldo vigente al registrarla.
- [x] **CA-21** Dado los productos "zeta", "Azúcar", "arroz" y "Ácido", cuando consulto la lista de productos, entonces aparecen en orden alfabético por nombre sin distinguir mayúsculas ni tildes: "Ácido", "arroz", "Azúcar", "zeta". *(Agregado el 2026-12-21.)*
- [x] **CA-22** Dado la pantalla de Productos, cuando pulso "Nuevo producto", entonces el formulario se abre en una ventana modal; al registrar con éxito la ventana se cierra y se muestra la confirmación, y si hay errores la ventana sigue abierta con lo escrito. La ventana se cierra también con "Cancelar" o la tecla Esc. *(Agregado el 2026-12-21.)*

## Fuera de alcance

- Usuarios, inicio de sesión y permisos.
- Editar o eliminar productos, entradas o salidas, y anular movimientos.
- Motivo o destino de las salidas.
- Varias tiendas o almacenes.
- Varios productos en una misma entrada o salida.
- Cálculo de IGV, precios de venta y reportes adicionales (filtros por fecha, exportación).

## Preguntas abiertas

Ninguna. Resueltas el 2026-12-20:

1. Orden del kardex → por orden de registro (RN-13).
2. Fechas futuras → no se permiten (RN-14).
3. Nombre de producto → único (RN-15).
4. Factura repetida → se permite (RN-16).
