# Especificación: Unidades y categorías de lista

- **ID:** 004
- **Estado:** implementada
- **Fecha:** 2026-12-21

## Objetivo

Hoy la unidad y la categoría de un producto se escriben a mano. Por eso un mismo concepto puede quedar escrito de varias formas («kg», «Kg», «kilo»). Con esta funcionalidad ambos campos se eligen de una lista desplegable al registrar un producto.

- La lista de **unidades** es fija y no se cambia desde el sistema.
- La lista de **categorías** se guarda en la base de datos. Solo se amplía con una consulta directa a la base, no desde la web.

## Historias de usuario

- **HU-1.** Como encargado, quiero elegir la unidad de una lista al registrar un producto, para que todas se escriban igual.
- **HU-2.** Como encargado, quiero elegir la categoría de una lista, para agrupar los productos sin variantes de escritura.
- **HU-3.** Como administrador de la base, quiero agregar una categoría con una consulta directa, para ampliar la lista sin cambiar el código.

## Reglas de negocio

1. **RN-1 Unidades fijas.** Las unidades válidas son exactamente estas 10, en este orden: `unidad`, `kg`, `g`, `litro`, `ml`, `metro`, `caja`, `paquete`, `docena`, `bolsa`. No se pueden agregar, cambiar ni quitar desde el sistema ni desde la base de datos.
2. **RN-2 Unidad de la lista.** Un producto nuevo solo se registra con una de las unidades de RN-1. Cualquier otro valor se rechaza.
3. **RN-3 Categorías en la base.** Las categorías se guardan en la base de datos. Al instalar esta versión quedan registradas estas 10: Abarrotes, Bebidas, Lácteos, Carnes y embutidos, Frutas y verduras, Panadería, Snacks y golosinas, Limpieza, Cuidado personal, Otros.
4. **RN-4 Categorías solo por la base.** La web y la API no permiten crear, renombrar ni eliminar categorías. Se agregan con una consulta directa a la base. Una categoría agregada así aparece en la lista sin cambiar el código.
5. **RN-5 Categoría existente.** Un producto nuevo solo se registra con una categoría que exista en la base. Si la categoría no existe, se rechaza.
6. **RN-6 Nombre de categoría único.** No puede haber dos categorías con el mismo nombre, sin distinguir mayúsculas, tildes ni espacios al inicio o al final.
7. **RN-7 Orden de la lista.** Las categorías se muestran en orden alfabético, con el mismo criterio que la lista de productos (CA-22 de 001). Las unidades se muestran en el orden de RN-1.
8. **RN-8 Lo demás no cambia.** El producto sigue mostrando el nombre de su categoría y su unidad en Productos, Entradas, Salidas y Kardex. La unidad de una entrada sigue siendo la del producto (RN-7 de 001).
9. **RN-9 Datos anteriores.** No hay que conservar las categorías ni las unidades escritas a mano antes de esta versión (decisión del usuario: no hay datos reales que cuidar).

Esta especificación reemplaza la regla «unidad y categoría en texto libre» de la spec 001.

## Datos

**Categoría (nueva, en la base de datos)**

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Nombre | texto | sí | No vacío, único (RN-6) |

**Producto (cambios)**

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| Categoría | categoría existente | sí | RN-5 |
| Unidad | una de la lista fija | sí | RN-1, RN-2 |

## Criterios de aceptación

- [x] **CA-1.** Dado que abro «Nuevo producto», cuando despliego Unidad, entonces veo las 10 unidades de RN-1 en ese orden y ninguna está elegida.
- [x] **CA-2.** Dado que abro «Nuevo producto», cuando despliego Categoría, entonces veo las 10 categorías iniciales en orden alfabético y ninguna está elegida.
- [x] **CA-3.** Dado que registro un producto sin elegir unidad o categoría, entonces se marca el campo que falta y no se registra nada.
- [x] **CA-4.** Dado que registro «Arroz» con categoría Abarrotes y unidad kg, entonces se crea y la lista de productos muestra Abarrotes y kg.
- [x] **CA-5.** Dado que alguien envía a la API una unidad fuera de la lista (por ejemplo «kilo»), entonces se rechaza indicando el campo Unidad.
- [x] **CA-6.** Dado que alguien envía a la API una categoría que no existe, entonces se rechaza indicando el campo Categoría.
- [x] **CA-7.** Dado que se agrega la categoría «Mascotas» con una consulta directa a la base, cuando vuelvo a abrir «Nuevo producto», entonces «Mascotas» aparece en la lista en su lugar alfabético.
- [x] **CA-8.** Dado que se intenta agregar en la base una categoría «abarrotes» o « Abarrotes », entonces la base la rechaza por repetida.
- [x] **CA-9.** Dado un producto registrado con su unidad, cuando registro una entrada o una salida de él, entonces la unidad se muestra como hoy.
- [x] **CA-10.** Dado que no hay forma en la web ni en la API de crear, editar o eliminar categorías, entonces solo se pueden consultar.

## Fuera de alcance

- Pantalla o endpoint para administrar categorías o unidades.
- Editar la categoría o la unidad de un producto ya registrado (hoy no se editan productos).
- Filtrar o agrupar productos por categoría.
- Conversión entre unidades (por ejemplo de g a kg).

## Preguntas abiertas

- Ninguna. Resueltas con el usuario: las 10 unidades y las 10 categorías propuestas, y no hay que conservar los datos anteriores.
