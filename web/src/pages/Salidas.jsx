import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { Controller, useForm, useWatch } from "react-hook-form";
import { z } from "zod";

import Alert from "../components/Alert";
import BuscadorProducto from "../components/BuscadorProducto";
import DataTable from "../components/DataTable";
import FormField from "../components/FormField";
import Moneda from "../components/Moneda";
import Paginacion from "../components/Paginacion";
import { useRegistrarSalida, useSalidas } from "../hooks/consultas";
import { aplicarErroresDelServidor } from "../utils/errores";
import { fecha, hoyIso, moneda } from "../utils/formato";
import { cantidad, fechaNoFutura, productoId } from "../utils/validacion";

const esquema = z.object({ producto_id: productoId, fecha_salida: fechaNoFutura, cantidad });
const CAMPOS = Object.keys(esquema.shape);

const valoresIniciales = () => ({ producto_id: "", fecha_salida: hoyIso(), cantidad: "" });

const columnas = [
  { clave: "codigo", titulo: "Código" },
  { clave: "fecha_salida", titulo: "Fecha", cifra: true, render: (s) => fecha(s.fecha_salida) },
  { clave: "producto_nombre", titulo: "Producto" },
  { clave: "cantidad", titulo: "Cantidad", numerica: true },
  { clave: "unidad", titulo: "Unidad" },
  {
    clave: "costo_unitario",
    titulo: "Costo unit.",
    numerica: true,
    render: (s) => <Moneda valor={s.costo_unitario} />,
  },
  {
    clave: "costo_total",
    titulo: "Costo total",
    numerica: true,
    render: (s) => <Moneda valor={s.costo_total} />,
  },
];

export default function Salidas() {
  const [pagina, setPagina] = useState(1);
  const salidas = useSalidas(pagina);
  // El buscador entrega el producto elegido completo: de ahí salen su stock y su unidad.
  const [producto, setProducto] = useState(null);
  const registrar = useRegistrarSalida();
  const [mensaje, setMensaje] = useState(null);
  const {
    register,
    handleSubmit,
    reset,
    setError,
    control,
    formState: { errors },
  } = useForm({ resolver: zodResolver(esquema), defaultValues: valoresIniciales() });

  const idElegido = useWatch({ control, name: "producto_id" });
  const elegido = producto && String(producto.id) === idElegido ? producto : null;

  const enviar = handleSubmit(async (datos) => {
    setMensaje(null);
    // Aviso inmediato con el stock en pantalla; la API vuelve a validar con el stock real.
    if (elegido && datos.cantidad > elegido.stock) {
      setError("cantidad", { message: `Supera el stock disponible (${elegido.stock})` });
      return;
    }
    try {
      const salida = await registrar.mutateAsync(datos);
      reset(valoresIniciales());
      setPagina(1); // RN-6: la nueva salida aparece primero en la página 1
      setMensaje({
        tipo: "exito",
        texto: `Salida ${salida.codigo} registrada: ${salida.cantidad} ${salida.unidad} por ${moneda(salida.costo_total)}.`,
      });
    } catch (error) {
      // El stock mostrado estaba desactualizado: se muestra el que informa la API.
      const disponible = error.detalle?.stock_disponible;
      if (elegido && disponible !== undefined) setProducto({ ...elegido, stock: disponible });
      const general = aplicarErroresDelServidor(error, setError, CAMPOS);
      if (general) setMensaje({ tipo: "error", texto: general });
    }
  });

  return (
    <section>
      <h2>Salidas</h2>
      <Alert tipo={mensaje?.tipo}>{mensaje?.texto}</Alert>
      <form className="formulario" onSubmit={enviar} noValidate>
        <Controller
          control={control}
          name="producto_id"
          render={({ field }) => (
            <FormField id="producto_id" etiqueta="Producto" error={errors.producto_id?.message}>
              <BuscadorProducto
                ref={field.ref}
                valor={field.value}
                onCambiar={(id, elegido) => {
                  field.onChange(id);
                  setProducto(elegido);
                }}
                onBlur={field.onBlur}
              />
            </FormField>
          )}
        />
        <FormField id="stock" etiqueta="Stock disponible">
          <input
            className="cifra"
            value={elegido ? `${elegido.stock} ${elegido.unidad}` : ""}
            readOnly
            tabIndex={-1}
          />
        </FormField>
        <FormField
          id="fecha_salida"
          etiqueta="Fecha de salida"
          error={errors.fecha_salida?.message}
        >
          <input type="date" max={hoyIso()} {...register("fecha_salida")} />
        </FormField>
        <FormField id="cantidad" etiqueta="Cantidad a retirar" error={errors.cantidad?.message}>
          <input type="number" min="1" step="1" inputMode="numeric" {...register("cantidad")} />
        </FormField>
        <button className="boton" type="submit" disabled={registrar.isPending}>
          Registrar salida
        </button>
      </form>
      <DataTable
        titulo="Salidas registradas"
        columnas={columnas}
        filas={salidas.data?.registros}
        cargando={salidas.isPending}
        error={salidas.error}
        mensajeVacio="Aún no hay salidas registradas."
        pie={<Paginacion datos={salidas.data} onCambiar={setPagina} />}
      />
    </section>
  );
}
