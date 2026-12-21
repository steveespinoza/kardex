# Plan técnico: Unidades y categorías de lista

- **Especificación:** [spec.md](spec.md)
- **Estado:** aprobado

## Resumen

- **Unidades.** Las 10 unidades se definen en una constante de la API (`UNIDADES`). La base las protege con un `CHECK` y la web las lee de `GET /api/unidades`, para que la lista exista en un solo lugar del código.
- **Categorías.** Se crea la tabla `categoria` y se cargan las 10 iniciales en la migración. La web las consulta con `GET /api/categorias`, que es solo de lectura.
- **Producto.** Pasa a guardar `categoria_id` en lugar del texto. La API sigue devolviendo el nombre de la categoría en `categoria`, así que Entradas, Salidas y Kardex no cambian.
- **Pantalla de Productos.** El formulario de nuevo producto usa dos `<select>`.

## Cumplimiento de la constitución

- [x] **Alcance mínimo.** Solo se agregan las dos listas de lectura que la web necesita. No hay administración de categorías (RN-4) ni edición de productos.
- [x] **Exactitud del inventario.** No se tocan cálculos ni movimientos.
- [x] **Reglas en el servidor.**
  - La unidad se valida en Pydantic contra `UNIDADES` y además con un `CHECK` en la base (RN-1, RN-2).
  - La categoría se valida en el servicio contra la tabla y además con una clave foránea (RN-5).
  - La unicidad de los nombres de categoría la impone la base (RN-6).
  - La web solo muestra las opciones.
- [x] **Pruebas sobre las reglas críticas.** Hay pruebas de integración para unidad inválida, categoría inexistente, categoría repetida en la base, categoría agregada por SQL y ausencia de rutas de escritura.

## Modelo de datos

Migración `0002_unidades_y_categorias`:

1. **Colación nueva.** `CREATE COLLATION sin_tildes (provider = icu, locale = 'und-u-ks-level1', deterministic = false)`. Compara sin distinguir mayúsculas ni tildes.
2. **Tabla nueva `categoria`.**
   - Columnas:
     - `id` `Integer`, clave primaria;
     - `nombre` `String(60)` con collation `sin_tildes`, `UNIQUE` (RN-6).
   - `CHECK (nombre = btrim(nombre) AND nombre <> '')`, para que « Abarrotes » no pase como otra categoría (CA-8).
3. **Carga inicial.** Inserta las 10 categorías de RN-3.
4. **Cambios en `producto`.**
   - Se agrega `categoria_id` `Integer`, con `FOREIGN KEY → categoria(id)` `ON DELETE RESTRICT`.
   - Se llena así:
     - si el texto anterior coincide con una categoría, se usa esa (la comparación aplica la colación);
     - si no coincide, se usa «Otros».
   - Luego `categoria_id` pasa a `NOT NULL` y se elimina la columna `categoria`.
5. **Unidad de `producto`.**
   - Las unidades fuera de la lista se reemplazan por `unidad`.
   - Se agrega `CHECK (unidad IN ('unidad','kg','g','litro','ml','metro','caja','paquete','docena','bolsa'))` (RN-1).
6. **`downgrade`.** Vuelve a crear la columna de texto `categoria` con el nombre de la categoría y quita el `CHECK`, la tabla y la colación.

Los pasos 4 y 5 solo existen para que la migración no falle si quedan productos. Según RN-9, no hace falta conservar esos valores; se reemplazan por valores válidos en lugar de borrar productos.

**Modelos.**
- `Categoria` es nuevo.
- `Producto` cambia:
  - `categoria_id` es la clave foránea;
  - `categoria` es la relación, con `lazy="joined"` para no hacer una consulta por fila;
  - `CheckConstraint` sobre `unidad`.

## API

| Método | Ruta | Entrada | Respuesta | Errores |
|---|---|---|---|---|
| GET | `/api/unidades` | — | `["unidad","kg",…]` en el orden de RN-1 | — |
| GET | `/api/categorias` | — | `[{"id","nombre"}]` en orden alfabético ICU | — |
| POST | `/api/productos` | `{"nombre","categoria_id","unidad"}` | 201 con el producto; `categoria` sigue siendo el **nombre** y se agrega `categoria_id` | 400 `VALIDACION` (unidad fuera de la lista); 400 `CATEGORIA_NO_ENCONTRADA` con `detalle.campos.categoria_id`; 409 por nombre de producto repetido (sin cambios) |

- `/api/categorias` solo acepta `GET`. Cualquier otro método responde 405 (CA-10).
- El campo de entrada cambia de `categoria` (texto) a `categoria_id`. Con `extra="forbid"`, quien envíe `categoria` recibe 400.

## Backend

- **`app/catalogos.py` (nuevo).** `UNIDADES`, una tupla con las 10 unidades.
- **`schemas.py`.**
  - `ProductoNuevo` cambia a `categoria_id: EnteroPositivo` y `unidad: Literal[*UNIDADES]`.
  - Mensaje de error de la unidad: «Elige una unidad de la lista».
  - `producto_a_dict` devuelve `categoria` (nombre) y `categoria_id`.
- **`errors.py`.** `CategoriaNoEncontrada` responde 400 con el mensaje «Elige una categoría de la lista» en el campo `categoria_id`.
- **`services/inventario.crear_producto(nombre, categoria_id, unidad)`.**
  - Primero comprueba que la categoría exista; si no, lanza `CategoriaNoEncontrada`.
  - El resto no cambia.
  - Si una categoría se borra justo en ese momento, la clave foránea la protege.
