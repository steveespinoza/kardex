import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import Alert from "../components/Alert";
import DataTable from "../components/DataTable";
import FormField from "../components/FormField";
import Modal from "../components/Modal";
import Moneda from "../components/Moneda";
import { useCrearProducto, useProductos } from "../hooks/consultas";
import { aplicarErroresDelServidor } from "../utils/errores";
import { texto } from "../utils/validacion";

const esquema = z.object({ nombre: texto(120), categoria: texto(60), unidad: texto(20) });
const CAMPOS = ["nombre", "categoria", "unidad"];

const columnas = [
  { clave: "codigo", titulo: "Código" },
  { clave: "nombre", titulo: "Nombre" },
  { clave: "categoria", titulo: "Categoría" },
  { clave: "unidad", titulo: "Unidad" },
  { clave: "stock", titulo: "Stock", numerica: true },
  {
    clave: "costo_promedio",
    titulo: "Costo promedio",
    numerica: true,
    render: (p) => <Moneda valor={p.costo_promedio} />,
  },
  { clave: "valor", titulo: "Valor", numerica: true, render: (p) => <Moneda valor={p.valor} /> },
];

export default function Productos() {
  const productos = useProductos();
  const crear = useCrearProducto();
  const [mensaje, setMensaje] = useState(null);
  const [errorGeneral, setErrorGeneral] = useState(null);
  const [abierto, setAbierto] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(esquema),
    defaultValues: { nombre: "", categoria: "", unidad: "" },
  });

  function abrir() {
    reset();
    setErrorGeneral(null);
    setMensaje(null);
    setAbierto(true);
  }

  const enviar = handleSubmit(async (datos) => {
    setErrorGeneral(null);
    try {
      const producto = await crear.mutateAsync(datos);
      setAbierto(false);
      setMensaje({ tipo: "exito", texto: `Producto ${producto.codigo} registrado.` });
    } catch (error) {
      setErrorGeneral(aplicarErroresDelServidor(error, setError, CAMPOS));
    }
  });

  return (
    <section>
      <h2>Productos</h2>
      <Alert tipo={mensaje?.tipo}>{mensaje?.texto}</Alert>
      <div className="barra-acciones">
        <button className="boton" type="button" onClick={abrir}>
          Nuevo producto
        </button>
      </div>
      <Modal abierto={abierto} titulo="Nuevo producto" onCerrar={() => setAbierto(false)}>
        <Alert tipo="error">{errorGeneral}</Alert>
        <form className="formulario" onSubmit={enviar} noValidate>
          <FormField id="nombre" etiqueta="Nombre" error={errors.nombre?.message}>
            <input {...register("nombre")} autoComplete="off" />
          </FormField>
          <FormField id="categoria" etiqueta="Categoría" error={errors.categoria?.message}>
            <input {...register("categoria")} autoComplete="off" />
          </FormField>
          <FormField
            id="unidad"
            etiqueta="Unidad"
            error={errors.unidad?.message}
            ayuda="kg, caja, und…"
          >
            <input {...register("unidad")} autoComplete="off" />
          </FormField>
          <div className="formulario-acciones">
            <button
              className="boton boton-secundario"
              type="button"
              onClick={() => setAbierto(false)}
            >
              Cancelar
            </button>
            <button className="boton" type="submit" disabled={crear.isPending}>
              Registrar producto
            </button>
          </div>
        </form>
      </Modal>
      <DataTable
        titulo="Inventario actual"
        columnas={columnas}
        filas={productos.data}
        cargando={productos.isPending}
        error={productos.error}
        mensajeVacio="Aún no hay productos. Registra el primero con «Nuevo producto»."
      />
    </section>
  );
}
