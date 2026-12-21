# Plan técnico: Buscador de productos

- **Especificación:** [spec.md](spec.md)
- **Estado:** aprobado

## Resumen

Se crea un componente propio `BuscadorProducto` que sigue el patrón *combobox* de WAI-ARIA: un campo de texto con una lista de sugerencias. Filtra en el navegador la lista de productos que la web ya obtiene con `useProductos`. Ese componente reemplaza los tres `<select>` de producto. No cambian la API ni la base de datos.

## Cumplimiento de la constitución

- [x] **Alcance mínimo.** Solo se cambia el control de elección de producto. Lo que se envía a la API sigue igual (`producto_id`), y la unidad, el stock y el kardex siguen dependiendo del id elegido (RN-8).
- [x] **Exactitud del inventario.** No se toca ningún cálculo ni ningún movimiento.
- [x] **Reglas en el servidor.** La API sigue validando que el producto exista (404 por línea) y que no se repita (400). El buscador solo ayuda a elegir; un id inválido lo rechaza el servidor igual que hoy.
- [x] **Pruebas sobre las reglas críticas.** Hay pruebas unitarias del filtro (mínimo de 3 caracteres, tildes, código) y pruebas de interfaz de cada pantalla.

## Modelo de datos

Sin cambios.

## API

Sin cambios. Se usa `GET /api/productos`, que ya devuelve los productos en orden alfabético con colación ICU (CA-22 de 001).

## Backend

Sin cambios.

## Frontend

### `web/src/utils/busqueda.js` (nuevo)

- `normalizar(texto)`:
  - quita los espacios al inicio y al final y pasa todo a minúsculas;
  - quita los acentos (á, é, í, ó, ú, ü) con `normalize("NFD")` y elimina las marcas combinantes, pero **conserva la ñ** para que «ñame» y «name» no se confundan.
- `MINIMO_CARACTERES = 3`.
- `filtrarProductos(productos, consulta)`:
  - devuelve `[]` si la consulta normalizada tiene menos de 3 caracteres (RN-2);
  - si no, devuelve los productos cuyo nombre o código normalizado contiene la consulta (RN-3);
  - mantiene el orden en que llegan de la API, que ya es alfabético (RN-4).

### `web/src/components/BuscadorProducto.jsx` (nuevo)

Recibe estas props: `id`, `productos`, `valor` (id elegido como texto, `""` si no hay), `onCambiar(id)`, `onBlur`, y `aria-invalid`/`aria-describedby` que llegan desde `FormField`. Por eso encaja dentro de `FormField` sin cambiarlo.

- **Marcado ARIA:**
  - El `input` lleva `role="combobox"`, `aria-autocomplete="list"`, `aria-expanded`, `aria-controls` y `aria-activedescendant`.
  - La lista es un `ul role="listbox"` y cada sugerencia es un `li role="option"` con `aria-selected`.
  - Cada sugerencia muestra el nombre, el código y la unidad.
- **Estado interno:** `texto`, `editando`, `abierto` e `indiceActivo`.
  - Mientras se escribe, el campo muestra el texto tecleado.
  - Si no se está escribiendo, muestra el nombre del producto elegido, o vacío si no hay ninguno.
  - Así, cuando el formulario hace `reset`, el campo se vacía solo, sin efectos que sincronicen estados.
- **Al escribir:** se guarda el texto, se abre la lista y se llama a `onCambiar("")`. Escribir siempre anula la elección anterior (RN-6 y RN-7).
- **Al elegir** con un clic (`onMouseDown` con `preventDefault`, para que el campo no pierda el foco antes) o con Enter sobre la sugerencia activa: se llama a `onCambiar(id)`, se deja de editar y se cierra la lista.
- **Teclado** (RN-9):
  - ↓ y ↑ mueven la sugerencia activa.
  - Enter elige la activa; si la lista está abierta, también evita que se envíe el formulario.
  - Esc cierra la lista sin cambiar la elección (CA-13).
