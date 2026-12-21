# Plan técnico: Paginación y datos de prueba

- **Especificación:** [spec.md](spec.md)
- **Estado:** aprobado

## Resumen

Las tres listas (`GET /api/productos`, `GET /api/salidas` y `GET /api/kardex/<id>`) reciben `?pagina=N` y responden con un sobre común: registros, página, total y número de páginas. `GET /api/productos` acepta además `?q=texto`. Esa búsqueda se hace en PostgreSQL con una función `normalizar()` que quita tildes, conserva la ñ y es equivalente a la de la web. El `BuscadorProducto` deja de filtrar una lista completa: consulta la API con lo escrito y entrega a la pantalla el producto elegido completo. Se retiran `GET /api/entradas` y `POST /api/entradas`, y sus pruebas pasan a usar la factura. Un comando `flask poblar --confirmar` vacía el inventario y lo carga con datos generados por los mismos servicios que usa la web.

## Cumplimiento de la constitución

- [ ] **Alcance mínimo.** Solo se pagina lo que pide la spec: tres listas, tamaño fijo de 20 y botones Anterior/Siguiente. No hay filtros, ni orden elegible, ni salto a una página concreta. El único parámetro nuevo además de `pagina` es `q`, y lo exige RN-9: el buscador tiene que encontrar productos que no están en la página visible. No se agrega ningún endpoint: el buscador reutiliza `GET /api/productos`.
- [ ] **Exactitud del inventario.** No cambia ningún cálculo. El comando de carga no escribe saldos: llama a `inventario.crear_producto`, `registrar_factura` y `registrar_salida`, así que el promedio ponderado, el bloqueo `FOR UPDATE`, los `CHECK` de la base y el rechazo por stock se aplican igual que desde la web (RN-17). El saldo del resumen del kardex se toma de `saldo_actual()`, no del último movimiento de la página que se ve (RN-7).
- [ ] **Reglas en el servidor.** La API valida `pagina` (entero mayor que 0) y `q` (máximo 120 caracteres), calcula el total y aplica el orden de cada lista. La web solo muestra lo que recibe. El límite de 20 sugerencias (RN-10) se cumple porque la búsqueda es la página 1 del mismo listado.
- [ ] **Pruebas sobre las reglas críticas.**
  - Integración: paginación de las tres listas (límites, página fuera de rango, validación), búsqueda (tildes, ñ, código, orden) y retiro de los endpoints.
  - La carga se prueba contra la base de pruebas: conteos, saldos recalculados con promedio ponderado desde los movimientos, fechas y repetibilidad (CA-17 a CA-21).

## Modelo de datos

**Migración `0003_funcion_normalizar`.** Crea la función SQL `normalizar(texto text) RETURNS text`, declarada `IMMUTABLE PARALLEL SAFE`:

```sql
SELECT regexp_replace(
         regexp_replace(normalize(lower(btrim(texto)), NFD), 'n' || U&'\0303', 'ñ', 'g'),
         '[\u0300-\u036f]', '', 'g')
```

Hace lo mismo que `normalizar()` de `web/src/utils/busqueda.js` (spec 003): descompone, rearma la ñ y quita las marcas combinantes. Ya se probó en la base de pruebas (PostgreSQL 18): «Azúcar» → «azucar», «Pingüino» → «pinguino» y «Ñame» → «ñame». `downgrade` elimina la función.

No hay tablas ni columnas nuevas. Con 40 productos no hace falta un índice por expresión.

## API

Sobre común para las listas paginadas:

```json
{ "registros": [...], "pagina": 2, "por_pagina": 20, "total": 45, "paginas": 3 }
```

`paginas` es `ceil(total / 20)` y vale como mínimo 1 si la lista está vacía.

| Método | Ruta | Entrada | Respuesta | Errores |
|---|---|---|---|---|
| GET | `/api/productos` | `?pagina=N` (por defecto 1), `?q=texto` (opcional) | 200, sobre con productos en orden alfabético. Con `q`: solo los que tienen `q` normalizado dentro del nombre o del código | 400 `VALIDACION` con `campos.pagina` o `campos.q` |
| GET | `/api/salidas` | `?pagina=N` | 200, sobre con salidas de la más reciente a la más antigua | 400 `VALIDACION` (`pagina`) |
| GET | `/api/kardex/<id>` | `?pagina=N` | 200, `{ "producto": {... saldo actual}, "movimientos": <sobre> }` por orden de registro | 404 `PRODUCTO_NO_ENCONTRADO`; 400 `VALIDACION` (`pagina`) |
| POST | `/api/entradas/factura` | Sin cambios | Sin cambios | Sin cambios |
| ~~GET~~ | ~~`/api/entradas`~~ | Se retira (RN-12) | — | 404 `NO_ENCONTRADO` |
| ~~POST~~ | ~~`/api/entradas`~~ | Se retira (RN-11) | — | 404 `NO_ENCONTRADO` |

