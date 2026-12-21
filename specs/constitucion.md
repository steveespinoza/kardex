# Constitución del proyecto

Principios que toda especificación, plan e implementación debe respetar. Si una propuesta los contradice, se cambia la propuesta o se modifica esta constitución de forma explícita en un PR propio.

## 1. Alcance mínimo

Se construye solo lo especificado. Nada de funcionalidades "por si acaso": usuarios, anulaciones, multi-tienda o varios ítems por movimiento entran únicamente cuando exista una especificación aprobada para ellos.

## 2. Exactitud del inventario

- La valorización es por **promedio ponderado**. En una entrada: `promedio = (valor_saldo + cantidad × costo) / (cantidad_saldo + cantidad)`. Una salida se valoriza al promedio vigente y no lo modifica.
- El stock nunca es negativo: una salida mayor al stock disponible se rechaza.
- Las cantidades son enteras y mayores que cero.
- Los montos se manejan como decimales exactos (`Decimal` / `NUMERIC`), nunca como `float`. Costos en soles, sin IGV, con 2 decimales al presentarse.

## 3. El servidor es la autoridad

Las reglas de negocio viven en la capa de servicios del backend. El frontend valida solo por comodidad del usuario. Códigos automáticos, unidad de una entrada y saldos los calcula siempre el servidor.

## 4. Primero la especificación

Ningún código entra sin una especificación (`spec.md`) y un plan (`plan.md`) aprobados. Los cambios de comportamiento actualizan primero la especificación.

## 5. Pruebas sobre las reglas críticas

Toda regla de negocio (promedio ponderado, rechazo por falta de stock, cálculos de montos) tiene pruebas automáticas antes de darse por terminada.

## 6. Cambios pequeños y revisables

Una rama por funcionalidad o corrección, Pull Requests enfocados y nunca push directo a `main`.
