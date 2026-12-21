import { useState } from "react";

import BuscadorProducto from "../components/BuscadorProducto";
import DataTable from "../components/DataTable";
import FormField from "../components/FormField";
import Moneda from "../components/Moneda";
import Paginacion from "../components/Paginacion";
import { useKardex } from "../hooks/consultas";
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
  const [productoId, setProductoId] = useState("");
  const [pagina, setPagina] = useState(1);
  const kardex = useKardex(productoId, pagina);
  const producto = kardex.data?.producto;

  function elegir(id) {
    setProductoId(id);
    setPagina(1); // RN-5: cada producto empieza en su primera página
  }

  return (
    <section>
      <h2>Kardex</h2>
      <form className="formulario" onSubmit={(e) => e.preventDefault()}>
        <FormField id="producto" etiqueta="Producto">
          <BuscadorProducto valor={productoId} onCambiar={elegir} />
        </FormField>
      </form>
      {productoId && producto && (
        // RN-7: el saldo actual del producto, sea cual sea la página que se vea.
        <p className="kardex-resumen">
          Saldo actual: <span className="cifra">{producto.stock}</span> {producto.unidad} · Costo
          promedio <Moneda valor={producto.costo_promedio} /> · Valor{" "}
          <Moneda valor={producto.valor} />
        </p>
      )}
      {productoId ? (
        <DataTable
          titulo={producto && `${producto.codigo} · ${producto.nombre} (${producto.unidad})`}
          columnas={columnas}
          grupos={grupos}
          filas={kardex.data?.movimientos.registros}
          claveFila="codigo"
          cargando={kardex.isPending}
          error={kardex.error}
          mensajeVacio="Este producto aún no tiene movimientos."
          pie={<Paginacion datos={kardex.data?.movimientos} onCambiar={setPagina} />}
        />
      ) : (
        <p className="estado">Selecciona un producto para ver su kardex.</p>
      )}
    </section>
  );
}
