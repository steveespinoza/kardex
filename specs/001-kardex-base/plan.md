# Plan técnico: Kardex base

- **Especificación:** [spec.md](spec.md)
- **Estado:** aprobado

## Resumen

Se construye el sistema completo desde cero en un monorepo con dos aplicaciones: `api/` (Flask + SQLAlchemy + PostgreSQL) y `web/` (React con JSX + Vite), levantadas con Docker Compose. Toda regla de negocio vive en `api/app/services/inventario.py`; cada entrada o salida se registra en una transacción que bloquea la fila del producto, guarda el movimiento con su saldo resultante y lo confirma o revierte por completo. El kardex y el stock se leen de la tabla `movimiento`, que guarda el saldo después de cada operación en el orden de registro.

## Cumplimiento de la constitución

- [x] **Alcance mínimo:** solo los cuatro recursos de la spec (productos, entradas, salidas, kardex). No se crean endpoints de edición ni borrado, autenticación ni campos extra. Los límites de longitud de textos son técnicos (evitar entradas abusivas), no nuevas reglas de negocio.
- [x] **Exactitud del inventario:** promedio ponderado implementado una sola vez en `services/inventario.py` con `Decimal`; montos en `NUMERIC` en la base y como texto en JSON; stock no negativo garantizado tres veces: validación en el servicio, bloqueo de fila y `CHECK (saldo_cantidad >= 0)`.
- [x] **Reglas en el servidor:** códigos, unidad de la entrada, subtotal, costo de salida y saldos los calcula la API. El frontend muestra unidad, subtotal y stock solo como ayuda visual y nunca los envía.
- [x] **Pruebas sobre las reglas críticas:** cada regla RN y cada criterio CA tiene una prueba asignada (ver "Trazabilidad"); las de promedio y stock se escriben antes que el código.

## Modelo de datos

Una migración inicial (Flask-Migrate) crea:

```
producto
  id              SERIAL PK
  codigo          VARCHAR(12)  NOT NULL UNIQUE          -- P-0001
  nombre          VARCHAR(120) NOT NULL                 -- guardado sin espacios extremos
  categoria       VARCHAR(60)  NOT NULL
  unidad          VARCHAR(20)  NOT NULL
  creado_en       TIMESTAMPTZ  NOT NULL DEFAULT now()
  UNIQUE INDEX ux_producto_nombre ON producto (lower(nombre))        -- RN-15

entrada
  id              SERIAL PK
  codigo          VARCHAR(12)  NOT NULL UNIQUE          -- E-0001
  producto_id     INT NOT NULL FK → producto
  proveedor       VARCHAR(120) NOT NULL
  nro_factura     VARCHAR(30)  NOT NULL                 -- sin UNIQUE (RN-16)
  fecha_compra    DATE NOT NULL
  cantidad        INT NOT NULL CHECK (cantidad > 0)
  costo_unitario  NUMERIC(12,2) NOT NULL CHECK (costo_unitario > 0)
  creado_en       TIMESTAMPTZ NOT NULL DEFAULT now()

salida
  id              SERIAL PK
  codigo          VARCHAR(12)  NOT NULL UNIQUE          -- S-0001
  producto_id     INT NOT NULL FK → producto
  fecha_salida    DATE NOT NULL
  cantidad        INT NOT NULL CHECK (cantidad > 0)
  creado_en       TIMESTAMPTZ NOT NULL DEFAULT now()

movimiento                                               -- el kardex
  id               BIGSERIAL PK                          -- define el orden de registro (RN-13)
  producto_id      INT NOT NULL FK → producto
  tipo             CHAR(1) NOT NULL CHECK (tipo IN ('E','S'))
  ref_codigo       VARCHAR(12) NOT NULL UNIQUE           -- código de la entrada o salida
  fecha            DATE NOT NULL
  cantidad         INT NOT NULL CHECK (cantidad > 0)
  costo_unitario   NUMERIC(14,6) NOT NULL                -- entrada: costo; salida: promedio vigente
  costo_total      NUMERIC(14,2) NOT NULL
  saldo_cantidad   INT NOT NULL CHECK (saldo_cantidad >= 0)
  saldo_valor      NUMERIC(14,2) NOT NULL CHECK (saldo_valor >= 0)
  saldo_costo_prom NUMERIC(14,6) NOT NULL
  INDEX ix_movimiento_producto ON movimiento (producto_id, id)

SEQUENCE producto_codigo_seq, entrada_codigo_seq, salida_codigo_seq
```

