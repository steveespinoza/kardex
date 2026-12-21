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

## Flujo de trabajo

- `main` está protegida: no se hace push directo. Todo cambio entra por Pull Request.
- Ramas: `feature/`, `fix/`, `docs/`, `refactor/`, `test/` o `chore/` seguido de una descripción corta (por ejemplo `feature/registro-salidas`).
- Commits con [Conventional Commits](https://www.conventionalcommits.org/es/) en español: `feat: registra salidas con validación de stock`.
- Cada PR enlaza la especificación que implementa y usa la plantilla de `.github/pull_request_template.md`.
