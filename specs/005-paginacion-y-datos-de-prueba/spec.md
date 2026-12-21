# Especificación: Paginación y datos de prueba

- **ID:** 005
- **Estado:** implementada
- **Fecha:** 2026-12-21

## Objetivo

Hoy las listas de Productos, Salidas y Kardex se piden y se muestran completas. Con muchos registros la pantalla se vuelve larga y cada consulta trae más datos de los que se miran. Esta funcionalidad:

- Muestra esas listas de 20 en 20 y pide al servidor solo la página que se ve.
- Retira dos operaciones de la API que ninguna pantalla usa.
- Agrega una carga de datos de prueba (40 productos, 100 entradas y 100 salidas) para la demostración.

## Historias de usuario

- **HU-1.** Como encargado, quiero ver los productos de 20 en 20 y moverme entre páginas, para revisar el inventario sin una lista interminable.
- **HU-2.** Como encargado, quiero ver las salidas registradas de 20 en 20, para revisar el historial reciente rápido.
- **HU-3.** Como encargado, quiero recorrer el kardex de un producto de 20 en 20 movimientos, sin perder de vista su saldo actual.
- **HU-4.** Como encargado, quiero seguir encontrando cualquier producto con el buscador, aunque no esté en la página que veo.
- **HU-5.** Como responsable del sistema, quiero que la API ofrezca solo lo que la web usa, para que haya menos por mantener y proteger.
- **HU-6.** Como responsable de la demostración, quiero cargar con un solo comando un juego de datos coherente, para mostrar el sistema con información realista.

## Reglas de negocio

### Paginación

1. **RN-1 Tamaño de página.** Productos, Salidas y Kardex muestran como máximo 20 registros por página. No se puede cambiar el tamaño desde la web.
2. **RN-2 El servidor entrega la página.** La web pide al servidor solo la página que muestra, no la lista completa. El servidor informa también el total de registros, para saber cuántas páginas hay.
3. **RN-3 Orden sin cambios.** Cada lista conserva su orden de hoy:
   - Productos en orden alfabético por nombre (CA-22 de 001).
   - Salidas de la más reciente a la más antigua.
   - Kardex por orden de registro, del primer movimiento al último (RN-13 de 001).
4. **RN-4 Navegación.** Debajo de cada tabla hay botones «Anterior» y «Siguiente» y un texto «Página X de Y · N registros». En la primera página «Anterior» está desactivado y en la última «Siguiente» también. Si la lista cabe en una sola página o está vacía, no se muestran los botones.
5. **RN-5 Página inicial.** Al entrar a Productos o a Salidas, y al elegir un producto en Kardex, se muestra la página 1.
6. **RN-6 Después de registrar.** Al crear un producto o registrar una salida se vuelve a la página 1 de esa lista y los datos se vuelven a pedir al servidor.
7. **RN-7 Saldo del kardex.** El resumen del producto en Kardex (stock, costo promedio y valor) siempre muestra el saldo actual, sea cual sea la página de movimientos que se vea.
8. **RN-8 Página fuera de rango.** Si se pide una página que no existe (por ejemplo, la 9 cuando hay 3), el servidor responde con una lista vacía y el total real. Un número de página que no es un entero mayor que 0 se rechaza.

### Buscador

9. **RN-9 Búsqueda en todos los productos.** El buscador de Entradas, Salidas y Kardex encuentra coincidencias entre todos los productos registrados, no solo los de una página. Mantiene las reglas de la spec 003: desde el 3.er carácter, por nombre o código, sin distinguir mayúsculas ni tildes, con la ñ distinta de la n, y en orden alfabético.
10. **RN-10 Límite de sugerencias.** El buscador muestra como máximo 20 sugerencias. Si hay más, se indica que se escriba más texto para afinar la búsqueda.

### Operaciones retiradas

11. **RN-11 Entradas solo por factura.** La API deja de ofrecer el registro de una entrada suelta: las entradas se registran solo por factura (spec 002).
12. **RN-12 Sin lista de entradas.** La API deja de ofrecer la lista de entradas registradas, que la web ya no muestra desde la spec 002. Las entradas siguen visibles en el kardex de cada producto.

### Datos de prueba

13. **RN-13 Contenido.** La carga deja exactamente 40 productos, 100 entradas y 100 salidas.
14. **RN-14 Productos.** Los 40 productos tienen nombres realistas de una tienda, repartidos entre las 10 categorías iniciales (RN-3 de 004) y con una unidad coherente de la lista fija (por ejemplo, «Arroz extra» en kg y «Gaseosa 500 ml» en unidad).
15. **RN-15 Entradas.** Las 100 entradas se agrupan en facturas de varios productos, de un grupo pequeño de proveedores, con costos unitarios realistas en soles. Cada producto tiene al menos una entrada.
16. **RN-16 Salidas.** Ninguna salida supera el stock que había al registrarla. Algunos productos pueden quedar sin stock.
17. **RN-17 Mismas reglas que la web.** Los datos se registran con las mismas reglas del servidor que usa la web: códigos automáticos desde P-0001, E-0001 y S-0001, promedio ponderado y validaciones. Ningún saldo se escribe a mano.
18. **RN-18 Fechas.** Las fechas de compra y de salida están dentro de los últimos 90 días, ninguna es futura, y se registran en orden cronológico, para que el kardex por orden de registro también quede ordenado por fecha.
19. **RN-19 Reemplaza lo existente.** La carga borra antes todos los productos, entradas, salidas y movimientos de la base elegida y reinicia los códigos. Las categorías se conservan. Para evitar accidentes, el comando exige una confirmación explícita.
20. **RN-20 Repetible.** Ejecutar la carga dos veces deja la base con los mismos datos.
21. **RN-21 Producción.** Una vez aprobada e integrada, la carga se ejecuta sobre la base de producción (decisión del usuario: no hay datos reales que cuidar).

