# Arquitectura Kardex — Flask + PostgreSQL + React

Alcance: 1 tienda, productos, entradas (1 producto), salidas (1 producto), kardex con promedio ponderado. Inicio en 0.

## 1. Vista general

```
React (Vite + JSX) --HTTP/JSON-->  Flask  -->  PostgreSQL
 pages / api client                blueprints → services → modelos
```

Despliegue: docker-compose con 3 servicios (`db`, `api`, `web`).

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
producto(id PK, codigo UNIQUE, nombre, categoria, unidad)
entrada(id PK, codigo UNIQUE, proveedor, fecha_compra, nro_factura,
        producto_id FK, cantidad INT CHECK>0,
        costo_unitario NUMERIC(12,2) CHECK>0)
salida(id PK, codigo UNIQUE, producto_id FK, fecha_salida,
       cantidad INT CHECK>0)
movimiento(id PK, producto_id FK, tipo CHAR(1) 'E'|'S', ref_codigo,
           fecha, cantidad INT, costo_unitario NUMERIC(14,6),
           saldo_cantidad INT CHECK>=0, saldo_costo_prom NUMERIC(14,6),
           saldo_valor NUMERIC(14,2))
```

- Subtotal de entrada = cantidad × costo_unitario (calculado, no almacenado).
- Códigos P-/E-/S-0001 generados con **secuencias de PostgreSQL**.
- `CHECK saldo_cantidad >= 0` es la última defensa contra stock negativo.
- `movimiento` guarda el saldo tras cada operación: el kardex es una lectura directa.

## 4. Reglas críticas (services/inventario.py)

1. Cada operación corre en **una transacción**.
2. Se bloquea la fila del producto (`with_for_update()` en SQLAlchemy) para evitar salidas simultáneas.
3. **Entrada:** `prom = (saldo_valor + cant*costo) / (saldo_cant + cant)`.
4. **Salida:** si `cant > saldo_cantidad` → `StockInsuficiente` → HTTP 409, no se guarda nada. Si pasa, se valoriza al costo promedio vigente y el promedio no cambia.
5. Dinero con `Decimal`/`NUMERIC`, nunca float; redondeo a 2 decimales solo al presentar.
6. La unidad de la entrada se toma del producto en el servidor.
7. Cantidad entera (Pydantic `int`, `gt=0`).

## 5. API

| Método | Ruta | Resultado |
|---|---|---|
| POST/GET | `/productos` | crear / listar (con stock y costo prom.) |
| POST/GET | `/entradas` | registrar / listar |
| POST/GET | `/salidas` | registrar (409 si excede stock) / listar |
| GET | `/kardex/{producto_id}` | movimientos con saldos |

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

```
docker-compose.yml
  db:  postgres:16  (volumen persistente)
  api: gunicorn "wsgi:app"
  web: build de Vite servido por nginx
```
Variables en `.env` (no versionado). Migraciones con `flask db upgrade` al iniciar.

## 8. Pruebas
- pytest unitarias: cálculo del promedio ponderado, secuencia entrada/salida.
- pytest de integración (BD de pruebas): salida que excede stock → 409; dos salidas concurrentes.

## 9. Fuera de alcance
Usuarios/autenticación, anulaciones, motivo de salida, multi-tienda, múltiples ítems por movimiento. El modelo permite añadir `tienda_id` y tablas de detalle después sin rehacer las capas.
