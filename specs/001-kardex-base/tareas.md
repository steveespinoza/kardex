# Tareas: Kardex base

- **Especificación:** [spec.md](spec.md)
- **Plan:** [plan.md](plan.md)
- **Estado:** aprobado
- **Ramas y Pull Requests** (una rama nueva desde `main` actualizada por cada entrega):
  1. `feature/001-api` — fases 1 a 4 (API completa con pruebas)
  2. `feature/001-web` — fase 5 (interfaz React)
  3. `feature/001-despliegue` — fases 6 y 7 (contenedores, verificación y cierre)
  4. `chore/despliegue-render` — fase 6b (Render + Vercel) y cierre (T072)
  5. `feature/productos-modal` — fase 8 (orden alfabético y formulario modal)

Cada tarea es pequeña, verificable y se entrega en un commit (`Tarea: TNNN` en el cuerpo). Las marcadas con [P] pueden hacerse en paralelo con las demás [P] de su fase porque no tocan los mismos archivos. Entre paréntesis, los criterios de aceptación (CA) o reglas (RN) que cubre.

## Fase 1: Preparación de la API

- [x] **T001** Crear `api/pyproject.toml` con dependencias (Flask 3, Flask-SQLAlchemy, Flask-Migrate, Flask-CORS, psycopg 3, Pydantic 2, gunicorn; desarrollo: pytest, pytest-cov, ruff) y configuración de ruff y pytest. *Verificable:* `pip install -e ".[dev]"` y `ruff check` terminan sin errores.
- [x] **T002** [P] Crear `api/.env.example` con `DATABASE_URL`, `TEST_DATABASE_URL`, `APP_TIMEZONE` y `CORS_ORIGINS`, y `docker-compose.yml` con un servicio `db` local opcional. Desarrollo y pruebas usan PostgreSQL gestionado en Neon (rama `main` para desarrollo y rama `test` para pruebas), con conexión sin pooling para que funcionen los bloqueos. *Verificable:* la API se conecta con la URL de `api/.env`.
- [x] **T003** Crear `api/app/__init__.py` (`create_app`), `config.py`, `extensions.py` y `api/wsgi.py`. *Verificable:* `flask --app wsgi routes` arranca sin errores.
- [x] **T004** Crear `api/app/errors.py` con `ErrorNegocio`, `StockInsuficiente`, `NombreDuplicado`, `ProductoNoEncontrado` y los manejadores que responden el formato único `{"error": {"codigo", "mensaje", "detalle"}}`, incluido el de errores de validación (400) y 404 genérico.
- [x] **T005** Crear `api/tests/conftest.py` (fixture `hoy` que fija la fecha actual) y `api/tests/integracion/conftest.py` con fixtures `app` y `client` contra `TEST_DATABASE_URL`, aplicando las migraciones y vaciando tablas y secuencias antes de cada prueba. *Verificable:* `pytest` ejecuta 0 pruebas sin errores.

## Fase 2: Modelo de datos

- [x] **T010** Crear `api/app/models.py` con `Producto`, `Entrada`, `Salida` y `Movimiento`, sus restricciones `CHECK`, `UNIQUE`, el índice único `lower(nombre)` y el índice `(producto_id, id)` (RN-15, RN-16).
- [x] **T011** Generar la migración inicial con `flask db migrate`, añadir a mano las tres secuencias de códigos y revisarla. *Verificable:* `flask db upgrade` y `flask db downgrade` funcionan en limpio.
- [x] **T012** Crear `api/app/services/codigos.py` con `siguiente_codigo(prefijo, secuencia)` y su prueba unitaria (formato `P-0001`, y `P-10000` sin truncar) (RN-1).

## Fase 3: Pruebas de la API (se escriben antes y deben fallar)

