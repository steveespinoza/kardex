import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";

import Alert from "../components/Alert";
import DataTable from "../components/DataTable";
import FormField from "../components/FormField";
import Moneda from "../components/Moneda";
import { useEntradas, useProductos, useRegistrarEntrada } from "../hooks/consultas";
import { aplicarErroresDelServidor } from "../utils/errores";
import { fecha, hoyIso, moneda, subtotal } from "../utils/formato";
import { cantidad, costoUnitario, fechaNoFutura, productoId, texto } from "../utils/validacion";

const esquema = z.object({
  producto_id: productoId,
  proveedor: texto(120),
  nro_factura: texto(30),
  fecha_compra: fechaNoFutura,
  cantidad,
  costo_unitario: costoUnitario,
});
const CAMPOS = Object.keys(esquema.shape);

const valoresIniciales = () => ({
  producto_id: "",
  proveedor: "",
  nro_factura: "",
  fecha_compra: hoyIso(),
  cantidad: "",
  costo_unitario: "",
});

const columnas = [
  { clave: "codigo", titulo: "Código" },
  { clave: "fecha_compra", titulo: "Fecha", cifra: true, render: (e) => fecha(e.fecha_compra) },
  { clave: "producto_nombre", titulo: "Producto" },
  { clave: "proveedor", titulo: "Proveedor" },
  { clave: "nro_factura", titulo: "Factura" },
  { clave: "cantidad", titulo: "Cantidad", numerica: true },
  { clave: "unidad", titulo: "Unidad" },
  {
    clave: "costo_unitario",
    titulo: "Costo unit.",
    numerica: true,
    render: (e) => <Moneda valor={e.costo_unitario} />,
  },
  {
    clave: "subtotal",
    titulo: "Subtotal",
    numerica: true,
    render: (e) => <Moneda valor={e.subtotal} />,
  },
];

export default function Entradas() {
  const productos = useProductos();
  const entradas = useEntradas();
  const registrar = useRegistrarEntrada();
  const [mensaje, setMensaje] = useState(null);
  const {
    register,
    handleSubmit,
    reset,
    setError,
    control,
    formState: { errors },
  } = useForm({ resolver: zodResolver(esquema), defaultValues: valoresIniciales() });

  const [idElegido, cantidadEscrita, costoEscrito] = useWatch({
    control,
    name: ["producto_id", "cantidad", "costo_unitario"],
  });
  const elegido = productos.data?.find((p) => String(p.id) === idElegido);
  const subtotalVisible = subtotal(cantidadEscrita, costoEscrito);

  const enviar = handleSubmit(async (datos) => {
    setMensaje(null);
    try {
      const entrada = await registrar.mutateAsync(datos);
      reset(valoresIniciales());
      setMensaje({ tipo: "exito", texto: `Entrada ${entrada.codigo} registrada.` });
    } catch (error) {
      const general = aplicarErroresDelServidor(error, setError, CAMPOS);
      if (general) setMensaje({ tipo: "error", texto: general });
    }
  });

  return (
    <section>
      <h2>Entradas</h2>
      <Alert tipo={mensaje?.tipo}>{mensaje?.texto}</Alert>
      <form className="formulario" onSubmit={enviar} noValidate>
        <FormField id="producto_id" etiqueta="Producto" error={errors.producto_id?.message}>
          <select {...register("producto_id")}>
            <option value="">Selecciona…</option>
            {productos.data?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nombre}
              </option>
            ))}
          </select>
        </FormField>
        <FormField id="unidad" etiqueta="Unidad">
          <input value={elegido?.unidad ?? ""} readOnly tabIndex={-1} />
        </FormField>
        <FormField id="proveedor" etiqueta="Proveedor" error={errors.proveedor?.message}>
          <input {...register("proveedor")} />
        </FormField>
        <FormField id="nro_factura" etiqueta="N.º de factura" error={errors.nro_factura?.message}>
          <input {...register("nro_factura")} />
        </FormField>
        <FormField
          id="fecha_compra"
          etiqueta="Fecha de compra"
          error={errors.fecha_compra?.message}
        >
          <input type="date" max={hoyIso()} {...register("fecha_compra")} />
        </FormField>
        <FormField id="cantidad" etiqueta="Cantidad" error={errors.cantidad?.message}>
          <input type="number" min="1" step="1" inputMode="numeric" {...register("cantidad")} />
        </FormField>
        <FormField
          id="costo_unitario"
          etiqueta="Costo unitario (S/, sin IGV)"
          error={errors.costo_unitario?.message}
        >
          <input
            type="number"
            min="0.01"
            step="0.01"
            inputMode="decimal"
            {...register("costo_unitario")}
          />
        </FormField>
        <FormField id="subtotal" etiqueta="Subtotal">
          <input
            className="cifra"
            value={subtotalVisible ? moneda(subtotalVisible) : ""}
            readOnly
            tabIndex={-1}
          />
        </FormField>
        <button className="boton" type="submit" disabled={registrar.isPending}>
          Registrar entrada
        </button>
      </form>
      <DataTable
        titulo="Entradas registradas"
        columnas={columnas}
        filas={entradas.data}
        cargando={entradas.isPending}
        error={entradas.error}
        mensajeVacio="Aún no hay entradas registradas."
      />
    </section>
  );
}
