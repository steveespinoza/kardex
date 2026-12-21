# Arquitectura Kardex — Flask + PostgreSQL + React

Alcance: 1 tienda, productos, entradas por factura, salidas (1 producto), kardex con promedio ponderado. Inicio en 0. Listas de 20 en 20. Asistente de consultas de solo lectura.

## 1. Vista general

```
React (Vite + JSX) --HTTP/JSON-->  Flask  -->  PostgreSQL
 pages / api client                blueprints → services → modelos
                                     │
                                     └──HTTPS──▶ API de Claude (solo el asistente)
```

Despliegue: API en **Render** (Python nativo), base en **Neon** y web en **Vercel**. `docker-compose` (`db`, `api`, `web`) queda como opción local.

## 2. Backend (Flask)

```
api/
  app/
    __init__.py          # create_app(): config, extensiones, blueprints, CORS, comandos
    cli.py               # flask poblar --confirmar (datos de prueba)
    config.py            # settings desde variables de entorno (DATABASE_URL, CHAT_MODELO, CHAT_ESFUERZO)
    extensions.py        # db = SQLAlchemy(), migrate = Migrate()
    models.py            # Flask-SQLAlchemy / SQLAlchemy 2.0
    schemas.py           # Pydantic v2 (validación de request, serialización)
    blueprints/
      productos.py  entradas.py  salidas.py  kardex.py  asistente.py
    services/
      inventario.py      # crear_producto, registrar_factura, registrar_salida (reglas)
      consultas.py       # listas paginadas, búsqueda, kardex, entradas filtradas y resumen (solo lectura)
      asistente.py       # conversación con Claude: instrucciones y ciclo de herramientas
      asistente_herramientas.py  # 4 herramientas de solo lectura sobre consultas.py
      poblado.py         # vaciar_inventario y carga de datos de prueba
    errors.py            # StockInsuficiente → 409, AsistenteNoDisponible → 503 (errorhandler)
  migrations/            # Flask-Migrate (Alembic)
  tests/                 # pytest: promedio ponderado y regla de stock
  wsgi.py                # entrada para gunicorn
```

Librerías: Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-CORS, psycopg 3, Pydantic v2, gunicorn, anthropic (SDK de Claude).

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
- `movimiento` guarda el saldo tras cada operación: el kardex es una lectura directa. Filtrar por fecha o tipo solo oculta filas; el saldo inicial y final del periodo se leen del movimiento anterior al rango y del último del rango, y los totales son sumas en SQL (spec 007).
- Función `normalizar(text)` (migración 0003): minúsculas, sin espacios extremos ni tildes, pero conserva la ñ. Es la misma normalización que `web/src/utils/busqueda.js` y la usa la búsqueda de productos (`strpos`, sin comodines). No se usa la colación `sin_tildes` ni `unaccent` porque igualan la ñ con la n.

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
| GET/POST | `/api/productos?pagina&q` | página de productos (con stock, costo prom. y valor; `q` busca por nombre o código) / crear (409 si el nombre se repite) |
| POST | `/api/entradas/factura` | registrar una factura: una entrada por línea, todas o ninguna |
| GET/POST | `/api/salidas?pagina` | página de salidas / registrar (409 si excede stock) |
| GET | `/api/kardex/<producto_id>?pagina&desde&hasta&tipo` | producto con su saldo actual y una página de movimientos, en orden de registro; filtros opcionales por fecha y tipo y, con fechas, el resumen `periodo` (spec 007) |
| POST | `/api/asistente` | respuesta del asistente a la última pregunta de la conversación (503 si el servicio de IA no responde, 422 si no pudo responder) |

Las listas se paginan en el servidor de 20 en 20 (`OFFSET`/`LIMIT`) y responden con un sobre común: `{"registros", "pagina", "por_pagina", "total", "paginas"}`. `pagina` inválida → 400 `VALIDACION`.

Errores con formato único: `{"error": {"codigo", "mensaje", "detalle"}}`.

### Asistente de consultas (spec 006)

- La pantalla envía la conversación completa (solo textos, máximo 20 preguntas de hasta 500 caracteres); el servidor no guarda nada.
- `services/asistente.py` llama a `messages.create` del SDK (`CHAT_MODELO`, por defecto `claude-haiku-5-5`; `output_config.effort` = `CHAT_ESFUERZO`, por defecto `medium`; sin `temperature`) con instrucciones en español, la fecha de hoy y 4 herramientas `strict`: `buscar_productos`, `ver_kardex`, `buscar_movimientos` y `resumen_inventario`.
- Ciclo manual: mientras el modelo pide herramientas, el servidor las ejecuta con las consultas y serializadores de la API (mismas cifras que Productos y Kardex) y le devuelve los resultados; máximo 6 rondas. Un error de herramienta vuelve al modelo con `is_error`.
- Ninguna herramienta escribe. La credencial (`ANTHROPIC_API_KEY`) la lee el SDK del entorno y nunca llega al navegador.
- Errores del SDK (credencial, límite, red, servicio) → 503 `ASISTENTE_NO_DISPONIBLE`; negativa del modelo, respuesta vacía o demasiadas rondas → 422 `ASISTENTE_SIN_RESPUESTA`.

Flask no genera documentación automática; si se necesita, se añade aparte (p. ej. flask-smorest o apiflask).

## 6. Frontend (React + JavaScript (JSX) + Vite)

```
web/src/
  api/client.js          # fetch/axios, manejo de errores
  pages/ Productos  Entradas  Salidas  Kardex  Asistente
  components/ DataTable  FormField  Alert  Modal  BuscadorProducto  Paginacion
  hooks/ consultas.js (TanStack Query)  useRetardado.js
  App.jsx                # React Router: 5 rutas
```

- TanStack Query para datos del servidor; formularios con React Hook Form + Zod.
- Las listas piden al servidor solo la página que muestran; el buscador consulta `/api/productos?q=` 250 ms después de la última tecla y entrega el producto elegido completo.
- Entradas: unidad se muestra al elegir producto; subtotal calculado en pantalla.
- Salidas: muestra stock disponible y presenta el error 409 del servidor.
- Asistente: la conversación vive en el estado de la página (se pierde al recargar); si la API falla, la pregunta vuelve a la caja de texto.
- El cliente valida por comodidad; **la regla real vive en el servidor**.

## 7. Infraestructura

**Producción:**

```
Navegador ──▶ Vercel (web estática, Vite)
    │
    └──HTTPS /api──▶ Render (Flask + gunicorn) ──▶ Neon (PostgreSQL, rama de producción)
```

- Render: `render.yaml` (Blueprint), runtime Python 3.13, migraciones al arrancar, gunicorn en `$PORT` con hilos (`gthread`, 4 hilos) y tiempo límite de 60 s, para que una pregunta lenta al asistente no bloquee las demás pantallas.
- Asistente: `ANTHROPIC_API_KEY` en el panel de Render; el gasto se limita con el tope mensual de la cuenta de Anthropic.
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
- pytest de integración (BD de pruebas): salida que excede stock → 409; dos salidas concurrentes; paginación y búsqueda; carga de datos de prueba (saldos recalculados con promedio ponderado); herramientas del asistente (mismas cifras que la API) y endpoint del asistente con un cliente falso de Claude (las pruebas nunca llaman al servicio real).

## 9. Fuera de alcance
Usuarios/autenticación, anulaciones, motivo de salida, multi-tienda, múltiples ítems por movimiento. El modelo permite añadir `tienda_id` y tablas de detalle después sin rehacer las capas.
