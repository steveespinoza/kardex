# Tareas: Asistente de consultas

- **Especificación:** [spec.md](spec.md)
- **Plan:** [plan.md](plan.md)
- **Estado:** aprobado
- **Rama y Pull Request:** `feature/asistente-de-consultas` (una sola entrega)

Cada tarea es pequeña y verificable, y se entrega en un commit con `Tarea: TNNN` en el cuerpo. Entre paréntesis van los criterios de aceptación (CA) o las reglas (RN) que cubre.

## Fase 1: Preparación

- [x] **T001** Agregar `anthropic` a `api/pyproject.toml` e instalarlo, y agregar `CHAT_MODELO` y `CHAT_ESFUERZO` a `Config`, a `api/.env.example` y a `render.yaml` (`ANTHROPIC_API_KEY` con `sync: false`; gunicorn con `gthread`, 4 hilos y tiempo límite de 60 s) (RN-14, RN-15; CA-17).

## Fase 2: Pruebas de la API (se escriben antes y deben fallar)

- [x] **T010** Crear `api/tests/integracion/test_asistente_herramientas.py`, con estos casos (CA-2, CA-4 a CA-8; RN-8 a RN-10):
  - Las cifras de `buscar_productos` y `ver_kardex` coinciden con las de la API.
  - `buscar_movimientos` filtra por fechas, proveedor y factura.
  - `resumen_inventario` devuelve los productos sin stock y los totales.
  - Las herramientas devuelven error ante un id inexistente o parámetros inválidos.
- [x] **T011** Crear `api/tests/integracion/test_asistente.py`, con un cliente falso de Claude y estos casos (CA-9, CA-11, CA-14, CA-15, CA-17, CA-18; RN-2, RN-6, RN-7, RN-13, RN-17):
  - Ciclo de herramientas.
  - Validación de la conversación.
  - Errores del SDK convertidos en 503.
  - `refusal`, respuesta sin texto o límite de rondas convertidos en 422.
  - Modelo y esfuerzo tomados de la configuración, y sin parámetros de muestreo.
  - Solo herramientas de lectura, sin cambios en la base.
  - Bloqueo del cliente real en las pruebas.

## Fase 3: Implementación de la API

- [x] **T020** Agregar a `services/consultas.py` las funciones `buscar_entradas` y `resumen_inventario`, y los filtros de fecha de `listar_salidas`. Crear `services/asistente_herramientas.py` con las cuatro herramientas y sus definiciones `strict`. *Verificable:* pasa T010 y sigue pasando `test_paginacion.py`.
- [x] **T021** Agregar los errores `AsistenteNoDisponible` y `AsistenteSinRespuesta`, el esquema de la conversación, `services/asistente.py` (instrucciones y ciclo manual de hasta 6 rondas), `blueprints/asistente.py` y la creación del cliente en `create_app`. *Verificable:* pasa T011 y toda la suite de la API con `ruff` limpio.

## Fase 4: Interfaz web

- [x] **T030** Crear `api/asistente.js`, `usePreguntar` y el manejador MSW de `POST /api/asistente`, y escribir `pages/Asistente.test.jsx` (debe fallar) (CA-1, CA-11 a CA-15).
- [x] **T031** Crear `pages/Asistente.jsx`, agregar la ruta y el menú en `Rutas.jsx` (y su prueba) y los estilos de la conversación con la paleta vintage (RN-1 a RN-6, RN-13). *Verificable:* pasa T030 y `npm run verificar`.

## Fase 5: Cierre

- [x] **T040** Actualizar `ARQUITECTURA.md` y `README.md` (endpoint, servicio, variables y cómo configurar la clave).
- [ ] **T041** *(Hecho: navegador con cliente falso y revisión de la clave en el bundle y en git. Pendiente: verificación con Claude real cuando haya clave.)* Probar la pantalla en el navegador con la API local y el cliente falso. Con tu aprobación y la clave configurada, hacer la verificación manual con Claude real sobre la base de desarrollo (CA-2 a CA-10). Comprobar que la clave no aparece en el *bundle* ni en git (CA-16).
- [ ] **T042** Marcar la spec como «implementada», pasar `revision-codigo` y abrir el PR.
