# Kardex

Sistema web de control de inventario (kardex) para una tienda. Registra productos, entradas y salidas, y valoriza el inventario por **promedio ponderado**.

## Alcance actual

- **Productos:** código automático, nombre, categoría y unidad. La unidad se elige de 10 valores fijos y la categoría de una tabla que solo se amplía con una consulta directa a la base (`INSERT INTO categoria (nombre) VALUES ('Mascotas');`).
- **Entradas por factura:** el proveedor, el n.º de factura y la fecha de compra se escriben una vez y debajo se agregan hasta 50 productos (cantidad entera y costo unitario en soles sin IGV). Cada producto se guarda como una entrada con su propio código; se registran todas o ninguna.
- **Salidas:** código automático, producto, fecha de salida y cantidad. Una salida que supere el stock disponible se rechaza.
- **Kardex:** movimientos por producto con saldos en cantidad, costo promedio y valor. Se filtra por rango de fechas (con atajos «Este mes» y «Mes anterior») y por tipo de movimiento. Con fechas, muestra el saldo inicial, las entradas, las salidas y el saldo final del periodo; los saldos de cada fila no se recalculan.
- **Buscador de productos:** en Entradas, Salidas y Kardex el producto se busca escribiendo al menos 3 caracteres de su nombre o código, sin distinguir mayúsculas ni tildes. Busca entre todos los productos y muestra hasta 20 sugerencias.
- **Paginación:** Productos, Salidas y Kardex se muestran de 20 en 20, con botones «Anterior» y «Siguiente».
- **Asistente de consultas:** pantalla donde se pregunta en lenguaje natural por el stock, los costos, las compras (por proveedor o factura) y las salidas. Responde con los datos registrados usando la API de Claude (modelo Claude Haiku 5.5) y solo consulta: nunca registra ni modifica nada. La conversación no se guarda y admite hasta 20 preguntas.
- **Datos de prueba:** `flask --app wsgi poblar --confirmar` reemplaza el inventario por 40 productos, 100 entradas y 100 salidas.

## Stack

| Capa | Tecnología | Producción |
|---|---|---|
| Frontend | React (JavaScript/JSX) + Vite | Vercel |
| API | Flask (Python) | Render |
| Base de datos | PostgreSQL | Neon |
| Asistente | API de Claude (SDK `anthropic`) | Anthropic |

El diseño técnico está en [ARQUITECTURA.md](ARQUITECTURA.md).

## Metodología: Spec-Driven Development

Cada funcionalidad pasa por cuatro artefactos dentro de `specs/NNN-nombre/`, en este orden:

1. **`spec.md`** — qué se construye y por qué: historias, reglas y criterios de aceptación. Sin decisiones técnicas.
2. **`plan.md`** — cómo se construye: modelo de datos, endpoints, pantallas y riesgos.
3. **`tareas.md`** — lista ordenada de tareas pequeñas y verificables.
4. **Implementación** — en una rama propia, siguiendo las tareas, con pruebas.

Las plantillas están en [specs/_plantillas](specs/_plantillas) y los principios que toda especificación debe respetar, en [specs/constitucion.md](specs/constitucion.md).

## Despliegue (Render + Vercel + Neon)

La API se despliega en Render con [`render.yaml`](render.yaml), la web en Vercel y la base en Neon. Orden recomendado:

1. **Neon — base de producción.** Crear una rama nueva (por ejemplo `produccion`), separada de las de desarrollo y pruebas, y copiar su cadena de conexión **sin pooling** (el host no lleva `-pooler`).
2. **Render — API.** *New → Blueprint*, elegir este repositorio y completar las variables que se piden:
   - `DATABASE_URL`: la cadena del paso 1.
   - `CORS_ORIGINS`: de momento puede quedar vacía; se completa en el paso 4.
   - `ANTHROPIC_API_KEY`: clave de la API de Claude para el asistente (ver «Asistente de consultas» más abajo). Sin ella, el resto del sistema funciona y el asistente responde que no está disponible.

   El Blueprint crea el servicio `kardex-api` (Python 3.13, plan gratuito, región Virginia). Al arrancar aplica las migraciones (`flask --app wsgi db upgrade`) y luego levanta gunicorn. Al terminar, anotar su URL (por ejemplo `https://kardex-api.onrender.com`) y comprobar que `<url>/api/productos` responde `[]`.
3. **Vercel — web.** *Add New → Project*, importar este repositorio y configurar:
   - **Root Directory:** `web` (Vercel detecta Vite: `npm run build` y publica `dist/`).
   - **Variable de entorno** `VITE_API_URL` = la URL de Render del paso 2.

   Al terminar, anotar el dominio de producción (por ejemplo `https://kardex.vercel.app`).
4. **Render — permitir la web.** En el servicio, *Environment* → `CORS_ORIGINS` = el dominio de Vercel del paso 3 (varios, separados por comas). Guardar; Render vuelve a desplegar.
5. **Probar:** abrir la web, crear un producto y registrar una entrada.