Sobre los retiros: `/api/entradas/factura` es otra ruta, así que `/api/entradas` deja de existir del todo. GET y POST sobre ella responden **404 `NO_ENCONTRADO`**, con el formato de error único de siempre (CA-15).

Una página fuera de rango responde 200 con `registros: []` y el total real (RN-8). `pagina=0`, `-1` o `a` responden 400 con `campos.pagina`, usando los mensajes existentes («Debe ser mayor que 0», «Debe ser un número entero»).

## Backend

- **`app/schemas.py`**
  - `ParametrosLista`: `pagina: int` con `Gt(0)`, por defecto 1. No es `Strict`, porque llega como texto en la URL. Se ignoran los parámetros desconocidos (`extra="ignore"`).
  - `ParametrosProductos(ParametrosLista)`: `q: str` opcional, sin espacios en los extremos y de máximo 120 caracteres.
  - `pagina_a_dict(pagina, serializar)` arma el sobre.
  - Se eliminan `EntradaNueva` y su validador.
- **`app/services/consultas.py`**
  - `POR_PAGINA = 20`.
  - `@dataclass Pagina(registros, pagina, total)` con la propiedad `paginas`.
  - `_paginar(consulta_registros, consulta_total, pagina)` aplica `offset((pagina - 1) * 20).limit(20)` y `select(func.count())`.
  - `listar_productos(pagina, q=None)`: la misma consulta `LATERAL` de hoy. Con `q` agrega `strpos(func.normalizar(Producto.nombre), func.normalizar(q)) > 0 OR strpos(lower(codigo), normalizar(q)) > 0`. Se usa `strpos` y no `LIKE`, así que `%` y `_` en lo escrito no actúan como comodines.
  - `listar_salidas(pagina)` y `kardex(producto_id, pagina)`, que devuelve el producto, `saldo_actual(producto_id)` y la página de movimientos.
  - Se elimina `listar_entradas`.
- **`app/blueprints/`**
  - `productos`, `salidas` y `kardex` validan `request.args` con el esquema y devuelven el sobre.
  - `entradas` conserva solo `POST /factura`.
- **`app/services/inventario.py`**: se elimina `registrar_entrada`. `registrar_factura` cubre el caso de una línea.
- **`app/services/poblado.py` (nuevo)**: los datos fijos y la generación.
  - `PRODUCTOS`: 40 tuplas (nombre, categoría, unidad, costo base), 4 por cada una de las 10 categorías iniciales.
  - `PROVEEDORES`: 5 nombres ficticios genéricos, sin marcas reales.
  - `vaciar_inventario()`: `TRUNCATE movimiento, salida, entrada, producto RESTART IDENTITY CASCADE` y reinicio de las tres secuencias de código. No toca `categoria` (RN-19).
  - `poblar(hoy)`, con `random.Random(2026)` para que sea determinista (RN-20):
    1. Crea los 40 productos con `crear_producto`.
    2. Arma 20 facturas de 5 líneas (100 entradas). Las 8 primeras cubren los 40 productos, así cada producto tiene al menos una entrada (RN-15). Las cantidades van de 5 a 60. El costo es el costo base ± 10 %, redondeado al céntimo.
    3. Reparte 100 salidas sobre los productos que tienen stock en ese momento. La cantidad va de 1 al menor entre el stock y 15, así que nunca hay rechazo (RN-16). Algunas salidas toman todo el stock, para que haya productos sin existencias.
    4. Todos los eventos se ordenan por fecha dentro de `[hoy − 89, hoy]`. Las facturas van primero en cada día, y todo se registra en ese orden (RN-18).
  - Devuelve los conteos para mostrarlos.
- **`app/cli.py` (nuevo)**: comando `flask poblar` con la opción `--confirmar`, que se registra en `create_app`.
  - Sin `--confirmar` muestra un aviso y termina con código 1 sin tocar la base (CA-17).
  - Con `--confirmar` llama a `vaciar_inventario()` y luego a `poblar(fechas.hoy())`, e imprime «40 productos, 100 entradas y 100 salidas cargados».
- **Pruebas de integración (`conftest.py`)**: `bd_limpia` reutiliza `vaciar_inventario()` en lugar de duplicar el `TRUNCATE`.

## Frontend

