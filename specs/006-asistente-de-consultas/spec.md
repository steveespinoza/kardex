# Especificación: Asistente de consultas

- **ID:** 006
- **Estado:** implementada (pendiente: verificar CA-2 a CA-10 con el modelo real, con la clave configurada)
- **Fecha:** 2026-12-21

## Objetivo

Hoy, para saber cuánto queda de un producto, qué salió esta semana o qué productos están sin stock, el encargado tiene que buscar en varias pantallas y sumar a mano. Esta funcionalidad agrega un asistente de consultas: una pantalla donde el encargado escribe preguntas en lenguaje natural sobre el inventario y recibe respuestas en español basadas en los datos registrados en ese momento. El asistente solo consulta; nunca registra ni modifica nada.

## Historias de usuario

- **HU-1.** Como encargado, quiero preguntar por el stock, el costo promedio o el valor de un producto escribiendo su nombre, para no tener que buscarlo en Productos.
- **HU-2.** Como encargado, quiero preguntar por los movimientos de un producto o de un periodo (por ejemplo, «¿qué salió esta semana?»), para revisar el historial sin recorrer el kardex página por página.
- **HU-3.** Como encargado, quiero preguntar qué le compré a un proveedor o qué incluía una factura, para revisar compras sin abrir el kardex de cada producto.
- **HU-4.** Como encargado, quiero hacer preguntas de resumen (productos sin stock, valor total del inventario, valor por categoría), para tener una vista rápida de la tienda.
- **HU-5.** Como encargado, quiero hacer repreguntas sobre lo que ya pregunté (por ejemplo, «¿y su costo promedio?»), para conversar sin repetir el nombre del producto.
- **HU-6.** Como responsable del sistema, quiero que el asistente no pueda cambiar el inventario y que su costo de uso sea bajo y predecible, para usarlo sin riesgos.

## Reglas de negocio

### Pantalla y conversación

1. **RN-1 Pantalla propia.** Se agrega la pantalla «Asistente» al menú, junto a las existentes. Muestra la conversación, una caja de texto y el botón «Enviar».
2. **RN-2 Pregunta válida.** Una pregunta tiene entre 1 y 500 caracteres, sin contar espacios al inicio y al final. Una pregunta vacía no se envía.
3. **RN-3 Espera.** Mientras se espera la respuesta se muestra «Pensando…» y no se puede enviar otra pregunta.
4. **RN-4 Memoria de la conversación.** El asistente tiene en cuenta las preguntas y respuestas anteriores de la conversación en curso, para entender repreguntas (HU-5).
5. **RN-5 Conversación temporal.** La conversación no se guarda: se pierde al recargar la página o al pulsar «Nueva conversación», que la vacía.
6. **RN-6 Largo de la conversación.** Una conversación admite como máximo 20 preguntas. Al llegar al límite se avisa que se inicie una nueva conversación.

### Contenido de las respuestas

7. **RN-7 Solo lectura.** El asistente nunca registra, modifica ni borra productos, entradas, salidas ni categorías. Si se le pide hacerlo, responde que eso se hace en la pantalla correspondiente (Productos, Entradas o Salidas).
8. **RN-8 Datos reales.** Toda cifra de una respuesta (stock, costos, valores, cantidades, fechas, códigos) sale de los datos registrados en el momento de la pregunta. El asistente no inventa cifras: si un producto no existe o no encuentra el dato, lo dice.
9. **RN-9 Mismos cálculos que el sistema.** El stock, el costo promedio y el valor que informa el asistente coinciden con los que muestran Productos y Kardex. El asistente no recalcula el promedio ponderado por su cuenta (principios 2 y 3 de la constitución).
10. **RN-10 Datos que puede consultar.** Los productos (código, nombre, categoría, unidad, stock, costo promedio y valor), el kardex de cada producto (entradas y salidas con fecha, cantidad, costo y saldo), las salidas registradas y las entradas registradas con su proveedor, n.º de factura y fecha de compra, para responder preguntas por proveedor o por factura.
11. **RN-11 Formato.** Responde en español, de forma breve. Los montos van en soles con 2 decimales (por ejemplo, «S/ 12.50»); las cantidades, como enteros con su unidad (por ejemplo, «15 kg»). Si menciona un producto, incluye su código.
12. **RN-12 Tema.** Solo responde sobre el inventario de la tienda. Ante otros temas responde con amabilidad que solo puede ayudar con el inventario.

### Disponibilidad y costo

13. **RN-13 Errores.** Si el servicio de IA no está disponible, no está configurado o no puede responder, se muestra un mensaje claro, la pregunta escrita no se pierde y se puede reintentar. El resto del sistema sigue funcionando igual.
14. **RN-14 Modelo y costo.** El asistente usa el modelo Claude Haiku 5.5 con esfuerzo medio (decisión del usuario, por costo). El modelo y el esfuerzo se pueden cambiar por configuración del servidor, sin modificar el código.
15. **RN-15 Credencial protegida.** La credencial del servicio de IA solo existe en la configuración del servidor: nunca llega al navegador ni al repositorio.
16. **RN-16 Control de gasto.** No se limita el uso por persona ni por dirección IP (decisión del usuario). El gasto se controla con el tope mensual configurado en la cuenta del proveedor de IA.
17. **RN-17 Pruebas sin costo.** Las pruebas automáticas no llaman al servicio de IA real.

