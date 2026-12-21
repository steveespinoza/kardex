# Arquitectura Kardex — Flask + PostgreSQL + React

Alcance: 1 tienda, productos, entradas (1 producto), salidas (1 producto), kardex con promedio ponderado. Inicio en 0.

## 1. Vista general

```
React (Vite + JSX) --HTTP/JSON-->  Flask  -->  PostgreSQL
 pages / api client                blueprints → services → modelos
```

Despliegue: API en **Render** (Python nativo), base en **Neon** y web en **Vercel**. `docker-compose` (`db`, `api`, `web`) queda como opción local.

## 2. Backend (Flask)

```
api/
  app/
    __init__.py          # create_app(): config, extensiones, blueprints, CORS
    config.py            # settings desde variables de entorno (DATABASE_URL)
    extensions.py        # db = SQLAlchemy(), migrate = Migrate()
    models.py            # Flask-SQLAlchemy / SQLAlchemy 2.0
    schemas.py           # Pydantic v2 (validación de request, serialización)
    blueprints/
      productos.py  entradas.py  salidas.py  kardex.py
    services/
      inventario.py      # registrar_entrada, registrar_salida (reglas)
      kardex.py          # consulta de kardex
    errors.py            # StockInsuficiente → HTTP 409 (errorhandler)
  migrations/            # Flask-Migrate (Alembic)
  tests/                 # pytest: promedio ponderado y regla de stock
  wsgi.py                # entrada para gunicorn
```

Librerías: Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-CORS, psycopg 3, Pydantic v2, gunicorn.

Capas: **blueprint** (HTTP y validación) → **service** (reglas de negocio, transacción) → **modelos SQLAlchemy** (persistencia). Los blueprints no contienen lógica de negocio.

## 3. Modelo de datos (PostgreSQL)

```
categoria(id PK, nombre UNIQUE COLLATE sin_tildes CHECK sin espacios extremos)
          -- 10 iniciales en la migración 0002; solo se agregan por SQL
producto(id PK, codigo UNIQUE, nombre, categoria_id FK, unidad, creado_en)
         UNIQUE INDEX (lower(nombre))
         CHECK unidad IN (las 10 de app/catalogos.py)
entrada(id PK, codigo UNIQUE, producto_id FK, proveedor, nro_factura,
        fecha_compra, cantidad INT CHECK>0,
        costo_unitario NUMERIC(12,2) CHECK>0, creado_en)
salida(id PK, codigo UNIQUE, producto_id FK, fecha_salida,
       cantidad INT CHECK>0, creado_en)
movimiento(id BIGSERIAL PK, producto_id FK, tipo 'E'|'S', ref_codigo UNIQUE,
           fecha, cantidad INT CHECK>0, costo_unitario NUMERIC(14,6),
           costo_total NUMERIC(14,2), saldo_cantidad INT CHECK>=0,
           saldo_valor NUMERIC(14,2) CHECK>=0, saldo_costo_prom NUMERIC(14,6))
           INDEX (producto_id, id)
```

- Subtotal de entrada = cantidad × costo_unitario (calculado, no almacenado).
- Stock actual = último `movimiento` del producto por `id` (orden de registro). No se duplica en `producto`.
- Códigos P-/E-/S-NNNN: número de una **secuencia de PostgreSQL**, formateado en Python (`f"P-{n:04d}"`, crece sin truncarse desde 10 000).
- `CHECK saldo_cantidad >= 0` es la última defensa contra stock negativo.
- `movimiento` guarda el saldo tras cada operación: el kardex es una lectura directa.

## 4. Reglas críticas (services/inventario.py)