- **`api/*.js`**: `listarProductos({ pagina, q })`, `listarSalidas(pagina)` y `obtenerKardex(id, pagina)` arman la query string con `URLSearchParams`.
- **`hooks/consultas.js`**
  - Las claves incluyen la página: `["productos", "lista", pagina]`, `["productos", "busqueda", q]`, `["salidas", pagina]` y `["kardex", id, pagina]`.
  - Las listas usan `placeholderData: keepPreviousData` para que la tabla no parpadee al cambiar de página.
  - Las invalidaciones por prefijo (`["productos"]`, `["salidas"]`, `["kardex"]`) siguen funcionando sin cambios.
  - `useBuscarProductos(q)`: se activa solo con 3 o más caracteres normalizados.
- **`hooks/useRetardado.js` (nuevo)**: devuelve el valor después de 250 ms sin cambios. Así no se hace una petición por cada tecla.
- **`components/Paginacion.jsx` (nuevo)**
  - Es un `<nav aria-label="Paginación">` con los botones «Anterior» y «Siguiente» (desactivados en los extremos) y el texto «Página X de Y · N registros» en un `aria-live="polite"`.
  - No se muestra si `paginas <= 1` (RN-4).
  - `DataTable` recibe una prop opcional `pie`, que se dibuja debajo de la tabla.
- **`components/BuscadorProducto.jsx`**
  - Deja de recibir `productos` y `cargando`. Usa `useBuscarProductos(useRetardado(texto))`.
  - `onCambiar(id, producto)` entrega también el objeto elegido.
  - Guarda el producto elegido en un estado interno para mostrar su nombre. Si `valor` queda vacío, por ejemplo con el `reset` del formulario, el campo se vacía como hoy.
  - Avisos: «Escribe al menos 3 caracteres», «Buscando…», «Sin coincidencias» y, si `total > 20`, «Hay más coincidencias: escribe más para afinar» (RN-10).
- **`utils/busqueda.js`**: se conservan `normalizar` y `MINIMO_CARACTERES`. `filtrarProductos` se elimina, porque el filtro ahora lo hace el servidor.
- **Páginas**
  - **Productos**: `useState(pagina)`. Tras crear un producto vuelve a la página 1 (RN-6).
  - **Salidas**: `pagina` en el estado. El producto elegido se guarda con `useState` a partir de `onCambiar(id, producto)` para mostrar su stock y unidad.
    - Si la API rechaza por stock, el stock mostrado se actualiza con `detalle.stock_disponible` del error.
    - Tras registrar vuelve a la página 1.
  - **Entradas**: la unidad de cada producto elegido se guarda en un estado de la pantalla (id → unidad) a partir de `onCambiar(id, producto)`, en lugar de buscarla en la lista completa. No se envía a la API.
  - **Kardex**: `pagina` en el estado. Al elegir otro producto vuelve a 1 (RN-5). El título y el resumen usan `kardex.data.producto` (RN-7) y la tabla usa `kardex.data.movimientos.registros`.
- **Estilos**: clases `.paginacion` con los tokens Vintage existentes, botones `.boton-secundario` y el texto en la fuente de cifras. `.boton-secundario:disabled` muestra el texto apagado: el filtro gris de `.boton:disabled` no se notaba sobre un botón gris.
- **Kardex**: una línea «Saldo actual» con stock, costo promedio y valor del producto, encima de la tabla (RN-7).

## Pruebas

**API (pytest).** Para crear muchos registros se usan helpers en `ayudas.py`.

- `test_paginacion.py` (nuevo):
  - CA-1 y CA-2: 45 productos dan 20/20/5 en orden alfabético, con `total=45` y `paginas=3`.
  - CA-5: 30 salidas, la página 1 tiene las 20 más recientes.
  - CA-8 y CA-9: un kardex de 25 movimientos da 20 y 5, y el producto lleva el saldo actual en ambas páginas.
  - CA-10: página 9 → `[]` con el total real.
  - CA-11: `0`, `-1` y `a` responden 400 con `campos.pagina`.
  - Lista vacía → `paginas=1`.
