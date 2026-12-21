import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import Alert from "../components/Alert";
import DataTable from "../components/DataTable";
import FormField from "../components/FormField";
import Moneda from "../components/Moneda";
import { useCrearProducto, useProductos } from "../hooks/consultas";
import { aplicarErroresDelServidor } from "../utils/errores";
import { texto } from "../utils/validacion";

const texto = (maximo) =>
  z.string().trim().min(1, "No puede estar vacío").max(maximo, `Máximo ${maximo} caracteres`);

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

  const enviar = handleSubmit(async (datos) => {
    setMensaje(null);
    try {
      const producto = await crear.mutateAsync(datos);
      reset();
      setMensaje({ tipo: "exito", texto: `Producto ${producto.codigo} registrado.` });
    } catch (error) {
      const general = aplicarErroresDelServidor(error, setError, CAMPOS);
      if (general) setMensaje({ tipo: "error", texto: general });
    }
  });

  return (
    <section>
      <h2>Productos</h2>
      <Alert tipo={mensaje?.tipo}>{mensaje?.texto}</Alert>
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
        <button className="boton" type="submit" disabled={crear.isPending}>
          Registrar producto
        </button>
      </form>
      <DataTable
        titulo="Inventario actual"
        columnas={columnas}
        filas={productos.data}
        cargando={productos.isPending}
        error={productos.error}
        mensajeVacio="Aún no hay productos. Registra el primero con el formulario."
      />
    </section>
  );
}
