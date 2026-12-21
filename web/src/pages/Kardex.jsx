import { useState } from "react";

import DataTable from "../components/DataTable";
import FormField from "../components/FormField";
import Moneda from "../components/Moneda";
import { useKardex, useProductos } from "../hooks/consultas";
import { fecha } from "../utils/formato";

const soloSi = (tipo, render) => (m) => (m.tipo === tipo ? render(m) : "");

const columnasMovimiento = (tipo) => [
  {
    clave: `${tipo}-cantidad`,
    titulo: "Cant.",
    numerica: true,
    render: soloSi(tipo, (m) => m.cantidad),
  },
  {
    clave: `${tipo}-costo`,
    titulo: "C.U.",
    numerica: true,
    render: soloSi(tipo, (m) => <Moneda valor={m.costo_unitario} />),
  },
  {
    clave: `${tipo}-total`,
    titulo: "Total",
    numerica: true,
    render: soloSi(tipo, (m) => <Moneda valor={m.costo_total} />),
  },
];

const columnas = [
  { clave: "fecha", titulo: "Fecha", cifra: true, render: (m) => fecha(m.fecha) },
  { clave: "codigo", titulo: "Código" },
  {
    clave: "tipo",
    titulo: "Detalle",
    render: (m) => (m.tipo === "entrada" ? "Entrada" : "Salida"),
  },
  ...columnasMovimiento("entrada"),
  ...columnasMovimiento("salida"),
  { clave: "saldo_cantidad", titulo: "Cant.", numerica: true },
  {
    clave: "saldo_costo_promedio",
    titulo: "C.U.",
    numerica: true,
    render: (m) => <Moneda valor={m.saldo_costo_promedio} />,
  },
  {
    clave: "saldo_valor",
    titulo: "Total",
    numerica: true,
    render: (m) => <Moneda valor={m.saldo_valor} />,
  },
];

const grupos = [
  { titulo: "Movimiento", columnas: 3 },
  { titulo: "Entrada", columnas: 3 },
  { titulo: "Salida", columnas: 3 },
  { titulo: "Saldo", columnas: 3 },
];

export default function Kardex() {
  const productos = useProductos();
  const [productoId, setProductoId] = useState("");
  const kardex = useKardex(productoId);

  return (
    <section>
      <h2>Kardex</h2>
      <form className="formulario" onSubmit={(e) => e.preventDefault()}>
        <FormField id="producto" etiqueta="Producto">
          <select value={productoId} onChange={(e) => setProductoId(e.target.value)}>
            <option value="">Selecciona…</option>
            {productos.data?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nombre}
              </option>
            ))}
          </select>
        </FormField>
      </form>
      {productoId ? (
        <DataTable
          titulo={
            kardex.data &&
            `${kardex.data.producto.codigo} · ${kardex.data.producto.nombre} (${kardex.data.producto.unidad})`
          }
          columnas={columnas}
          grupos={grupos}
          filas={kardex.data?.movimientos}
          claveFila="codigo"
          cargando={kardex.isPending}
          error={kardex.error}
          mensajeVacio="Este producto aún no tiene movimientos."
        />
      ) : (
        <p className="estado">Selecciona un producto para ver su kardex.</p>
      )}
    </section>
  );
}
