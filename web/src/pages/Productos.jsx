import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import Alert from "../components/Alert";
import DataTable from "../components/DataTable";
import FormField from "../components/FormField";
import Modal from "../components/Modal";
import Moneda from "../components/Moneda";
import Paginacion from "../components/Paginacion";
import { useCategorias, useCrearProducto, useProductos, useUnidades } from "../hooks/consultas";
import { aplicarErroresDelServidor } from "../utils/errores";
import { idElegido, texto } from "../utils/validacion";

const esquema = z.object({
  nombre: texto(120),
  categoria_id: idElegido("Selecciona una categoría"),
  unidad: z.string().min(1, "Selecciona una unidad"),
});
const CAMPOS = ["nombre", "categoria_id", "unidad"];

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
  const [pagina, setPagina] = useState(1);
  const productos = useProductos(pagina);
  const unidades = useUnidades();
  const categorias = useCategorias();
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
    defaultValues: { nombre: "", categoria_id: "", unidad: "" },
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
      setPagina(1); // RN-6: se vuelve a la primera página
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
          <FormField id="categoria_id" etiqueta="Categoría" error={errors.categoria_id?.message}>
            <select {...register("categoria_id")}>
              <option value="">Selecciona…</option>
              {categorias.data?.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nombre}
                </option>
              ))}
            </select>
          </FormField>
          <FormField id="unidad" etiqueta="Unidad" error={errors.unidad?.message}>
            <select {...register("unidad")}>
              <option value="">Selecciona…</option>
              {unidades.data?.map((u) => (
                <option key={u} value={u}>
                  {u}
                </option>
              ))}
            </select>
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
        filas={productos.data?.registros}
        cargando={productos.isPending}
        error={productos.error}
        mensajeVacio="Aún no hay productos. Registra el primero con «Nuevo producto»."
        pie={<Paginacion datos={productos.data} onCambiar={setPagina} />}
      />
    </section>
  );
}