- [x] **T020** Crear `api/tests/unit/test_calculos.py`: promedio en primera y segunda entrada, costo de salida redondeado al céntimo, promedio sin cambios tras salida y vaciado que absorbe el residuo (CA-5, CA-6, CA-8; RN-8, RN-9, RN-11, RN-12).
- [x] **T021** [P] Crear `api/tests/integracion/test_productos.py`: código consecutivo y saldo cero, campos vacíos, nombre repetido sin mayúsculas ni espacios, lista con saldos actuales (CA-1, CA-2, CA-3, CA-15, CA-17).
- [x] **T022** [P] Crear `api/tests/integracion/test_entradas.py`: primera y segunda entrada, cantidad inválida parametrizada (0, -1, 2.5, "3", true), costo inválido (0, -1, 1.234), fecha futura, unidad/código/subtotal enviados por el cliente rechazados, factura repetida permitida, producto inexistente 404, montos como texto (CA-4, CA-5, CA-10, CA-11, CA-12, CA-18, CA-19; RN-3, RN-12).
- [x] **T023** [P] Crear `api/tests/integracion/test_salidas.py`: salida valorizada al promedio, rechazo por stock con verificación de que no se guardó nada, salida total deja saldo cero, salida con stock 0, cantidad inválida, fecha futura, producto inexistente (CA-6, CA-7, CA-8, CA-9, CA-10, CA-18; RN-3, RN-10).
- [x] **T024** [P] Crear `api/tests/integracion/test_kardex.py`: kardex con los movimientos de CA-4 a CA-6 y sus saldos, orden de registro y no por fecha, producto inexistente 404 (CA-14, CA-20; RN-13).
- [x] **T025** [P] Crear `api/tests/integracion/test_concurrencia.py`: dos salidas simultáneas en hilos con conexiones propias sincronizadas por una barrera; se espera un 201, un 409 y saldo correcto (CA-16).

## Fase 4: Implementación de la API

- [x] **T030** Implementar en `api/app/services/inventario.py` las funciones puras de cálculo de entrada y salida según la política de redondeo del plan. *Verificable:* pasa T020.
- [x] **T031** Crear `api/app/schemas.py` con los modelos Pydantic de entrada (`StrictInt`, `Decimal` con 2 decimales, textos recortados, fecha no futura en `APP_TIMEZONE`, `extra="forbid"`) y las funciones de serialización (montos como texto).
- [x] **T032** Implementar `crear_producto` (con traducción de la violación de nombre único a `NombreDuplicado`), `listar_productos` con `LEFT JOIN LATERAL` en `services/consultas.py`, y `blueprints/productos.py`. *Verificable:* pasa T021.
- [x] **T033** Implementar `registrar_entrada` (transacción, bloqueo `FOR UPDATE`, código, movimiento), `listar_entradas` y `blueprints/entradas.py`. *Verificable:* pasa T022.
- [x] **T034** Implementar `registrar_salida` (transacción, bloqueo, validación de stock, vaciado), `listar_salidas` y `blueprints/salidas.py`. *Verificable:* pasan T023 y T025.
- [x] **T035** Implementar la consulta `kardex` y `blueprints/kardex.py`. *Verificable:* pasa T024.
- [x] **T036** Ejecutar `ruff format`, `ruff check` y `pytest --cov=app/services` con cobertura de servicios ≥ 90 %, y documentar en `README.md` cómo levantar la base, migrar y ejecutar las pruebas (todas y una sola). → **Abrir PR de `feature/001-api`.**

## Fase 5: Interfaz web

- [x] **T040** Crear `web/` con Vite + React (JSX), React Router, TanStack Query, React Hook Form, Zod, ESLint, Prettier, Vitest, Testing Library y MSW. *Verificable:* `npm run lint`, `npm test` y `npm run build` terminan sin errores.
- [x] **T041** [P] Crear `web/src/utils/formato.js` (moneda `es-PE`/`PEN` y fecha `dd/mm/aaaa`) con sus pruebas (RN-12).
- [x] **T042** [P] Crear `web/src/api/client.js` (`ErrorApi` a partir del formato de error de la API) y los módulos `productos.js`, `entradas.js`, `salidas.js`, `kardex.js`, con los manejadores MSW basados en respuestas reales de la API.
- [x] **T043** Crear los componentes `DataTable`, `FormField`, `Alert` y `Moneda`, con estados de carga, vacío y error, siguiendo la guía de diseño.
- [x] **T044** Crear `App.jsx` con las 4 rutas y la navegación, y los hooks `useProductos`, `useEntradas`, `useSalidas`, `useKardex` con invalidación tras registrar.
- [x] **T045** Escribir `pages/Productos.test.jsx` (registro, error de campo vacío, error de nombre repetido junto al campo, tabla con saldos) y luego implementar `pages/Productos.jsx` (CA-1, CA-3, CA-15, CA-17).
- [x] **T046** Escribir `pages/Entradas.test.jsx` (unidad en solo lectura, subtotal recalculado, cantidad/costo/fecha inválidos) y luego implementar `pages/Entradas.jsx` (CA-4, CA-10, CA-11, CA-12, CA-18).
- [x] **T047** Escribir `pages/Salidas.test.jsx` (stock disponible mostrado, mensaje del 409 sin perder el formulario) y luego implementar `pages/Salidas.jsx` (CA-7, CA-9, CA-13).
- [x] **T048** Escribir `pages/Kardex.test.jsx` (columnas Entrada / Salida / Saldo con los valores de CA-4 a CA-6) y luego implementar `pages/Kardex.jsx` (CA-14).
- [x] **T049** Ejecutar lint, pruebas y build, y documentar en `README.md` cómo correr la web y sus pruebas. → **Abrir PR de `feature/001-web`.**