- **Subtotal** no se guarda: `cantidad × costo_unitario` (RN-6).
- **Stock actual** = último `movimiento` del producto por `id`; sin movimientos, saldo 0 (RN-2). No se duplica en `producto`, para tener una sola fuente de verdad.
- **Códigos (RN-1):** el servicio pide `nextval()` a la secuencia y formatea en Python `f"P-{n:04d}"`; a partir de 10 000 el código crece a `P-10000` sin truncarse. Las secuencias de PostgreSQL nunca entregan el mismo número dos veces, aunque haya peticiones simultáneas.

### Política de cálculo y redondeo (RN-8, RN-9, RN-11, RN-12)

- El **valor del saldo** es el dato maestro, guardado al céntimo (`NUMERIC(14,2)`).
- **Entrada:** `costo_total = cantidad × costo_unitario` (exacto, 2 decimales); `saldo_valor = valor_anterior + costo_total`; `saldo_costo_prom = saldo_valor / saldo_cantidad` redondeado a 6 decimales.
- **Salida:** `costo_unitario = promedio vigente`; `costo_total = cantidad × promedio` redondeado a 2 decimales (`ROUND_HALF_UP`); `saldo_valor = valor_anterior − costo_total`; el promedio se mantiene.
- **Salida que vacía el stock:** `costo_total = valor_anterior` y el saldo queda en 0 y S/ 0.00. Así los céntimos de redondeo nunca quedan "colgados" en un producto sin unidades.
- Verificación con la spec: entradas 10 × 5.00 y 10 × 6.00 → valor 110.00, promedio 5.500000; salida 5 → 27.50, saldo 15, valor 82.50.

## API

Todas las rutas bajo `/api`. Montos como texto con 2 decimales (`"27.50"`), promedio como texto con 2 decimales en las respuestas (el valor interno conserva 6). Fechas ISO `AAAA-MM-DD`.

| Método | Ruta | Entrada | Respuesta | Errores |
|---|---|---|---|---|
| GET | `/api/productos` | — | 200: lista con `id, codigo, nombre, categoria, unidad, stock, costo_promedio, valor` ordenada alfabéticamente por nombre (colación ICU `und-x-icu`: sin distinguir mayúsculas ni tildes; CA-21) | — |
| POST | `/api/productos` | `nombre, categoria, unidad` | 201: producto creado con saldo 0 | 400 validación · 409 `NOMBRE_DUPLICADO` |
| GET | `/api/entradas` | — | 200: lista, la más reciente primero, con `subtotal` y `unidad` | — |
| POST | `/api/entradas` | `producto_id, proveedor, nro_factura, fecha_compra, cantidad, costo_unitario` | 201: entrada con `codigo, unidad, subtotal` | 400 validación · 404 `PRODUCTO_NO_ENCONTRADO` |
| GET | `/api/salidas` | — | 200: lista, la más reciente primero, con `costo_total` | — |
| POST | `/api/salidas` | `producto_id, fecha_salida, cantidad` | 201: salida con `codigo, costo_unitario, costo_total` | 400 validación · 404 · 409 `STOCK_INSUFICIENTE` |
| GET | `/api/kardex/<producto_id>` | — | 200: `producto` + `movimientos` en orden de registro con cantidad, costo unitario, total y saldos | 404 |

**Formato de error único:**

```json
{ "error": { "codigo": "STOCK_INSUFICIENTE",
             "mensaje": "La cantidad solicitada (16) supera el stock disponible (15).",
             "detalle": { "stock_disponible": 15 } } }
```

En 400, `detalle` lista los campos inválidos: `{"campos": {"cantidad": "Debe ser un entero mayor que 0"}}`.

**Validación de entrada (Pydantic v2):**

