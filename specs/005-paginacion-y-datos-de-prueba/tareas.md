# Tareas: Paginación y datos de prueba

- **Especificación:** [spec.md](spec.md)
- **Plan:** [plan.md](plan.md)
- **Estado:** aprobado
- **Rama y Pull Request:** `feature/paginacion-y-datos-de-prueba` (una sola entrega)

Cada tarea es pequeña, verificable y se entrega en un commit (`Tarea: TNNN` en el cuerpo). Entre paréntesis, los criterios de aceptación (CA) o reglas (RN) que cubre.

## Fase 1: Pruebas de la API (se escriben antes y deben fallar)

- [ ] **T001** Crear `api/tests/integracion/test_paginacion.py` (las tres listas, página fuera de rango, validación de `pagina`, lista vacía) y agregar a `test_productos.py` las pruebas de búsqueda con `q`, y a `test_esquemas.py` las de `ParametrosLista` y `ParametrosProductos` (CA-1, CA-2, CA-5, CA-8 a CA-13; RN-1 a RN-3, RN-7 a RN-10).
- [ ] **T002** Cambiar `ayudas.entrada()` para que registre una factura de una línea, convertir `test_entradas.py` a ese registro y agregar las pruebas de 404 de `GET` y `POST /api/entradas` (CA-15, CA-16; RN-11, RN-12).
- [ ] **T003** Crear `api/tests/integracion/test_poblado.py`: sin confirmación no cambia nada; conteos, categorías, al menos una entrada por producto, fechas, saldos recalculados y repetibilidad (CA-17 a CA-21; RN-13 a RN-20).

## Fase 2: Implementación de la API

- [ ] **T010** Agregar la migración `0003_funcion_normalizar`, los esquemas de parámetros y el sobre, `_paginar` y la búsqueda en `consultas.py`, y los blueprints de productos, salidas y kardex con `?pagina` y `?q`. *Verificable:* pasa T001.
- [ ] **T011** Retirar `GET` y `POST /api/entradas`, `registrar_entrada`, `listar_entradas` y `EntradaNueva`. *Verificable:* pasa T002 y toda la suite.
- [ ] **T012** Crear `services/poblado.py` (`vaciar_inventario`, `poblar`) y `cli.py` con `flask poblar --confirmar`, y hacer que `bd_limpia` use `vaciar_inventario`. *Verificable:* pasa T003.

## Fase 3: Interfaz web

- [ ] **T020** Capturar de la API real las respuestas paginadas (productos, búsqueda, salidas y kardex) en `web/src/test/respuestas.json`, y adaptar los manejadores MSW para leer `pagina` y `q`.
- [ ] **T021** Crear `components/Paginacion.jsx` con sus pruebas, la prop `pie` de `DataTable`, `hooks/useRetardado.js` y los cambios en `api/*.js` y `hooks/consultas.js` (RN-1, RN-2, RN-4).
- [ ] **T022** Cambiar `BuscadorProducto` para que busque en la API y entregue el producto elegido, y quitar `filtrarProductos` (CA-12, CA-13, CA-14; RN-9, RN-10).
- [ ] **T023** Paginar Productos, Salidas y Kardex, y tomar el stock y la unidad del producto elegido en Salidas y Entradas, con sus pruebas (CA-1 a CA-9, CA-16; RN-3 a RN-7).

## Fase 4: Cierre

- [ ] **T030** Cargar la base de pruebas con `flask poblar --confirmar` y verificar las tres pantallas en el navegador. Marcar las casillas de `spec.md`, cambiar la spec a `implementada` y actualizar `ARQUITECTURA.md` (función `normalizar`, sobre paginado, comando de carga) y `README.md`. → **Abrir PR de `feature/paginacion-y-datos-de-prueba`.**
- [ ] **T031** Después de fusionar el PR y del despliegue, ejecutar `flask --app wsgi poblar --confirmar` contra la base de producción y comprobar la web publicada (RN-21).

## Cobertura de criterios de aceptación

| CA | Tareas |
|---|---|
| CA-1, CA-2, CA-3 | T001, T010, T021, T023 |
| CA-4, CA-5, CA-6, CA-7 | T001, T010, T023 |
| CA-8, CA-9 | T001, T010, T023 |
| CA-10, CA-11 | T001, T010 |
| CA-12, CA-13, CA-14 | T001, T010, T022 |
| CA-15 | T002, T011 |
| CA-16 | T002, T011, T023 |
| CA-17 a CA-21 | T003, T012, T030 |