## Datos

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Pregunta | texto | sí | 1 a 500 caracteres, sin contar espacios extremos (RN-2) |
| Conversación | lista de preguntas y respuestas | sí | Máximo 20 preguntas; vive solo en la pantalla abierta (RN-5, RN-6) |
| Respuesta | texto | — | En español, con montos en S/ y 2 decimales (RN-11) |

No se agregan tablas ni datos a la base: el asistente solo lee lo que ya existe.

## Criterios de aceptación

- [x] **CA-1.** Dado que entro a «Asistente», entonces veo la conversación vacía, la caja de texto y el botón «Enviar».
- [ ] **CA-2.** Dado que «Arroz extra» tiene 25 kg con costo promedio S/ 3.80, cuando pregunto «¿cuánto arroz extra queda?», entonces la respuesta indica 25 kg y su código, y coincide con lo que muestra Productos.
- [ ] **CA-3.** Dado lo anterior, cuando repregunto «¿y cuánto vale?», entonces la respuesta indica el valor de «Arroz extra» en soles con 2 decimales.
- [ ] **CA-4.** Dado que hay productos con stock 0, cuando pregunto «¿qué productos están sin stock?», entonces la respuesta los lista todos y ninguno con stock.
- [ ] **CA-5.** Dado que hubo salidas en los últimos 7 días, cuando pregunto «¿qué salió esta semana?», entonces la respuesta lista esas salidas con su fecha y cantidad, sin incluir salidas más antiguas.
- [ ] **CA-6.** Dado que se registró una factura del proveedor «Distribuidora Lima» con 3 productos, cuando pregunto «¿qué le compré a Distribuidora Lima?», entonces la respuesta lista esos productos con su cantidad, costo unitario, n.º de factura y fecha de compra.
- [ ] **CA-7.** Dado lo anterior, cuando pregunto por ese n.º de factura, entonces la respuesta indica su proveedor, su fecha y sus 3 productos.
- [ ] **CA-8.** Dado que no existe un producto «Caviar», cuando pregunto por su stock, entonces la respuesta dice que no está registrado y no inventa cifras.
- [ ] **CA-9.** Dado que pido «registra una salida de 5 kg de arroz», entonces no se registra nada y la respuesta indica que se hace desde la pantalla Salidas.
- [ ] **CA-10.** Dado que pregunto algo ajeno al inventario (por ejemplo, el clima), entonces la respuesta indica que solo ayuda con el inventario.
- [x] **CA-11.** Dado que la caja de texto está vacía o solo tiene espacios, entonces no se puede enviar; y con más de 500 caracteres se indica el límite.
- [x] **CA-12.** Dado que envié una pregunta, mientras llega la respuesta veo «Pensando…» y no puedo enviar otra.
- [x] **CA-13.** Dado que pulso «Nueva conversación» o recargo la página, entonces la conversación queda vacía y la siguiente pregunta no tiene en cuenta las anteriores.
- [x] **CA-14.** Dado que hice 20 preguntas en la conversación, entonces se avisa que inicie una nueva y no se envía la pregunta 21.
- [x] **CA-15.** Dado que el servicio de IA falla o no está configurado, cuando envío una pregunta, entonces veo un mensaje claro, conservo mi pregunta para reintentar y las demás pantallas siguen funcionando.
- [x] **CA-16.** Dado que reviso lo que recibe el navegador y el repositorio, entonces la credencial del servicio de IA no aparece en ninguno.
- [x] **CA-17.** Dado que cambio el modelo o el esfuerzo en la configuración del servidor, entonces el asistente los usa sin cambiar el código.
- [x] **CA-18.** Dado que se ejecutan las pruebas automáticas, entonces ninguna llama al servicio de IA real.

## Fuera de alcance

- Registrar, modificar o anular movimientos o productos desde el asistente.
- Guardar las conversaciones o un historial de preguntas.
- Recomendaciones de compra, predicciones de demanda o alertas automáticas.
- Preguntas de ejemplo en la pantalla vacía (decisión del usuario).
- Gráficos, tablas descargables, archivos adjuntos, imágenes o voz.
- Respuestas que aparecen palabra por palabra mientras se escriben: la respuesta se muestra completa al terminar.
- Usuarios, inicio de sesión y límites de uso por persona o por IP.

## Preguntas abiertas

Resueltas el 2026-12-21:

- **P-1.** Límite de 20 preguntas por conversación: se mantiene (RN-6).
- **P-2.** Preguntas por proveedor o por factura: sí (RN-10, HU-3, CA-6 y CA-7).
- **P-3.** Preguntas de ejemplo en la pantalla vacía: no (fuera de alcance).
- **P-4.** Nombre «Asistente»: se mantiene (RN-1).