- `cantidad`: `StrictInt`, `> 0`. Rechaza `5.0`, `"5"`, `true` y negativos (RN-4, CA-10).
- `costo_unitario`: `Decimal`, `> 0`, máximo 2 decimales y 10 enteros; se recibe como texto o número (RN-5, CA-11).
- Textos: se recortan espacios extremos y no pueden quedar vacíos (CA-3).
- Fechas: no posteriores a la fecha actual en la zona horaria `America/Lima`, configurable con `APP_TIMEZONE` (RN-14, CA-18).
- Campos no esperados se rechazan (`extra="forbid"`), así el cliente no puede enviar `codigo`, `unidad` ni `subtotal` (RN-1, RN-6, RN-7).

## Backend

```
api/app/
  __init__.py        create_app(config): extensiones, blueprints, CORS, manejadores de error
  config.py          DATABASE_URL, APP_TIMEZONE, CORS_ORIGINS desde variables de entorno
  extensions.py      db, migrate
  models.py          Producto, Entrada, Salida, Movimiento
  schemas.py         modelos Pydantic de entrada y funciones de serialización
  errors.py          ErrorNegocio → StockInsuficiente, NombreDuplicado, ProductoNoEncontrado
  services/
    codigos.py       siguiente_codigo(prefijo, secuencia)
    inventario.py    crear_producto, registrar_entrada, registrar_salida, saldo_actual
    consultas.py     listar_productos (con saldo), listar_entradas, listar_salidas, kardex
  blueprints/        productos.py, entradas.py, salidas.py, kardex.py
api/wsgi.py
```

**`registrar_salida(datos)` (el caso crítico):**

1. Abre la transacción (`db.session.begin()`).
2. `SELECT … FROM producto WHERE id = :id FOR UPDATE` → si no existe, `ProductoNoEncontrado`.
3. Lee el último movimiento del producto (`ORDER BY id DESC LIMIT 1`).
4. Si `cantidad > saldo_cantidad` → `StockInsuficiente(stock_disponible)`; la transacción se revierte.
5. Calcula costos según la política de redondeo, obtiene el código `S-NNNN`, inserta `salida` y `movimiento`.
6. Confirma. Cualquier excepción revierte todo (CA-7: no queda nada registrado).

`registrar_entrada` sigue el mismo patrón (bloqueo incluido, para que dos entradas simultáneas no calculen el promedio sobre el mismo saldo). `crear_producto` traduce la violación de `ux_producto_nombre` en `NombreDuplicado`, para cubrir también la carrera entre dos altas simultáneas.

`listar_productos` obtiene el último movimiento de cada producto en una sola consulta (`LEFT JOIN LATERAL … ORDER BY id DESC LIMIT 1`), sin consultas por producto.

**Herramientas:** Python 3.13 (mínimo 3.12), Flask 3, Flask-SQLAlchemy, Flask-Migrate, Flask-CORS, psycopg 3, Pydantic 2, gunicorn; `ruff` para formato y lint.

## Frontend

```
web/src/
  main.jsx, App.jsx           Router con 4 rutas y barra de navegación
  api/client.js               fetch a VITE_API_URL; convierte el formato de error en ErrorApi
  api/{productos,entradas,salidas,kardex}.js
  hooks/                      useProductos, useEntradas, useSalidas, useKardex (TanStack Query)
  components/                 DataTable, FormField, Alert, Moneda
  pages/                      Productos.jsx, Entradas.jsx, Salidas.jsx, Kardex.jsx
  utils/formato.js            moneda (Intl es-PE, PEN) y fecha dd/mm/aaaa
```

| Pantalla | Comportamiento |
|---|---|
| **Productos** | Botón "Nuevo producto" que abre el formulario (nombre, categoría, unidad) en una ventana modal propia (`components/Modal.jsx`: `role="dialog"`, `aria-modal`, foco al primer campo, Esc y "Cancelar" la cierran, el foco vuelve al botón; CA-22) y tabla con código, stock, costo promedio y valor en orden alfabético (HU-1, HU-5, CA-15, CA-21). Muestra el error de nombre repetido junto al campo (CA-17). |
| **Entradas** | Selector de producto; unidad en solo lectura (CA-12); subtotal recalculado en pantalla al escribir cantidad o costo; fecha con `max` = hoy; tabla de entradas. |
| **Salidas** | Selector de producto que muestra el stock disponible (CA-13); ante un 409 muestra el mensaje con el stock disponible sin borrar el formulario (CA-7). |
| **Kardex** | Selector de producto y tabla con columnas agrupadas Entrada / Salida / Saldo (CA-14). |