- `test_productos.py`: la búsqueda `q`. «azu» encuentra «Azúcar», «AZÚ» también, «ñam» no encuentra «Name», «0002» encuentra P-0002, las coincidencias salen en orden alfabético, `%` no es comodín, más de 20 coincidencias dan 20 registros con el total real, y `q` de 121 caracteres da 400.
- `test_entradas.py`: se convierte en pruebas de la factura de una línea; las reglas de promedio ponderado de la spec 001 siguen cubiertas. CA-15: GET y POST a `/api/entradas` → 404 `NO_ENCONTRADO`.
- `ayudas.entrada()` pasa a registrar una factura de una línea y devolver la entrada creada. Así `test_kardex`, `test_salidas` y `test_concurrencia` no cambian.
- `test_poblado.py` (nuevo, con `CliRunner` de Flask):
  - CA-17: sin `--confirmar` no cambia nada.
  - CA-18: los conteos son 40/100/100 y siguen las 10 categorías.
  - CA-19: todos los productos tienen al menos una entrada, `saldo_cantidad >= 0` y las fechas están dentro de los 90 días.
  - CA-20: se recalcula el kardex de cada producto con `calcular_entrada`/`calcular_salida` y coincide con lo guardado.
  - CA-21: si se ejecuta dos veces, los datos son iguales y los códigos empiezan en P-0001, E-0001 y S-0001.
- `test_esquemas.py`: `ParametrosLista` y `ParametrosProductos`.

**Web (Vitest + MSW).** Se capturan las respuestas reales nuevas en `respuestas.json` (sobre paginado) y los manejadores leen `pagina` y `q` de la URL.

- `Paginacion.test.jsx`: botones desactivados en los extremos, el texto y que no aparece con una sola página.
- `Productos.test.jsx`: CA-1 a CA-3 y CA-7.
- `Salidas.test.jsx`: CA-4 a CA-6, más el stock tomado del producto elegido y actualizado tras STOCK_INSUFICIENTE.
- `Kardex.test.jsx`: CA-8 y CA-9.
- `BuscadorProducto.test.jsx`: se adapta a la búsqueda por API (CA-1 a CA-13 de 003 y CA-12 y CA-13 de 005). Con temporizadores falsos se comprueba que se espera a que el usuario deje de escribir.
- `Entradas.test.jsx`: la unidad se llena con el producto elegido y la factura se envía igual que hoy (CA-16).

**Verificación manual:** las tres pantallas en el navegador con la base de pruebas cargada con `flask poblar --confirmar`.

## Despliegue y carga en producción

1. Se fusiona el PR. Render aplica la migración 0003 al arrancar y Vercel publica la web.
2. Con `api/.env` apuntando a la base de producción (`DATABASE_URL`), se ejecuta `flask --app wsgi poblar --confirmar` (RN-21). Esto borra los productos, entradas y salidas actuales de producción.
3. Se comprueba en la web publicada que Productos muestra «Página 1 de 2 · 40 registros».

## Riesgos y decisiones

- **Sobre en vez de cabeceras.** Devolver el total en el cuerpo (`total`, `paginas`) es más simple de leer y probar que usar `Link` o `X-Total-Count`. Además las cabeceras personalizadas necesitarían `expose_headers` en CORS.
- **Desplazamiento (`offset`) y no cursor.** Con tamaño fijo y listas de cientos de filas, `OFFSET` basta y permite mostrar «Página X de Y». La contra es que, si alguien registra algo mientras otro está en la página 2, un registro puede repetirse o saltarse al pasar de página. Se acepta: es una sola tienda.
- **Búsqueda en `GET /api/productos?q=` y no un endpoint aparte.** Se reutiliza el orden, el saldo y el sobre. El límite de 20 sugerencias sale gratis.
- **Función SQL propia en vez de la colación `sin_tildes` o `unaccent`.** Ambas tratan la ñ como n, lo que contradice la spec 003. La función replica exactamente la normalización de la web. Es un cambio menor a la arquitectura (una función en la base), así que se documenta en `ARQUITECTURA.md` §3 en este mismo PR.
- **El producto elegido viaja desde el buscador.** Salidas y Entradas ya no tienen la lista completa para buscar stock y unidad. Se descartó un `GET /api/productos/<id>` porque sería una operación más que mantener. El stock mostrado puede quedar viejo, pero el servidor vuelve a validar y su error trae el stock real, que se muestra.
- **Datos de prueba deterministas pero relativos a hoy.** Las fechas se calculan desde el día en que se ejecuta, para que siempre estén dentro de los 90 días. Ejecutado dos veces el mismo día da los mismos datos (CA-21). Ejecutado otro día, solo se corren las fechas.
- **Carga en producción.** Es destructiva e irreversible (Neon conserva la historia de la rama por un tiempo, pero no se cuenta con ello). Por eso el comando exige `--confirmar` y se ejecuta después de fusionar, con aviso previo.
- **Lentitud de las pruebas.** Las pruebas nuevas crean decenas de registros contra Neon, que está lejos. Se crean con inserciones mínimas en un solo `with` para no alargar demasiado la ejecución (hoy tarda unos 8 minutos).