## Fase 6: Contenedores (opción local)

Docker quedó como opción local, no como despliegue (ver plan, Infraestructura). Los archivos existen pero no se ejecutaron porque no hay Docker instalado; estas casillas se marcan cuando alguien lo pruebe.

- [ ] **T060** [P] Crear `api/Dockerfile` (Python 3.13, gunicorn) con un arranque que ejecuta `flask db upgrade` antes de servir.
- [ ] **T061** [P] Crear `web/Dockerfile` (build con Node 24 LTS) y `web/nginx.conf` que sirve la web y reenvía `/api` a la API.
- [ ] **T062** Añadir los servicios `api` y `web` a `docker-compose.yml`. *Verificable:* `docker compose up --build` deja la aplicación accesible en el navegador con la base vacía.

## Fase 6b: Despliegue en Render y Vercel

- [x] **T063** [P] Crear `render.yaml` con el web service de la API (Python 3.13, plan `0.5c-512mb`, región `virginia`, migraciones en `preDeployCommand`, gunicorn en `$PORT`, salud en `/api/productos`) y `DATABASE_URL`/`CORS_ORIGINS` a completar en el panel. *Verificable:* el arranque de gunicorn y las migraciones funcionan con los mismos comandos en local (o en Linux).
- [x] **T064** [P] Crear `web/vercel.json` (rutas del cliente a `index.html`) y aceptar `VITE_API_URL` con o sin `/` final, con prueba.
- [x] **T065** Documentar en `README.md` el despliegue paso a paso (Neon, Render, Vercel y orden para configurar `VITE_API_URL` y `CORS_ORIGINS`).

## Fase 7: Cierre

- [x] **T070** Recorrer manualmente los criterios CA-1 a CA-20 sobre la aplicación levantada con Docker Compose y marcar cada casilla en `spec.md`. *Hecho el 2026-12-20 con la API en su entorno virtual y la web compilada para producción (`npm run build` + `npm run preview`), sobre la base de pruebas; falta repetirlo con Docker Compose junto con T062.*
- [x] **T071** Completar `README.md` con el arranque completo (`docker compose up --build`) y retirar `index.html` (prototipo) si ya no aporta.
- [x] **T072** Cambiar el estado de la especificación a `implementada` y marcar las tareas de este archivo (las de la fase 6 quedan opcionales). → **Abrir PR de `chore/despliegue-render`.**

## Fase 8: Orden alfabético y formulario modal (agregada el 2026-12-21)

- [x] **T080** Agregar a `api/tests/integracion/test_productos.py` la prueba de orden alfabético sin distinguir mayúsculas ni tildes y luego ordenar `listar_productos` por nombre con la colación `und-x-icu` (CA-21).
- [ ] **T081** Crear `components/Modal.jsx` (diálogo accesible: título, Esc, foco inicial y de regreso) con su prueba en `componentes.test.jsx` y sus estilos de ventana en `estilos.css` (CA-22).
- [ ] **T082** Actualizar `pages/Productos.test.jsx` (abrir, cerrar, registrar y error dentro del modal) y luego `pages/Productos.jsx` para usar el modal (CA-1, CA-3, CA-17, CA-22).
- [ ] **T083** Verificar en el navegador CA-21 y CA-22 y marcar las casillas en `spec.md`. → **Abrir PR de `feature/productos-modal`.**

## Cobertura de criterios de aceptación

| Criterio | Tareas |
|---|---|
| CA-1 | T021, T032, T045 |
| CA-2 | T012, T021, T032 |
| CA-3 | T021, T032, T045 |
| CA-4 | T022, T033, T046, T048 |
| CA-5 | T020, T022, T030, T033 |
| CA-6 | T020, T023, T030, T034, T048 |
| CA-7 | T023, T034, T047 |
| CA-8 | T020, T023, T030, T034 |
| CA-9 | T023, T034, T047 |
| CA-10 | T022, T023, T031, T046 |
| CA-11 | T022, T031, T046 |
| CA-12 | T022, T031, T046 |
| CA-13 | T047 |
| CA-14 | T024, T035, T048 |
| CA-15 | T021, T032, T045 |
| CA-16 | T025, T034 |
| CA-17 | T021, T032, T045 |
| CA-18 | T022, T023, T031, T046 |
| CA-19 | T022, T033 |
| CA-20 | T024, T035 |
| CA-21 | T080, T083 |
| CA-22 | T081, T082, T083 |

Todos los criterios se verifican además de forma manual en T070.