- Formularios con React Hook Form + Zod, con las mismas reglas que la API (solo como comodidad).
- Tras registrar, TanStack Query invalida productos, kardex y la lista del recurso para refrescar stock y saldos.
- Cada vista contempla estados de carga, vacío y error.
- Herramientas: Node 24 LTS, Vite, React 19, React Router, TanStack Query, React Hook Form, Zod; ESLint + Prettier.

## Infraestructura

**Producción** (decidido el 2026-12-20; reemplaza a Docker Compose como despliegue principal):

- **API en Render**, web service con runtime Python nativo (sin Docker) definido en `render.yaml` (Blueprint): plan **gratuito** porque el sistema es para una demo (se apaga tras 15 min sin tráfico y tarda ~1 min en despertar), región `virginia` (cerca de Neon us-east-1), `rootDir: api`, build `pip install .` y arranque `flask --app wsgi db upgrade && gunicorn wsgi:app --bind 0.0.0.0:$PORT` (el plan gratuito no tiene `preDeployCommand`; las migraciones son idempotentes). Para uso real: plan `0.5c-512mb` con las migraciones en `preDeployCommand`. Verificación de salud en `/api/productos`.
- **Base en Neon**, en una rama propia de producción (separada de `main` = desarrollo y `test` = pruebas), con la cadena **sin pooling**.
- **Web en Vercel** (plan Hobby, gratuito), con Root Directory `web`, preset Vite y `web/vercel.json` que reescribe las rutas del cliente a `index.html`. La web llama a la API por `VITE_API_URL` (URL de Render, leída en el build), y la API autoriza el dominio de Vercel en `CORS_ORIGINS`.
- Secretos (`DATABASE_URL`) solo en el panel de Render; nunca en el repositorio.

**Local:**

- Desarrollo sin Docker: `flask --app wsgi run` y `npm run dev` (Vite reenvía `/api`), con la base en Neon.
- `docker-compose.yml` queda como **opción local** para levantar todo junto (`db` postgres:16, `api` con migraciones y gunicorn, `web` con nginx que reenvía `/api`). No es parte del despliegue.
- `.env.example` versionado en `api/` y `web/`; `.env` nunca se versiona.

## Pruebas

**Backend (pytest)** contra PostgreSQL real (servicio `db` de pruebas; nunca SQLite). Antes de cada prueba se vacían las tablas y se reinician las secuencias (`TRUNCATE … RESTART IDENTITY`): los servicios confirman transacciones reales, la prueba de concurrencia usa conexiones propias y las secuencias de PostgreSQL no se revierten con un `ROLLBACK`.

- `tests/unit/test_calculos.py`: política de cálculo y redondeo con `Decimal` (promedio, costo de salida, vaciado de stock con residuo de céntimos).
- `tests/integracion/test_productos.py`, `test_entradas.py`, `test_salidas.py`, `test_kardex.py`: endpoints completos.
- `tests/integracion/test_concurrencia.py`: dos salidas simultáneas en hilos con conexiones distintas.

**Frontend (Vitest + Testing Library + MSW)**: comportamiento visible de cada pantalla con la API simulada.

### Trazabilidad

