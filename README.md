# Kardex

Sistema web de control de inventario (kardex) para una tienda. Registra productos, entradas y salidas, y valoriza el inventario por **promedio ponderado**.

## Alcance actual

- **Productos:** código automático, nombre, categoría y unidad.
- **Entradas:** código automático, proveedor, fecha de compra, n.º de factura, producto, cantidad entera, costo unitario en soles sin IGV y subtotal calculado.
- **Salidas:** código automático, producto, fecha de salida y cantidad. Una salida que supere el stock disponible se rechaza.
- **Kardex:** movimientos por producto con saldos en cantidad, costo promedio y valor.

## Stack

| Capa | Tecnología |
|---|---|
| Frontend | React (JavaScript/JSX) + Vite |
| API | Flask (Python) |
| Base de datos | PostgreSQL |

El diseño técnico está en [ARQUITECTURA.md](ARQUITECTURA.md). `index.html` es un prototipo funcional de un solo archivo (datos en el navegador) que sirve de referencia de pantallas y reglas.

## Metodología: Spec-Driven Development

Cada funcionalidad pasa por cuatro artefactos dentro de `specs/NNN-nombre/`, en este orden:

1. **`spec.md`** — qué se construye y por qué: historias, reglas y criterios de aceptación. Sin decisiones técnicas.
2. **`plan.md`** — cómo se construye: modelo de datos, endpoints, pantallas y riesgos.
3. **`tareas.md`** — lista ordenada de tareas pequeñas y verificables.
4. **Implementación** — en una rama propia, siguiendo las tareas, con pruebas.

Las plantillas están en [specs/_plantillas](specs/_plantillas) y los principios que toda especificación debe respetar, en [specs/constitucion.md](specs/constitucion.md).

## Arranque completo con Docker

Con [Docker](https://docs.docker.com/get-docker/) instalado, desde la raíz del repositorio:

```bash
docker compose up --build         # base, API y web → http://localhost:8080
docker compose down               # detiene todo (los datos quedan en el volumen datos_db)
docker compose down -v            # detiene todo y borra los datos
```

La API aplica las migraciones al arrancar y la web (nginx) reenvía `/api` a la API, así que todo funciona en un solo origen. Este arranque usa la base PostgreSQL del contenedor `db`, no Neon.

## Desarrollo de la API

Requisitos: Python 3.12 o superior y dos bases PostgreSQL, una para desarrollo y otra exclusiva para pruebas (las pruebas borran sus datos). Se usa PostgreSQL gestionado en Neon con la cadena de conexión **sin pooling**; como alternativa local, `docker compose up -d db` levanta un PostgreSQL en `postgresql://kardex:kardex@localhost:5432/kardex`.

```bash
cd api
python -m venv .venv
.venv\Scripts\activate          # Windows (en Linux/macOS: source .venv/bin/activate)
pip install -e ".[dev]"
cp .env.example .env              # completar DATABASE_URL y TEST_DATABASE_URL
flask --app wsgi db upgrade       # crea o actualiza las tablas
flask --app wsgi run              # API en http://localhost:5000
```

| Tarea | Comando (desde `api/`) |
|---|---|
| Todas las pruebas | `pytest` |
| Un archivo | `pytest tests/integracion/test_salidas.py` |
| Una prueba | `pytest tests/integracion/test_salidas.py::test_rechaza_salida_mayor_al_stock` |
| Solo unitarias (sin base) | `pytest tests/unit` |
| Cobertura | `pytest --cov=app --cov-report=term-missing` |
| Formato y lint | `ruff format . && ruff check .` |
| Nueva migración | `flask --app wsgi db migrate -m "descripcion"` (revisarla a mano antes de aplicarla) |

### Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET / POST | `/api/productos` | Lista con stock, costo promedio y valor / crea un producto |
| GET / POST | `/api/entradas` | Lista / registra una compra |
| GET / POST | `/api/salidas` | Lista / registra un retiro (409 si supera el stock) |
| GET | `/api/kardex/<producto_id>` | Movimientos del producto con sus saldos, en orden de registro |

Los montos viajan como texto con 2 decimales (`"27.50"`) y los errores tienen siempre la forma `{"error": {"codigo", "mensaje", "detalle"}}`.

## Desarrollo de la web

Requisitos: Node.js 20.19 o superior y la API corriendo en `http://localhost:5000`. En desarrollo, Vite reenvía `/api` a la API, así que no hace falta configurar nada más. Para apuntar a otra API, copia `web/.env.example` a `web/.env` y completa `VITE_API_URL`.

```bash
cd web
npm install
npm run dev                       # web en http://localhost:5173
```

| Tarea | Comando (desde `web/`) |
|---|---|
| Todas las pruebas | `npm test` |
| Un archivo | `npx vitest run src/pages/Salidas.test.jsx` |
| Pruebas en modo observación | `npm run test:watch` |
| Lint | `npm run lint` |
| Formato | `npm run format` (revisar sin cambiar: `npm run format:check`) |
| Build de producción | `npm run build` (sale en `web/dist/`) |
| Probar el build de producción | `npm run preview` → http://localhost:4173 (también reenvía `/api`) |
| Todo lo anterior | `npm run verificar` |

Las pruebas no necesitan la API: usan MSW con respuestas reales de la API guardadas en `web/src/test/respuestas.json`.

La web solo muestra lo que calcula la API: stock, costo promedio, saldos y costos de salida vienen siempre del servidor. El subtotal de una entrada y el aviso de stock insuficiente en una salida son ayudas mientras se escribe, y la API vuelve a validar todo.

## Flujo de trabajo

- `main` está protegida: no se hace push directo. Todo cambio entra por Pull Request.
- Ramas: `feature/`, `fix/`, `docs/`, `refactor/`, `test/` o `chore/` seguido de una descripción corta (por ejemplo `feature/registro-salidas`).
- Commits con [Conventional Commits](https://www.conventionalcommits.org/es/) en español: `feat: registra salidas con validación de stock`.
- Cada PR enlaza la especificación que implementa y usa la plantilla de `.github/pull_request_template.md`.
