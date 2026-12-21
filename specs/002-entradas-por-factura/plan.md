# Plan técnico: Entradas por factura

- **Especificación:** [spec.md](spec.md)
- **Estado:** aprobado

## Resumen

La API recibe en una sola petición la cabecera (proveedor, n.º de factura y fecha) y la lista de líneas. Registra todas las entradas en **una única transacción**: si una línea falla, se revierte todo (RN-5). Cada línea reutiliza el mismo cálculo y el mismo guardado de una entrada individual, así que el promedio ponderado sigue en un solo lugar. En la web, la pantalla de Entradas pasa a ser un formulario con cabecera y una tabla editable de líneas, hecha con `useFieldArray` de React Hook Form. Se quita la tabla de entradas registradas. No cambia la base de datos.

## Cumplimiento de la constitución

- [x] **Alcance mínimo:** no se crea una tabla ni un código de factura. Las entradas siguen siendo independientes y solo comparten tres campos. Tampoco se agregan edición, anulación ni consulta de facturas.
- [x] **Exactitud del inventario:**
  - Cada línea pasa por `calcular_entrada`, el mismo promedio ponderado de la spec 001, con `Decimal`.
  - Las líneas se aplican en el orden de la lista, cada una sobre el saldo que dejó la anterior.
  - Las entradas no reducen el stock, así que el `CHECK saldo_cantidad >= 0` no se ve afectado.
- [x] **Reglas en el servidor:**
  - La API valida la cabecera, cada línea, el mínimo de 1 línea, el máximo de 50, los productos repetidos y la existencia de cada producto.
  - La web repite estas validaciones solo para comodidad del usuario.
  - El subtotal y el total no viajan a la API.
- [x] **Pruebas sobre las reglas críticas:** hay pruebas de integración para el todo o nada (se verifica que no queda ninguna entrada ni movimiento), los repetidos, el límite, el orden de los códigos y los saldos resultantes.

## Modelo de datos

Sin cambios ni migraciones. Cada línea genera una fila en `entrada` y otra en `movimiento`, igual que hoy.

## API

| Método | Ruta | Entrada | Respuesta | Errores |
|---|---|---|---|---|
| POST | `/api/entradas/factura` | `{proveedor, nro_factura, fecha_compra, lineas: [{producto_id, cantidad, costo_unitario}]}` con 1 a 50 líneas | 201: `{"entradas": [ ... ]}`, cada una con el mismo formato que `POST /api/entradas` y en el orden de la lista | 400 `VALIDACION`; 400 `PRODUCTO_REPETIDO`; 404 `PRODUCTO_NO_ENCONTRADO` |

**Errores por línea.** Los errores de una línea usan la ruta del campo en `detalle.campos`, por ejemplo `"lineas.1.cantidad": "Debe ser mayor que 0"`. Así la web los coloca junto al campo exacto. El formato de error ya produce esa ruta a partir de Pydantic.

- **Repetido:** marca la segunda aparición, por ejemplo `"lineas.1.producto_id": "Producto repetido en la factura"`.
- **Producto inexistente:** marca `"lineas.N.producto_id"`.
- **Lista fuera de rango (0 o más de 50 líneas):** marca `"lineas"`.

`POST /api/entradas` y `GET /api/entradas` se mantienen sin cambios, con sus pruebas. La web deja de usarlos, pero siguen siendo parte de la API y no estorban.

## Backend

**`schemas.py`**
- `LineaFactura`: `producto_id`, `cantidad` y `costo_unitario`, con los mismos tipos estrictos que `EntradaNueva`.
- `FacturaNueva`: cabecera con fecha no futura y `lineas: list[LineaFactura]` con `min_length=1` y `max_length=50`.
- Ambos con `extra="forbid"`.

**`services/inventario.py`**
- Se extrae `_agregar_entrada(producto, cabecera, linea)` de `registrar_entrada`: calcula, asigna el código y agrega la entrada y su movimiento. `registrar_entrada` pasa a usarla, sin cambiar su comportamiento.
- `registrar_factura(proveedor, nro_factura, fecha_compra, lineas)` hace, dentro de un único `_transaccion()`:
  1. Revisa los productos repetidos y lanza `ProductoRepetido` con el índice de la línea (RN-6). Esta revisión va antes de bloquear nada.
  2. Bloquea con `FOR UPDATE` los productos distintos, **ordenados por id**. Siempre en el mismo orden, para que dos facturas simultáneas con los mismos productos no se bloqueen mutuamente (deadlock). Si un producto no existe, lanza `ProductoNoEncontrado` con la línea.
  3. Recorre las líneas en el orden de la lista y llama a `_agregar_entrada` por cada una (RN-7).
  4. Cualquier excepción revierte todo (RN-5).

**`errors.py`**
- `ProductoRepetido`: 400, código `PRODUCTO_REPETIDO`.
- `ProductoNoEncontrado` acepta un campo opcional para `detalle.campos`.

**`blueprints/entradas.py`**
- Nueva ruta `POST /factura` que valida con `FacturaNueva`, llama al servicio y devuelve 201.

## Frontend