| Criterio | Regla | Prueba |
|---|---|---|
| CA-1, CA-2 | RN-1, RN-2 | `test_productos::test_crea_con_codigo_consecutivo_y_saldo_cero` |
| CA-3 | — | `test_productos::test_rechaza_campos_vacios` |
| CA-4 | RN-6, RN-7, RN-8 | `test_entradas::test_primera_entrada_fija_promedio` |
| CA-5 | RN-8 | `test_entradas::test_segunda_entrada_recalcula_promedio` · `test_calculos` |
| CA-6 | RN-9 | `test_salidas::test_salida_valoriza_al_promedio` |
| CA-7, CA-9 | RN-10 | `test_salidas::test_rechaza_salida_mayor_al_stock` (verifica que no se guardó nada) |
| CA-8 | RN-11 | `test_salidas::test_salida_total_deja_saldo_cero` · `test_calculos::test_vaciado_absorbe_residuo` |
| CA-10 | RN-4 | `test_entradas` / `test_salidas::test_rechaza_cantidad_invalida` (parametrizada: 0, -1, 2.5, "3", true) |
| CA-11 | RN-5 | `test_entradas::test_rechaza_costo_invalido` (0, -1, 1.234) |
| CA-12 | RN-6, RN-7 | `Entradas.test.jsx` · `test_entradas::test_ignora_unidad_y_subtotal_del_cliente` |
| CA-13 | — | `Salidas.test.jsx::muestra_stock_disponible` |
| CA-14 | RN-13 | `test_kardex::test_kardex_lista_movimientos_con_saldos` · `Kardex.test.jsx` |
| CA-15 | — | `test_productos::test_lista_con_saldos_actuales` |
| CA-16 | RN-10 | `test_concurrencia::test_salidas_simultaneas` |
| CA-17 | RN-15 | `test_productos::test_rechaza_nombre_repetido_sin_mayusculas_ni_espacios` |
| CA-18 | RN-14 | `test_entradas` / `test_salidas::test_rechaza_fecha_futura` |
| CA-19 | RN-16 | `test_entradas::test_permite_factura_repetida` |
| CA-20 | RN-13 | `test_kardex::test_orden_de_registro_no_por_fecha` |
| — | RN-3 | `test_salidas` / `test_entradas::test_producto_inexistente_404` |
| — | RN-12 | `test_calculos` · `test_*::test_montos_como_texto_con_dos_decimales` |

## Riesgos y decisiones

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| API en Render con Python nativo y web en Vercel; base en Neon | Docker Compose en un servidor propio | Sin administrar servidores; Render y Vercel despliegan desde GitHub. Docker queda solo como opción local. |
| Web y API en dominios distintos con `VITE_API_URL` + CORS | Proxy de Vercel hacia la API | No obliga a escribir la URL de Render en el repositorio; basta configurar dos variables. |
| Stock leído del último `movimiento` | Columnas de saldo en `producto` | Una sola fuente de verdad; el kardex y el stock siempre coinciden. El índice `(producto_id, id)` mantiene la consulta rápida. |
| Valor del saldo al céntimo como dato maestro; promedio derivado con 6 decimales | Guardar solo el promedio y multiplicar | Evita que el valor total se desvíe por redondeos acumulados; el vaciado absorbe el residuo. |
| Código formateado en Python desde una secuencia | Columna con valor por defecto en SQL (`lpad`) | `lpad` truncaría a partir de 10 000. |
| Bloqueo de la fila `producto` también en entradas | Bloquear solo en salidas | Dos entradas simultáneas calcularían el promedio sobre el mismo saldo. |
| Prefijo `/api` en todas las rutas | Rutas en la raíz | nginx sirve la web y reenvía `/api` a Flask con un solo dominio, sin CORS en producción. |
| Fecha "hoy" en `America/Lima` | Fecha del servidor (UTC) | En UTC, después de las 19:00 en Perú ya es "mañana" y se aceptarían fechas futuras. |
| Pydantic con `extra="forbid"` | Ignorar campos extra | Hace explícito que código, unidad y subtotal no los decide el cliente. |

**Riesgos:**

- **Pruebas de concurrencia inestables:** se sincronizan los hilos con una barrera y se verifica el resultado final (un 201 y un 409, saldo correcto), no el orden.
- **Diferencia de criterio entre Zod y Pydantic:** si una regla cambia, se cambia primero en la API; las pruebas del frontend usan las respuestas de error reales de la API como datos de MSW.

**Cambios a `ARQUITECTURA.md`** (incluidos en este PR): prefijo `/api`, columnas `costo_total` y `creado_en`, índice único de nombre, política de redondeo, generación de códigos en Python y zona horaria.
