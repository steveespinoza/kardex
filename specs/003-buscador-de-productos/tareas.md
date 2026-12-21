# Tareas: Buscador de productos

- **Especificación:** [spec.md](spec.md)
- **Plan:** [plan.md](plan.md)
- **Estado:** aprobado
- **Rama y Pull Request:** `feature/buscador-productos` (una sola entrega)

Cada tarea es pequeña, verificable y se entrega en un commit (`Tarea: TNNN` en el cuerpo). Entre paréntesis, los criterios de aceptación (CA) o reglas (RN) que cubre.

## Fase 1: Filtro

- [x] **T001** Escribir `web/src/utils/busqueda.test.js` y luego `utils/busqueda.js` con `normalizar`, `MINIMO_CARACTERES` y `filtrarProductos` (RN-2, RN-3, RN-4; CA-1 a CA-4, CA-6).

## Fase 2: Componente

- [ ] **T010** Escribir `web/src/components/BuscadorProducto.test.jsx` y luego `components/BuscadorProducto.jsx` con el patrón combobox, avisos y teclado, más sus estilos en `estilos.css` (RN-5 a RN-7, RN-9; CA-1, CA-2, CA-5, CA-7, CA-9, CA-13).

## Fase 3: Pantallas

- [ ] **T020** Agregar el helper `elegirProducto` en `web/src/test/` y usar `BuscadorProducto` en `Entradas`, `Salidas` y `Kardex`, adaptando sus pruebas y agregando las de producto escrito sin elegir (RN-1, RN-6, RN-8; CA-8, CA-10, CA-11, CA-12).

## Fase 4: Cierre

- [ ] **T030** Verificar CA-1 a CA-13 en el navegador (1024 px y solo teclado), marcar las casillas de `spec.md`, cambiar la spec a `implementada` y actualizar `README.md` si corresponde. → **Abrir PR de `feature/buscador-productos`.**

## Cobertura de criterios de aceptación

| CA | Tareas |
|---|---|
| CA-1 | T001, T010, T030 |
| CA-2 | T001, T010, T030 |
| CA-3 | T001, T030 |
| CA-4 | T001, T030 |
| CA-5 | T010, T030 |
| CA-6 | T001, T030 |
| CA-7 | T010, T030 |
| CA-8 | T020, T030 |
| CA-9 | T010, T030 |
| CA-10 | T020, T030 |
| CA-11 | T020, T030 |
| CA-12 | T020, T030 |
| CA-13 | T010, T030 |