## Datos

**Página de resultados (lo que muestra cada lista)**

| Campo | Tipo | Regla |
|---|---|---|
| Registros | lista | Como máximo 20 (RN-1) |
| Página | entero | Mayor que 0; por defecto 1 |
| Total de registros | entero | El de toda la lista, no el de la página |
| Total de páginas | entero | Total ÷ 20 redondeado hacia arriba; 1 si la lista está vacía |

## Criterios de aceptación

- [x] **CA-1.** Dado que hay 45 productos, cuando entro a Productos, entonces veo los 20 primeros en orden alfabético y el texto «Página 1 de 3 · 45 registros».
- [x] **CA-2.** Dado lo anterior, cuando presiono «Siguiente» dos veces, entonces veo los 5 últimos productos y «Siguiente» está desactivado.
- [x] **CA-3.** Dado que estoy en la página 1, entonces «Anterior» está desactivado.
- [x] **CA-4.** Dado que hay 12 salidas, cuando entro a Salidas, entonces veo las 12 sin botones de paginación.
- [x] **CA-5.** Dado que hay 30 salidas, cuando entro a Salidas, entonces la página 1 muestra las 20 más recientes.
- [x] **CA-6.** Dado que estoy en la página 2 de Salidas, cuando registro una salida, entonces vuelvo a la página 1 y la nueva salida aparece primero.
- [x] **CA-7.** Dado que estoy en la página 2 de Productos, cuando creo un producto, entonces vuelvo a la página 1 y el total aumenta en 1.
- [x] **CA-8.** Dado un producto con 25 movimientos, cuando lo elijo en Kardex, entonces veo los 20 primeros, el saldo actual del producto y «Página 1 de 2 · 25 registros».
- [x] **CA-9.** Dado lo anterior, cuando paso a la página 2, entonces veo los movimientos 21 a 25 y el resumen del producto no cambia.
- [x] **CA-10.** Dado que se pide a la API una página que no existe, entonces responde con la lista vacía y el total real.
- [x] **CA-11.** Dado que se pide a la API la página 0, «-1» o «a», entonces se rechaza indicando el campo de página.
- [x] **CA-12.** Dado que hay 45 productos y «Azúcar» está en la página 3, cuando escribo «azu» en el buscador de Salidas, entonces aparece «Azúcar» y puedo elegirlo.
- [x] **CA-13.** Dado que más de 20 productos coinciden con lo escrito, entonces veo 20 sugerencias y la indicación de escribir más para afinar.
- [x] **CA-14.** Se mantienen los criterios CA-1 a CA-13 de la spec 003.
- [x] **CA-15.** Dado que alguien intenta registrar una entrada suelta o pedir la lista de entradas a la API, entonces la API responde que el recurso o el método no existe.
- [x] **CA-16.** Dado que registro una factura desde la web, entonces se registra igual que hoy.
- [x] **CA-17.** Dado que ejecuto la carga sin la confirmación explícita, entonces no se borra ni se carga nada.
- [x] **CA-18.** Dado que ejecuto la carga con la confirmación, entonces la base queda con 40 productos, 100 entradas y 100 salidas, y las 10 categorías iniciales.
- [x] **CA-19.** Dado la base cargada, entonces todos los productos tienen al menos una entrada, ningún saldo es negativo y ninguna fecha es futura ni anterior a 90 días.
- [x] **CA-20.** Dado la base cargada, cuando abro el kardex de cualquier producto, entonces sus saldos coinciden con el promedio ponderado calculado a partir de sus movimientos.
- [x] **CA-21.** Dado que ejecuto la carga dos veces, entonces la base queda con los mismos datos y los códigos empiezan otra vez en P-0001, E-0001 y S-0001.

## Fuera de alcance

- Cambiar el tamaño de página, saltar a una página concreta o elegir el orden de las columnas.
- Filtros por fecha, categoría o proveedor.
- Paginar las sugerencias del buscador.
- Una pantalla de historial de entradas.
- Cargar datos de prueba desde la web.

## Preguntas abiertas

- Ninguna. Resueltas con el usuario: se paginan Productos, Salidas y Kardex en el servidor; el buscador busca en el servidor; se retiran la lista de entradas y el registro de una entrada suelta; la carga se agrega como comando y se ejecuta sobre producción.
- Confirmado al aprobar: el Kardex empieza en la página 1, la de los movimientos más antiguos (RN-5); el buscador muestra como máximo 20 sugerencias (RN-10); las fechas de prueba están en los últimos 90 días (RN-18).
