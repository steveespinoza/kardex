# Especificación: Buscador de productos

- **ID:** 003
- **Estado:** implementada
- **Fecha:** 2026-12-21

## Objetivo

Cuando hay muchos productos, elegir uno en una lista desplegable obliga a recorrerla entera. Esta funcionalidad cambia el campo Producto de Entradas, Salidas y Kardex por un buscador: el usuario escribe parte del nombre o del código y elige entre las coincidencias.

## Historias de usuario

- **HU-1.** Como encargado, quiero escribir parte del nombre de un producto y ver solo los que coinciden, para elegirlo sin recorrer toda la lista.
- **HU-2.** Como encargado, quiero buscar también por código (`P-0001`), para usar el dato que tengo a mano.
- **HU-3.** Como encargado, quiero elegir el producto solo con el teclado, para registrar rápido.

## Reglas de negocio

1. **RN-1 Pantallas.** El campo Producto es un buscador en las líneas de Entradas, en Salidas y en Kardex.
2. **RN-2 Inicio de la búsqueda.** Las coincidencias se muestran a partir del 3.er carácter escrito. Con 1 o 2 caracteres no se muestra ninguna sugerencia, solo una indicación de que se escriban al menos 3. Los espacios al inicio y al final no cuentan.
3. **RN-3 Coincidencia.** Un producto coincide si el texto escrito aparece en cualquier parte de su nombre o de su código, sin distinguir mayúsculas, minúsculas ni tildes («azu» encuentra «Azúcar»; «p-00» encuentra «P-0001»).
4. **RN-4 Orden de las sugerencias.** Las coincidencias se muestran en orden alfabético por nombre, igual que la lista de Productos (CA-22 de 001), con su código y su unidad.
5. **RN-5 Sin coincidencias.** Si nada coincide, se indica «Sin coincidencias» y el campo queda sin producto.
6. **RN-6 Elección obligatoria.** Solo cuenta como producto elegido el que se selecciona de las sugerencias. Escribir un texto sin elegirlo deja el campo vacío y, al enviar, se muestra el mismo error de producto obligatorio de hoy.
7. **RN-7 Cambiar la elección.** Si el usuario modifica el texto después de elegir, la elección se pierde hasta que elija de nuevo.
8. **RN-8 Comportamiento sin cambios.** Se mantiene lo que depende del producto elegido: unidad automática y producto repetido en Entradas (002), stock disponible en Salidas y carga del kardex en Kardex.
9. **RN-9 Teclado y accesibilidad.** Con flechas arriba y abajo se recorren las sugerencias, Enter elige la marcada y Esc las cierra. El campo conserva su etiqueta y su mensaje de error para lectores de pantalla.

## Datos

No hay datos nuevos. Se buscan los productos ya registrados (nombre y código).

## Criterios de aceptación

- [x] **CA-1.** Dado que existen Arroz, Azúcar y Aceite, cuando escribo «az» en el campo Producto, entonces no veo sugerencias y se me indica que escriba al menos 3 caracteres.
- [x] **CA-2.** Dado lo anterior, cuando escribo «azu», entonces veo solo «Azúcar» con su código y unidad.
- [x] **CA-3.** Dado un producto «Azúcar», cuando escribo «AZU» o «azú», entonces aparece en las sugerencias.
- [x] **CA-4.** Dado un producto con código P-0002, cuando escribo «p-0002» o «0002», entonces aparece en las sugerencias.
- [x] **CA-5.** Dado que escribo «xyz» y ningún producto coincide, entonces veo «Sin coincidencias».
- [x] **CA-6.** Dado que hay varias coincidencias, cuando se muestran, entonces están en orden alfabético por nombre.
- [x] **CA-7.** Dado que escribo «arr», cuando bajo con la flecha y presiono Enter, entonces queda elegido Arroz y se cierran las sugerencias.
- [x] **CA-8.** Dado que escribí «arr» sin elegir ninguna sugerencia, cuando envío el formulario, entonces se muestra el error de producto obligatorio y no se registra nada.
- [x] **CA-9.** Dado que elegí Arroz, cuando borro un carácter del texto, entonces el campo queda sin producto elegido.
- [x] **CA-10.** Dado que elijo un producto en una línea de Entradas, entonces la unidad se llena sola y elegir el mismo producto en otra línea sigue marcando «Producto repetido».
- [x] **CA-11.** Dado que elijo un producto en Salidas, entonces se muestra su stock disponible como hoy.
- [x] **CA-12.** Dado que elijo un producto en Kardex, entonces se muestran sus movimientos como hoy.
- [x] **CA-13.** Dado que las sugerencias están abiertas, cuando presiono Esc, entonces se cierran sin cambiar la elección.

## Fuera de alcance

- Buscar por categoría, unidad u otros campos.
- Crear un producto nuevo desde el buscador.
- Búsqueda en el servidor o paginación de productos: se busca sobre la lista de productos que la web ya carga.
- Cambios en la pantalla de Productos.

## Preguntas abiertas

- Ninguna. Resueltas con el usuario: inicio al 3.er carácter, en Entradas, Salidas y Kardex, por nombre o código.