**`pages/Entradas.jsx`** (se reescribe)
- **Cabecera:** proveedor, n.º de factura y fecha (por defecto hoy, `max` = hoy).
- **Tabla de líneas** dentro de `.tabla-contenedor`, con desplazamiento horizontal en pantallas chicas. Columnas:
  - Producto: selector en orden alfabético, como en la spec 001 (CA-21).
  - Unidad: solo lectura.
  - Cantidad.
  - Costo unitario.
  - Subtotal: solo lectura, en cifra.
  - Botón «Quitar»: deshabilitado si queda una sola línea.
- **Pie de la tabla:**
  - Botón «Agregar producto», deshabilitado al llegar a 50 líneas (CA-10).
  - **Total de la factura**, sumado con la misma aritmética exacta de `utils/formato` (texto y BigInt, sin float).
  - Botón «Registrar factura».
- **Etiquetas accesibles por línea:** «Producto (línea 2)», «Cantidad (línea 2)», etc., con texto solo para lectores de pantalla y encabezados de columna visibles.
- **Validación con zod:**
  - Esquema con `lineas` de 1 a 50.
  - Un `superRefine` que marca los productos repetidos en `lineas.N.producto_id`.
  - Las reglas por campo vienen de `utils/validacion`.
- **Al registrar con éxito:** muestra «Entradas E-0005 a E-0006 registradas.» (o el código único si hubo una sola) y deja el formulario con una línea vacía y la fecha de hoy (CA-5).
- **Errores:** `aplicarErroresDelServidor` aprende a aceptar rutas `lineas.N.campo` y las asigna con `setError` al campo de esa línea (CA-6, CA-7).

**Limpieza en la web**
- Se eliminan `listarEntradas`, `useEntradas` y `registrarEntrada`, que quedan sin uso.
- `api/entradas.js` exporta `registrarFactura`.
- El hook `useRegistrarFactura` invalida productos y kardex.

## Pruebas

**API: `tests/integracion/test_entradas_factura.py`**

| Caso | Qué verifica |
|---|---|
| CA-4 | Dos líneas generan dos entradas con códigos consecutivos en orden, las tres columnas de la cabecera iguales y los saldos 10 / 5.00 y 4 / 3.25 |
| CA-9 | El kardex de Arroz muestra la entrada de la factura con su código, cantidad, costo y saldo |
| RN-7 | El mismo producto con stock previo: la línea aplica el promedio sobre el saldo vigente |
| CA-6 | La línea 2 con cantidad 0 da 400 con `lineas.1.cantidad`, y no se creó ninguna entrada ni movimiento |
| CA-7 | Un producto repetido da 400 `PRODUCTO_REPETIDO` con `lineas.1.producto_id`, sin guardar nada |
| CA-8 | Sin proveedor da 400 con `proveedor`; con fecha futura da 400 con `fecha_compra` |
| CA-10 | 0 líneas o 51 líneas dan 400 con `lineas` |
| Producto inexistente | La línea 2 da 404 con `lineas.1.producto_id` y la línea 1 no queda guardada |
| Campos extra | `subtotal` o `unidad` en una línea dan 400 |

**API: `tests/unit/test_esquemas.py`**
- Tipos estrictos en `LineaFactura`: `"5"`, `5.0` y `true` se rechazan.

**Web: `pages/Entradas.test.jsx`** (se reescribe, conservando la cobertura de CA-10, 11, 12 y 18 de la spec 001)

| Caso | Qué verifica |
|---|---|
| CA-1 | No hay tabla de entradas registradas |
| CA-2 | Agregar y quitar líneas; mínimo una |
| CA-3 | Subtotales y total S/ 68.00 |
| CA-4, CA-5 | El cuerpo enviado no lleva unidad ni subtotal; mensaje con los códigos; formulario reiniciado |
| CA-6, CA-7 | Errores por línea, tanto locales como devueltos por la API |
| CA-8 | Errores de la cabecera |
| CA-10 | El botón se deshabilita en 50 líneas |

- Las respuestas de la API para MSW se capturan de la API real y se agregan a `respuestas.json`: `factura_creada`, `error_validacion_factura` y `error_producto_repetido`.

**Manual:** CA-1 a CA-10 en el navegador con la API sobre la base de pruebas.

## Riesgos y decisiones

- **Un endpoint por lote en vez de N llamadas a `POST /api/entradas` desde la web:** solo una transacción en el servidor garantiza el todo o nada (RN-5). Con N llamadas, un fallo a mitad dejaría la factura registrada a medias.
- **Bloqueo en orden de id:** evita bloqueos mutuos entre dos facturas simultáneas con productos en común. Una salida simultánea del mismo producto espera a que termine la factura, igual que hoy.
- **Códigos consecutivos (RN-7):** las secuencias de PostgreSQL entregan números crecientes dentro de la transacción. Una entrada registrada a la vez por otra persona podría tomar un número intermedio, y una factura rechazada consume números sin usarlos. Ya pasa en la spec 001 y no afecta al inventario. En el uso normal, una sola persona en la tienda, los códigos de una factura salen contiguos.
- **Se mantienen `GET` y `POST /api/entradas`:** quitarlos rompería pruebas y no aporta nada. La web solo deja de usarlos.
- **Tabla editable con `useFieldArray`:** es parte de React Hook Form, que ya se usa, así que no se agrega ninguna librería.
- **Tiempo de respuesta:** 50 líneas significan 50 cálculos en una transacción, del orden de milisegundos. No hay riesgo de timeout en el plan gratuito de Render.