- **Mensajes** dentro de un elemento con `role="status"`:
  - con 1 o 2 caracteres: «Escribe al menos 3 caracteres» (CA-1);
  - si nada coincide: «Sin coincidencias» (CA-5);
  - mientras cargan los productos: «Cargando productos…».

### Integración en las pantallas

- **`pages/Entradas.jsx`:** el `<select>` de cada línea pasa a ser un `Controller` de React Hook Form con `name="lineas.${i}.producto_id"` que muestra `BuscadorProducto`. No cambian el esquema zod, la detección de repetidos ni `unidadDe` (CA-10).
- **`pages/Salidas.jsx`:** también pasa a un `Controller` con `name="producto_id"`. `useWatch` sigue mostrando el stock (CA-11).
- **`pages/Kardex.jsx`:** se usa `BuscadorProducto` con el `useState` actual (`valor={productoId}` y `onCambiar={setProductoId}`) (CA-12).

### `web/src/estilos.css`

- Clases `.buscador`, `.buscador-lista`, `.buscador-opcion` (con `[aria-selected="true"]` resaltada) y `.buscador-aviso`.
- Se usan los tokens del estilo Vintage y se verifica el contraste de la opción activa.
- La lista ocupa espacio en la página, no flota encima (ver «Riesgos»), con una altura máxima y desplazamiento interno.

## Pruebas

**Unitarias, `utils/busqueda.test.js`:**
- `normalizar`: quita mayúsculas, tildes y espacios, y conserva la ñ.
- `filtrarProductos`: no devuelve nada con 0, 1 o 2 caracteres; devuelve coincidencias con 3; encuentra por nombre en cualquier parte («zuc» → Azúcar); encuentra por código («0002», «p-0002»); conserva el orden de entrada.

**Componente, `components/BuscadorProducto.test.jsx`:**
- CA-1, CA-2, CA-3, CA-5 y CA-6.
- CA-7: elegir con flechas y Enter, y también con un clic.
- CA-9: cambiar el texto anula la elección.
- CA-13: Esc cierra sin cambiar.
- Atributos ARIA: `aria-expanded` y `aria-activedescendant`.

**Pantallas (MSW con las respuestas reales ya capturadas):**
- Se agrega un helper `elegirProducto(user, etiqueta, texto, nombre)` en `src/test/` y reemplaza los `selectOptions` actuales de `Entradas.test.jsx`, `Salidas.test.jsx` y `Kardex.test.jsx`.
- **Entradas:** CA-8 (escribir sin elegir da el error de producto obligatorio y no se envía nada) y CA-10 (la unidad se llena sola y se detecta el repetido).
- **Salidas:** CA-8 y CA-11 (se muestra el stock).
- **Kardex:** CA-12 (se cargan los movimientos).

**Verificación manual en el navegador:** las tres pantallas a 1024 px, uso solo con teclado, y la lista dentro de la tabla de líneas de Entradas.

## Riesgos y decisiones

- **Componente propio en lugar de una librería** (react-select, Downshift, el `<datalist>` nativo):
  - `<datalist>` no permite exigir el mínimo de 3 caracteres ni que se elija de la lista, y cada navegador lo muestra distinto.
  - Una librería agrega una dependencia y estilos que habría que adaptar al estilo Vintage.
  - El patrón *combobox* es pequeño y se puede probar con Testing Library. Ya se tomó la misma decisión con el `Modal`.
- **Filtrado en el navegador:** la web ya descarga todos los productos y es una sola tienda, así que no hace falta un endpoint de búsqueda (fuera de alcance según la spec).
- **Lista dentro de la página, no flotante:** la tabla de líneas está dentro de `.tabla-contenedor`, que tiene desplazamiento horizontal y recortaría una lista flotante. Al ocupar espacio, la fila crece mientras la lista está abierta. Se acepta para no posicionar la lista con JavaScript.
- **La ñ se conserva:** en español «ñ» es una letra distinta de «n». Solo se ignoran los acentos.