Notas:
- `VITE_API_URL` se lee al **compilar**: si cambia la URL de la API, hay que volver a desplegar la web en Vercel.
- Las vistas previas de Vercel (URLs por rama) tienen otro dominio; para usarlas contra la API hay que añadirlas a `CORS_ORIGINS`.
- El despliegue usa el **plan gratuito** de Render, pensado para la demo: la API se apaga tras 15 minutos sin tráfico y la primera petición después tarda cerca de un minuto. Antes de mostrarla, abrir `<url>/api/productos` para despertarla.
- Para uso diario, cambiar en `render.yaml` a `plan: 0.5c-512mb` (USD 7 al mes, siempre encendida) y mover las migraciones a `preDeployCommand`, que solo existe en los planes de pago.
- Ningún secreto va al repositorio: `DATABASE_URL` y `ANTHROPIC_API_KEY` viven solo en el panel de Render.

### Asistente de consultas

1. Crear una cuenta en la Consola de Anthropic (platform.claude.com), distinta de una cuenta de claude.ai, y cargar crédito en *Billing*.
2. Recomendado: fijar un tope de gasto mensual en *Limits*. Es el único control de gasto del asistente, porque la app no tiene usuarios.
3. Crear una clave en *API Keys* (por ejemplo, «kardex-render») y guardarla en Render como `ANTHROPIC_API_KEY`.
4. Opcional: `CHAT_MODELO` (por defecto `claude-haiku-5-5`) y `CHAT_ESFUERZO` (`low`, `medium` o `high`; por defecto `medium`) cambian el modelo y el esfuerzo sin tocar el código.

Una pregunta usa de 1 a 3 llamadas al modelo; con Haiku cuesta alrededor de una décima de centavo de dólar.

## Arranque local con Docker (opcional)

Con [Docker](https://docs.docker.com/get-docker/) instalado, desde la raíz del repositorio:

```bash
docker compose up --build         # base, API y web → http://localhost:8080
docker compose down               # detiene todo (los datos quedan en el volumen datos_db)
docker compose down -v            # detiene todo y borra los datos
```

La API aplica las migraciones al arrancar y la web (nginx) reenvía `/api` a la API, así que todo funciona en un solo origen. Este arranque usa la base PostgreSQL del contenedor `db`, no Neon.

## Desarrollo de la API

Requisitos: Python 3.13 (mínimo 3.12) y dos bases PostgreSQL, una para desarrollo y otra exclusiva para pruebas (las pruebas borran sus datos). Se usa PostgreSQL gestionado en Neon con la cadena de conexión **sin pooling**; como alternativa local, `docker compose up -d db` levanta un PostgreSQL en `postgresql://kardex:kardex@localhost:5432/kardex`.

```bash
cd api
python -m venv .venv
.venv\Scripts\activate          # Windows (en Linux/macOS: source .venv/bin/activate)
pip install -e ".[dev]"
cp .env.example .env              # completar DATABASE_URL y TEST_DATABASE_URL
ant auth login                    # opcional, para el asistente (o ANTHROPIC_API_KEY en .env)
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
| Cargar datos de prueba | `flask --app wsgi poblar --confirmar` (**borra** productos, entradas y salidas de la base de `DATABASE_URL`; sin `--confirmar` no hace nada) |

### Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET / POST | `/api/productos?pagina=N&q=texto` | Página de productos con stock, costo promedio y valor; con `q`, solo los que tienen el texto en el nombre o el código / crea un producto (`nombre`, `categoria_id`, `unidad`) |
| GET | `/api/unidades` | Las 10 unidades permitidas, en su orden |
| GET | `/api/categorias` | Categorías en orden alfabético (solo lectura) |
| POST | `/api/entradas/factura` | Registra una factura: una entrada por línea, todas o ninguna |
| GET / POST | `/api/salidas?pagina=N` | Página de salidas, la más reciente primero / registra un retiro (409 si supera el stock) |
| GET | `/api/kardex/<producto_id>?pagina=N&desde=AAAA-MM-DD&hasta=AAAA-MM-DD&tipo=entrada\|salida` | Producto con su saldo actual y una página de sus movimientos, en orden de registro. Los filtros son opcionales; con alguna fecha agrega `periodo` (saldo inicial, entradas, salidas, saldo final y `fuera_de_orden`) |
| POST | `/api/asistente` | Responde la última pregunta de `{"mensajes": [{"rol": "usuario" \| "asistente", "texto"}]}` con `{"respuesta"}`; 503 si el servicio de IA no está disponible y 422 si no pudo responder |

Las pruebas nunca llaman a Claude: usan un cliente falso, y si una prueba intentara crear el cliente real, falla.

Las listas se entregan de 20 en 20 con el formato `{"registros", "pagina", "por_pagina", "total", "paginas"}`; una página fuera de rango devuelve `registros: []` con el total real. Los montos viajan como texto con 2 decimales (`"27.50"`) y los errores tienen siempre la forma `{"error": {"codigo", "mensaje", "detalle"}}`.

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
