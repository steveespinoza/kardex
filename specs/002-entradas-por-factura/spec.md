# Especificación: Entradas por factura

- **ID:** 002
- **Estado:** borrador
- **Fecha:** 2026-12-21

## Objetivo

Una factura de compra suele traer varios productos. Hoy cada producto se registra por separado y hay que repetir el proveedor, el n.º de factura y la fecha en cada entrada. Esta funcionalidad permite registrar todos los productos de una factura en un solo formulario: los datos de la factura se escriben una vez y cada producto agregado se guarda como una entrada propia. La pantalla deja de mostrar la lista de entradas registradas.

## Historias de usuario

- **HU-1.** Como encargado, quiero escribir el proveedor, el n.º de factura y la fecha de compra una sola vez y agregar debajo los productos de esa factura, para no repetir datos.
- **HU-2.** Como encargado, quiero ver el subtotal de cada producto y el total de la factura antes de guardar, para compararlo con el documento físico.
- **HU-3.** Como encargado, quiero quitar un producto de la lista antes de guardar, para corregir errores sin empezar de nuevo.

## Reglas de negocio

1. **RN-1 Datos compartidos.** El proveedor, el n.º de factura y la fecha de compra se ingresan una vez y se aplican a todos los productos de la lista. Siguen las reglas de la spec 001: no vacíos y la fecha no posterior a hoy (RN-14 de 001).
2. **RN-2 Una entrada por producto.** Cada línea de la lista (producto, cantidad y costo unitario) se guarda como una entrada independiente, con su propio código `E-NNNN` y su propio movimiento en el kardex. Se mantiene RN-3 de 001 (un producto por movimiento).
3. **RN-3 Reglas por línea.** Cada línea cumple las reglas de la spec 001: producto existente, cantidad entera mayor que cero (RN-4), costo unitario mayor que cero con hasta 2 decimales (RN-5), unidad automática (RN-7) y subtotal calculado (RN-6). El promedio ponderado se aplica a cada entrada (RN-8).
4. **RN-4 Al menos una línea.** No se puede registrar una factura sin productos.
5. **RN-5 Todo o nada.** *(Pendiente de confirmar, pregunta 1.)* Si alguna línea es inválida, no se guarda ninguna entrada de la factura y se indica qué línea falla.
6. **RN-6 Producto repetido.** *(Pendiente de confirmar, pregunta 2.)* Un mismo producto no puede aparecer dos veces en la misma factura.
7. **RN-7 Orden de registro.** Las entradas de una factura se registran en el orden de la lista; sus códigos son consecutivos en ese orden (RN-13 de 001).
8. **RN-8 Total de la factura.** El total es la suma de los subtotales de las líneas; solo se muestra, no se guarda.

## Datos

**Cabecera (se escribe una vez)**

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Proveedor | texto libre | sí | No vacío |
| N.º de factura | texto | sí | No vacío, puede repetirse (RN-16 de 001) |
| Fecha de compra | fecha | sí | No posterior a hoy |

**Línea (una por producto)**

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Producto | producto existente | sí | RN-6 |
| Unidad | texto | automático | La del producto |
| Cantidad | entero | sí | > 0 |
| Costo unitario | decimal (S/) | sí | > 0, hasta 2 decimales |
| Subtotal | decimal (S/) | automático | cantidad × costo unitario |

Cada entrada guardada tiene los mismos campos que en la spec 001; no cambia la forma de guardar los datos.

## Criterios de aceptación

- [ ] **CA-1** Dado la pantalla de Entradas, cuando la abro, entonces veo la cabecera (proveedor, n.º de factura, fecha) y una lista de productos con una línea vacía, y ya no veo la tabla de entradas registradas.
- [ ] **CA-2** Dado la lista con una línea, cuando pulso "Agregar producto", entonces aparece una nueva línea vacía; y cuando pulso "Quitar" en una línea, entonces desaparece (siempre queda al menos una).
- [ ] **CA-3** Dado una línea con cantidad 10 y costo 5.50, cuando la completo, entonces su subtotal muestra S/ 55.00; y con otra línea de 4 × 3.25, el total de la factura muestra S/ 68.00.
- [ ] **CA-4** Dado "Arroz" (stock 0) y "Azúcar" (stock 0), cuando registro la factura "F001-123" de "Distribuidora Sur" con fecha de hoy, Arroz 10 × 5.00 y Azúcar 4 × 3.25, entonces se crean dos entradas con códigos consecutivos, ambas con ese proveedor, factura y fecha; Arroz queda con stock 10 y promedio 5.00, y Azúcar con stock 4 y promedio 3.25.
- [ ] **CA-5** Dado una factura registrada con éxito, cuando termina el guardado, entonces se muestra un mensaje con los códigos creados y el formulario vuelve a quedar vacío con una sola línea.
- [ ] **CA-6** Dado una factura con dos líneas donde la segunda tiene cantidad 0, cuando intento registrarla, entonces no se guarda ninguna entrada y el error se muestra junto al campo de esa línea. *(Depende de la pregunta 1.)*
- [ ] **CA-7** Dado una factura con "Arroz" en dos líneas, cuando intento registrarla, entonces se rechaza indicando el producto repetido. *(Depende de la pregunta 2.)*
- [ ] **CA-8** Dado una factura sin proveedor o con fecha posterior a hoy, cuando intento registrarla, entonces se rechaza y el error aparece junto al campo de la cabecera.
- [ ] **CA-9** Dado el kardex de "Arroz" después de CA-4, cuando lo consulto, entonces muestra la entrada con la factura "F001-123" igual que cualquier otra entrada.

## Fuera de alcance

- Guardar la factura como documento propio (no hay tabla ni código de factura; solo entradas que comparten datos).
- Editar o anular entradas ya registradas.
- Consultar en esta pantalla las entradas registradas (siguen visibles en el kardex de cada producto).
- Cálculo de IGV o descuentos de la factura.
- Salidas con varios productos.

## Preguntas abiertas

1. **¿Todo o nada?** Si una línea falla (por ejemplo, cantidad inválida), ¿no se guarda ninguna (recomendado: evita facturas registradas a medias) o se guardan las válidas?
2. **¿Producto repetido en la misma factura?** ¿Se rechaza (recomendado: suele ser un error de digitación) o se permite como dos entradas?
3. **¿Límite de líneas?** Propuesta: hasta 50 productos por factura, para evitar envíos enormes. ¿Te parece?