1. Cada entrada o salida corre en **una transacción** que bloquea la fila del producto (`SELECT … FOR UPDATE`), también en entradas para que dos compras simultáneas no calculen el promedio sobre el mismo saldo.
2. **Entrada:** `costo_total = cant × costo`; `saldo_valor += costo_total`; `promedio = saldo_valor / saldo_cant` (6 decimales).
3. **Salida:** si `cant > saldo_cantidad` → `StockInsuficiente` → HTTP 409, no se guarda nada. Si pasa: `costo_total = cant × promedio` redondeado al céntimo; el promedio no cambia. Si la salida vacía el stock, `costo_total = saldo_valor` y el saldo queda en 0 y S/ 0.00.
4. El **valor del saldo** (al céntimo) es el dato maestro; el promedio se deriva. Dinero con `Decimal`/`NUMERIC`, nunca float; `ROUND_HALF_UP`.
5. La unidad de la entrada se toma del producto en el servidor; el cliente no puede enviar código, unidad ni subtotal (`extra="forbid"`).
6. Cantidad entera estricta (`StrictInt`, `> 0`); fechas no futuras según `APP_TIMEZONE` (por defecto `America/Lima`).
7. Nombre de producto único sin distinguir mayúsculas ni espacios extremos.

## 5. API

Todas las rutas bajo `/api`; montos como texto con 2 decimales.

| Método | Ruta | Resultado |
|---|---|---|
| GET/POST | `/api/productos` | listar (con stock, costo prom. y valor) / crear (409 si el nombre se repite) |
| GET/POST | `/api/entradas` | listar / registrar |
| GET/POST | `/api/salidas` | listar / registrar (409 si excede stock) |
| GET | `/api/kardex/<producto_id>` | movimientos con saldos, en orden de registro |

Errores con formato único: `{"error": {"codigo", "mensaje", "detalle"}}`.

Flask no genera documentación automática; si se necesita, se añade aparte (p. ej. flask-smorest o apiflask).

## 6. Frontend (React + JavaScript (JSX) + Vite)

```
web/src/
  api/client.js          # fetch/axios, manejo de errores
  pages/ Productos  Entradas  Salidas  Kardex
  components/ DataTable  FormField  Alert
  hooks/ useProductos (TanStack Query)
  App.jsx                # React Router: 4 rutas
```

- TanStack Query para datos del servidor; formularios con React Hook Form + Zod.
- Entradas: unidad se muestra al elegir producto; subtotal calculado en pantalla.
- Salidas: muestra stock disponible y presenta el error 409 del servidor.
- El cliente valida por comodidad; **la regla real vive en el servidor**.

## 7. Infraestructura

**Producción:**

```
Navegador ──▶ Vercel (web estática, Vite)
    │
    └──HTTPS /api──▶ Render (Flask + gunicorn) ──▶ Neon (PostgreSQL, rama de producción)
```

- Render: `render.yaml` (Blueprint), runtime Python 3.13, migraciones en `preDeployCommand`, gunicorn en `$PORT`.
- Vercel: Root Directory `web`, `vercel.json` con rewrite a `index.html`; `VITE_API_URL` apunta a la API.
- La API permite el dominio de Vercel con `CORS_ORIGINS`.

**Opción local con Docker:**

```
docker-compose.yml
  db:  postgres:16  (volumen persistente)
  api: gunicorn "wsgi:app"
  web: build de Vite servido por nginx (reenvía /api a la API)
```
Variables en `.env` (no versionado; `.env.example` sí): `DATABASE_URL`, `APP_TIMEZONE`, `CORS_ORIGINS`, `VITE_API_URL`. Migraciones con `flask db upgrade` al iniciar.

**Entorno de desarrollo:** PostgreSQL gestionado en Neon (rama `main` para desarrollo, rama `test` para pruebas), con la cadena de conexión sin pooling para que funcionen transacciones y `FOR UPDATE`. El servicio `db` de docker-compose queda como alternativa local.

## 8. Pruebas
- pytest unitarias: cálculo del promedio ponderado, secuencia entrada/salida.
- pytest de integración (BD de pruebas): salida que excede stock → 409; dos salidas concurrentes.

## 9. Fuera de alcance
Usuarios/autenticación, anulaciones, motivo de salida, multi-tienda, múltiples ítems por movimiento. El modelo permite añadir `tienda_id` y tablas de detalle después sin rehacer las capas.
