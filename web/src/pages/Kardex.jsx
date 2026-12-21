import { useState } from "react";

import BuscadorProducto from "../components/BuscadorProducto";
import DataTable from "../components/DataTable";
import FormField from "../components/FormField";
import Moneda from "../components/Moneda";
import Paginacion from "../components/Paginacion";
import ResumenPeriodo from "../components/ResumenPeriodo";
import { useKardex } from "../hooks/consultas";
import { esteMes, fecha, mesAnterior } from "../utils/formato";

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

const SIN_FILTROS = { desde: "", hasta: "", tipo: "" };

export default function Kardex() {
  const [productoId, setProductoId] = useState("");
  const [pagina, setPagina] = useState(1);
  const [filtros, setFiltros] = useState(SIN_FILTROS);
  // RN-3: un rango invertido no se consulta.
  const rangoInvertido = Boolean(filtros.desde && filtros.hasta && filtros.desde > filtros.hasta);
  const kardex = useKardex(productoId, pagina, filtros, !rangoInvertido);
  const producto = kardex.data?.producto;
  const periodo = kardex.data?.periodo;
  const hayFiltros = Boolean(filtros.desde || filtros.hasta || filtros.tipo);
  const hayFechas = Boolean(filtros.desde || filtros.hasta);

  function elegir(id) {
    setProductoId(id);
    setPagina(1); // RN-5 de 005: cada producto empieza en su primera página
  }

  function filtrar(cambios) {
    setFiltros((actuales) => ({ ...actuales, ...cambios }));
    setPagina(1); // RN-8: cualquier filtro vuelve a la página 1
  }

  function limpiar() {
    setFiltros(SIN_FILTROS);
    setPagina(1);
  }

  return (
    <section>
      <h2>Kardex</h2>
      <form className="formulario" onSubmit={(e) => e.preventDefault()}>
        <FormField id="producto" etiqueta="Producto">
          <BuscadorProducto valor={productoId} onCambiar={elegir} />
        </FormField>
        <FormField
          id="desde"
          etiqueta="Desde"
          error={rangoInvertido ? "La fecha Desde no puede ser posterior a Hasta" : undefined}
        >
          <input
            type="date"
            value={filtros.desde}
            onChange={(e) => filtrar({ desde: e.target.value })}
          />
        </FormField>
        <FormField id="hasta" etiqueta="Hasta">
          <input
            type="date"
            value={filtros.hasta}
            onChange={(e) => filtrar({ hasta: e.target.value })}
          />
        </FormField>
        <FormField id="tipo" etiqueta="Tipo">
          <select value={filtros.tipo} onChange={(e) => filtrar({ tipo: e.target.value })}>
            <option value="">Todos</option>
            <option value="entrada">Entradas</option>
            <option value="salida">Salidas</option>
          </select>
        </FormField>
        <div className="formulario-acciones kardex-atajos">
          <button type="button" className="boton-secundario" onClick={() => filtrar(esteMes())}>
            Este mes
          </button>
          <button type="button" className="boton-secundario" onClick={() => filtrar(mesAnterior())}>
            Mes anterior
          </button>
          <button
            type="button"
            className="boton-secundario"
            onClick={limpiar}
            disabled={!hayFiltros}
          >
            Limpiar
          </button>
        </div>
      </form>
      {productoId && producto && (
        // RN-7 de 005 y RN-9: el saldo actual del producto, sea cual sea la página o el filtro.
        <p className="kardex-resumen">
          Saldo actual: <span className="cifra">{producto.stock}</span> {producto.unidad} · Costo
          promedio <Moneda valor={producto.costo_promedio} /> · Valor{" "}
          <Moneda valor={producto.valor} />
        </p>
      )}
      {productoId && periodo && producto && (
        <ResumenPeriodo periodo={periodo} unidad={producto.unidad} />
      )}
      {!productoId ? (
        <p className="estado">Selecciona un producto para ver su kardex.</p>
      ) : rangoInvertido ? null : (
        <DataTable
          titulo={producto && `${producto.codigo} · ${producto.nombre} (${producto.unidad})`}
          columnas={columnas}
          grupos={grupos}
          filas={kardex.data?.movimientos.registros}
          claveFila="codigo"
          cargando={kardex.isPending}
          error={kardex.error}
          mensajeVacio={
            hayFechas
              ? "No hay movimientos en este periodo."
              : hayFiltros
                ? "No hay movimientos con estos filtros."
                : "Este producto aún no tiene movimientos."
          }
          pie={<Paginacion datos={kardex.data?.movimientos} onCambiar={setPagina} />}
        />
      )}
    </section>
  );
}
