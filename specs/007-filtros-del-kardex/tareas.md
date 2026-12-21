# Tareas: Filtros del kardex

- **Especificación:** [spec.md](spec.md)
- **Plan:** [plan.md](plan.md)
- **Estado:** aprobado
- **Rama y Pull Request:** `feature/filtros-kardex` (una sola entrega)

Cada tarea es pequeña y verificable, y se entrega en un commit con `Tarea: TNNN` en el cuerpo. Entre paréntesis van los criterios de aceptación (CA) o las reglas (RN) que cubre.

## Fase 1: Pruebas de la API (se escriben antes y deben fallar)

- [x] **T010** En `api/tests/integracion/test_kardex.py`, agregar el ejemplo de la spec y las pruebas de filtros, periodo, validación y fechas fuera de orden (CA-1 a CA-4, CA-7 a CA-9, CA-11, CA-13, CA-14; RN-2, RN-3, RN-5 a RN-7, RN-11, RN-12).

## Fase 2: API

- [x] **T020** Hacer pasar T010:
  - `ParametrosKardex` y el periodo en `kardex_a_dict` (`schemas.py`);
  - filtros, `Periodo` y `_periodo` en `services/consultas.py`;
  - el endpoint en `blueprints/kardex.py`;
  - el ajuste de `_ver_kardex` en `asistente_herramientas.py`.

## Fase 3: Web

- [x] **T030** [P] Agregar `esteMes` y `mesAnterior` en `web/src/utils/formato.js`, con pruebas que incluyan los bordes de mes y de año (RN-4; CA-6).
- [x] **T031** Escribir las pruebas de `web/src/pages/Kardex.test.jsx`:
  - filtros enviados en la petición;
  - resumen y nota de fechas fuera de orden;
  - rango invertido;
  - atajos y «Limpiar»;
  - filtros conservados al cambiar de producto;
  - vuelta a la página 1;
  - saldo actual siempre visible.

  Agregar a `respuestas.json` una respuesta con `periodo` (CA-1 a CA-12, CA-14).
- [x] **T032** Hacer pasar T031:
  - `obtenerKardex` y `useKardex` con filtros;
  - en `Kardex.jsx`, los filtros y el componente `ResumenPeriodo`;
  - los estilos en `estilos.css`, con vista móvil (RN-1, RN-4, RN-6, RN-8 a RN-12).

## Fase 4: Cierre

- [ ] **T040** Revisar Kardex en el navegador con la base de desarrollo, en escritorio y en móvil. Actualizar `README.md` y `ARQUITECTURA.md` con los parámetros nuevos del endpoint.
- [ ] **T041** Cerrar la funcionalidad:
  - verificar todos los criterios;
  - pasar `revision-codigo`;
  - cambiar la spec a «implementada»;
  - abrir el PR.