- **`services/consultas.listar_categorias()`.** Ordena con `ORDEN_ALFABETICO` (ICU) y luego por `id`.
- **Blueprint nuevo `catalogos.py`.**
  - `GET /api/unidades` y `GET /api/categorias`.
  - Se registra en `create_app`.
- **Pruebas.** En el fixture `bd_limpia`, `TRUNCATE` deja fuera `categoria` y borra las categorías que no sean las 10 iniciales. Si no, las pruebas perderían la carga inicial de la migración.

## Frontend

- **`api/catalogos.js`:** `listarUnidades` y `listarCategorias`.
- **`hooks/consultas.js`:** `useUnidades` y `useCategorias`, con `staleTime: Infinity` porque solo cambian por fuera del sistema y basta con recargar la página.
- **`pages/Productos.jsx`.**
  - Formulario:
    - Categoría es un `<select>` con «Selecciona…» y las categorías, con `id` como valor.
    - Unidad es un `<select>` con «Selecciona…» y las 10 unidades.
    - Ninguna opción viene elegida (CA-1, CA-2).
  - Validación con zod:
    - `categoria_id` usa el mismo validador de id que `producto_id` (texto no vacío que se convierte a número), con el mensaje «Selecciona una categoría»;
    - `unidad` usa «Selecciona una unidad» (CA-3).
  - Los errores de la API se muestran en los campos `categoria_id` y `unidad`.
  - La tabla de productos no cambia, porque `categoria` sigue siendo el nombre.
- **Pruebas web.**
  - En `test/respuestas.json` se capturan de la API real `unidades`, `categorias`, el nuevo `producto_creado` y `error_categoria_no_encontrada`.
  - Se agregan sus manejadores MSW.

## Pruebas

**API: integración, `tests/integracion/test_catalogos.py` (nuevo).**
- `GET /api/unidades` devuelve las 10 en orden (CA-1).
- `GET /api/categorias` devuelve las 10 en orden alfabético (CA-2).
- Una categoría insertada por SQL aparece en su lugar alfabético (CA-7).
- Insertar «abarrotes», «Abárrotes» o « Abarrotes » falla con `IntegrityError` (CA-8).
- `POST`, `PUT` y `DELETE` sobre `/api/categorias` responden 405 (CA-10).

**API: integración, `test_productos.py`.**
- Crear un producto con `categoria_id` y `unidad` válidos devuelve el nombre de la categoría (CA-4).
- `unidad: "kilo"` devuelve 400 en el campo `unidad` (CA-5).
- Un `categoria_id` inexistente devuelve 400 en el campo `categoria_id` (CA-6).
- Enviar `categoria` como texto devuelve 400.
- Se ajustan `ayudas.crear_producto` y las pruebas actuales.

**API: unitarias, `test_esquemas.py`.** Unidad fuera de la lista y `categoria_id` que no es entero.

**API: migración.** Antes de cambiar `conftest.py` se comprueba a mano `downgrade` → `upgrade` sobre la base de pruebas, con productos de categorías y unidades libres. Deben terminar en «Otros» y «unidad», o enlazados si coinciden.

**Web, `Productos.test.jsx`.**
- Las listas aparecen en su orden y sin opción elegida (CA-1, CA-2).
- Sin unidad ni categoría se marcan los campos y no se envía nada (CA-3).
- El registro envía `categoria_id` como número y `unidad` (CA-4).
- El error `categoria_id` de la API se muestra junto al campo.

**Web, Entradas, Salidas y Kardex.** Sus pruebas actuales siguen pasando sin cambios (CA-9).

**Navegador.**
- Probar el alta de un producto a 1024 px.
- Agregar «Mascotas» por SQL en la base de pruebas y recargar (CA-7).

## Riesgos y decisiones

- **La lista de unidades se sirve desde la API y no se repite en la web.** Así queda en un solo lugar del código, tal como pide «hardcodeadas», sin que la web y la API puedan quedar distintas. El `CHECK` de la migración es una copia fija, la de esta versión. Cambiar la lista más adelante exigirá otra migración, lo que encaja con RN-1: no se cambia desde la base.
- **Colación ICU no determinista para la unicidad.** Así la base aplica RN-6 por sí sola, incluso cuando se inserta por SQL directo, que es la única forma de agregar categorías.
  - Se descartó `unaccent`, porque necesita una extensión y una función envoltorio `IMMUTABLE` para poder indexarse.
  - Límite: a ese nivel ICU también iguala la ñ y la n. Para nombres de categoría se acepta.
- **El JSON de salida mantiene `categoria` como nombre.** Así Entradas, Salidas, Kardex y la tabla de Productos no cambian. Solo cambia la entrada del `POST`.
- **Se reemplazan los datos anteriores en vez de vaciar la base.** RN-9 permite no conservarlos, pero borrar productos borraría también entradas y movimientos. Reasignarlos a «Otros» y «unidad» es lo menos destructivo y la migración no falla en Neon.
- **Despliegue.** Render aplica la migración al arrancar (`db upgrade` en el startCommand). La API y la web deben desplegarse juntas: la web anterior envía `categoria` como texto y la API nueva la rechazaría.
- **Documentos.**
  - `ARQUITECTURA.md` (modelo de `producto` y la tabla nueva) y `README.md` (endpoints) se actualizan en este PR.
  - La regla «unidad y categoría en texto libre» de `CLAUDE.md` (local) también se actualiza.
