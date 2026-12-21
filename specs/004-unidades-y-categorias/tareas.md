# Tareas: Unidades y categorías de lista

- **Especificación:** [spec.md](spec.md)
- **Plan:** [plan.md](plan.md)
- **Estado:** aprobado
- **Rama y Pull Request:** `feature/unidades-y-categorias` (una sola entrega)

Cada tarea es pequeña, verificable y se entrega en un commit (`Tarea: TNNN` en el cuerpo). Entre paréntesis, los criterios de aceptación (CA) o reglas (RN) que cubre.

## Fase 1: Pruebas de la API (se escriben antes y deben fallar)

- [x] **T001** Crear `api/tests/integracion/test_catalogos.py` (unidades, categorías iniciales en orden, categoría agregada por SQL, repetidas rechazadas por la base, sin rutas de escritura) y ajustar `test_productos.py`, `ayudas.py` y `test_esquemas.py` al alta con `categoria_id` y unidad de la lista (CA-1, CA-2, CA-4 a CA-8, CA-10).

## Fase 2: Implementación de la API

- [x] **T010** Agregar la migración `0002_unidades_y_categorias` (colación, tabla `categoria` con carga inicial, `producto.categoria_id`, `CHECK` de unidad), el modelo `Categoria`, `catalogos.UNIDADES`, los cambios en `schemas.py`, `errors.py` y `crear_producto`, `listar_categorias`, el blueprint de catálogos y el fixture `bd_limpia` que conserva las categorías iniciales. *Verificable:* pasan T001 y toda la suite anterior; `downgrade` y `upgrade` funcionan con productos previos (RN-1 a RN-9).

## Fase 3: Interfaz web

- [x] **T020** Capturar de la API real `unidades`, `categorias`, `producto_creado` y `error_categoria_no_encontrada` en `web/src/test/respuestas.json` con sus manejadores MSW, y agregar `api/catalogos.js`, `useUnidades` y `useCategorias`.
- [ ] **T021** Escribir las pruebas y cambiar `pages/Productos.jsx` para usar los desplegables de Categoría y Unidad (CA-1 a CA-4, CA-6, CA-9).

## Fase 4: Cierre

- [ ] **T030** Verificar en el navegador el alta y la categoría agregada por SQL, marcar las casillas de `spec.md`, cambiar la spec a `implementada` y actualizar `ARQUITECTURA.md` y `README.md`. → **Abrir PR de `feature/unidades-y-categorias`.**

## Cobertura de criterios de aceptación

| CA | Tareas |
|---|---|
| CA-1 | T001, T010, T021, T030 |
| CA-2 | T001, T010, T021, T030 |
| CA-3 | T021, T030 |
| CA-4 | T001, T010, T021, T030 |
| CA-5 | T001, T010 |
| CA-6 | T001, T010, T021 |
| CA-7 | T001, T010, T030 |
| CA-8 | T001, T010 |
| CA-9 | T021, T030 |
| CA-10 | T001, T010 |
