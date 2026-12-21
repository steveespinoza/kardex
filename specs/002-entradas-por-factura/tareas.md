# Tareas: Entradas por factura

- **Especificación:** [spec.md](spec.md)
- **Plan:** [plan.md](plan.md)
- **Estado:** aprobado
- **Rama y Pull Request:** `feature/entradas-por-factura` (una sola entrega)

Cada tarea es pequeña, verificable y se entrega en un commit (`Tarea: TNNN` en el cuerpo). Entre paréntesis, los criterios de aceptación (CA) o reglas (RN) que cubre.

## Fase 1: Pruebas de la API (se escriben antes y deben fallar)

- [x] **T001** Crear `api/tests/integracion/test_entradas_factura.py`: registro de dos líneas con códigos en orden y saldos, kardex con la factura, promedio sobre saldo vigente, todo o nada con línea inválida, producto repetido, cabecera inválida, 0 y 51 líneas, producto inexistente sin guardar la línea anterior, campos extra (CA-4, CA-6, CA-7, CA-8, CA-9, CA-10; RN-5, RN-6, RN-7).
- [x] **T002** Agregar a `api/tests/unit/test_esquemas.py` los tipos estrictos de `LineaFactura` (RN-3).

## Fase 2: Implementación de la API

- [x] **T010** Agregar `LineaFactura` y `FacturaNueva` en `schemas.py`, `ProductoRepetido` y el campo opcional de `ProductoNoEncontrado` en `errors.py`, extraer `_agregar_entrada` e implementar `registrar_factura` en `services/inventario.py`, y la ruta `POST /api/entradas/factura`. *Verificable:* pasan T001 y T002 y toda la suite anterior.

## Fase 3: Interfaz web

- [x] **T020** Capturar de la API real `factura_creada`, `error_validacion_factura` y `error_producto_repetido` en `web/src/test/respuestas.json` y su manejador MSW.
- [x] **T021** Cambiar `api/entradas.js` y `hooks/consultas.js` (`registrarFactura`, `useRegistrarFactura`; quitar lo que queda sin uso) y hacer que `utils/errores.js` acepte rutas `lineas.N.campo`, con su prueba.
- [x] **T022** Reescribir `pages/Entradas.test.jsx` y luego `pages/Entradas.jsx` con cabecera, líneas, total y registro (CA-1 a CA-8, CA-10; CA-10, CA-11, CA-12 y CA-18 de la spec 001).

## Fase 4: Cierre

- [x] **T030** Verificar CA-1 a CA-10 en el navegador, marcar las casillas de `spec.md`, cambiar la spec a `implementada` y actualizar `README.md` si menciona las entradas. → **Abrir PR de `feature/entradas-por-factura`.**

## Cobertura de criterios de aceptación

| CA | Tareas |
|---|---|
| CA-1 | T022, T030 |
| CA-2 | T022, T030 |
| CA-3 | T022, T030 |
| CA-4 | T001, T010, T022 |
| CA-5 | T022 |
| CA-6 | T001, T010, T021, T022 |
| CA-7 | T001, T010, T021, T022 |
| CA-8 | T001, T010, T022 |
| CA-9 | T001, T030 |
| CA-10 | T001, T010, T022 |
