import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { Controller, useFieldArray, useForm, useWatch } from "react-hook-form";
import { z } from "zod";

import Alert from "../components/Alert";
import BuscadorProducto from "../components/BuscadorProducto";
import FormField from "../components/FormField";
import { useRegistrarFactura } from "../hooks/consultas";
import { aplicarErroresDelServidor } from "../utils/errores";
import { hoyIso, moneda, subtotal, sumaMontos } from "../utils/formato";
import { cantidad, costoUnitario, fechaNoFutura, productoId, texto } from "../utils/validacion";

const MAXIMO_LINEAS = 50;
const REPETIDO = "Producto repetido en la factura";

const esquema = z
  .object({
    proveedor: texto(120),
    nro_factura: texto(30),
    fecha_compra: fechaNoFutura,
    lineas: z
      .array(z.object({ producto_id: productoId, cantidad, costo_unitario: costoUnitario }))
      .min(1, "Agrega al menos un producto")
      .max(MAXIMO_LINEAS, `Máximo ${MAXIMO_LINEAS} productos por factura`),
  })
  .superRefine(({ lineas }, ctx) => {
    const vistos = new Set();
    lineas.forEach(({ producto_id }, indice) => {
      if (vistos.has(producto_id)) {
        ctx.addIssue({
          code: "custom",
          path: ["lineas", indice, "producto_id"],
          message: REPETIDO,
        });
      }
      vistos.add(producto_id);
    });
  });

const CABECERA = ["proveedor", "nro_factura", "fecha_compra"];
const esCampoVisible = (campo) =>
  CABECERA.includes(campo) || /^lineas\.\d+\.(producto_id|cantidad|costo_unitario)$/.test(campo);

const lineaVacia = () => ({ producto_id: "", cantidad: "", costo_unitario: "" });
const valoresIniciales = () => ({
  proveedor: "",
  nro_factura: "",
  fecha_compra: hoyIso(),
  lineas: [lineaVacia()],
});

function mensajeDeExito(entradas) {
  if (entradas.length === 1) return `Entrada ${entradas[0].codigo} registrada.`;
  return `Entradas ${entradas[0].codigo} a ${entradas.at(-1).codigo} registradas.`;
}

export default function Entradas() {
  // Unidad de cada producto elegido en el buscador, por id (la unidad la fija el servidor).
  const [unidades, setUnidades] = useState({});
  const registrar = useRegistrarFactura();
  const [mensaje, setMensaje] = useState(null);
  const {
    register,
    handleSubmit,
    reset,
    setError,
    control,
    formState: { errors },
  } = useForm({ resolver: zodResolver(esquema), defaultValues: valoresIniciales() });
  const { fields, append, remove } = useFieldArray({ control, name: "lineas" });

  const lineas = useWatch({ control, name: "lineas" }) ?? [];
  const subtotales = lineas.map((l) => subtotal(l.cantidad, l.costo_unitario));
  const total = sumaMontos(subtotales);
  const unidadDe = (id) => (id && unidades[id]) || "";

  const validarYEnviar = handleSubmit(async (datos) => {
    try {
      const { entradas } = await registrar.mutateAsync(datos);
      reset(valoresIniciales());
      setMensaje({ tipo: "exito", texto: mensajeDeExito(entradas) });
    } catch (error) {
      const general = aplicarErroresDelServidor(error, setError, esCampoVisible);
      if (general) setMensaje({ tipo: "error", texto: general });
    }
  });

  function enviar(evento) {
    setMensaje(null);
    return validarYEnviar(evento);
  }

  return (
    <section>
      <h2>Entradas</h2>
      <Alert tipo={mensaje?.tipo}>{mensaje?.texto}</Alert>
      <form onSubmit={enviar} noValidate>
        <fieldset className="formulario">
          <legend className="solo-lector">Datos de la factura</legend>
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
        </fieldset>

        <div className="tabla-contenedor">
          <table className="tabla-lineas">
            <caption>Productos de la factura · costos en S/, sin IGV</caption>
            <thead>
              <tr>
                <th scope="col">Producto</th>
                <th scope="col">Unidad</th>
                <th scope="col" className="numero">
                  Cantidad
                </th>
                <th scope="col" className="numero">
                  Costo unit.
                </th>
                <th scope="col" className="numero">
                  Subtotal
                </th>
                <th scope="col">
                  <span className="solo-lector">Acciones</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {fields.map((field, i) => {
                const n = i + 1;
                const error = errors.lineas?.[i];
                return (
                  <tr key={field.id}>
                    <td>
                      <Controller
                        control={control}
                        name={`lineas.${i}.producto_id`}
                        render={({ field }) => (
                          <FormField
                            id={`lineas-${i}-producto`}
                            etiqueta={`Producto (línea ${n})`}
                            error={error?.producto_id?.message}
                            etiquetaOculta
                          >
                            <BuscadorProducto
                              ref={field.ref}
                              valor={field.value}
                              onCambiar={(id, producto) => {
                                field.onChange(id);
                                if (producto) {
                                  setUnidades((u) => ({ ...u, [id]: producto.unidad }));
                                }
                              }}
                              onBlur={field.onBlur}
                            />
                          </FormField>
                        )}
                      />
                    </td>
                    <td>
                      <FormField
                        id={`lineas-${i}-unidad`}
                        etiqueta={`Unidad (línea ${n})`}
                        etiquetaOculta
                      >
                        <input
                          className="campo-unidad"
                          value={unidadDe(lineas[i]?.producto_id)}
                          readOnly
                          tabIndex={-1}
                        />
                      </FormField>
                    </td>
                    <td>
                      <FormField
                        id={`lineas-${i}-cantidad`}
                        etiqueta={`Cantidad (línea ${n})`}
                        error={error?.cantidad?.message}
                        etiquetaOculta
                      >
                        <input
                          className="cifra numero"
                          type="number"
                          min="1"
                          step="1"
                          inputMode="numeric"
                          {...register(`lineas.${i}.cantidad`)}
                        />
                      </FormField>
                    </td>
                    <td>
                      <FormField
                        id={`lineas-${i}-costo`}
                        etiqueta={`Costo unitario (línea ${n})`}
                        error={error?.costo_unitario?.message}
                        etiquetaOculta
                      >
                        <input
                          className="cifra numero"
                          type="number"
                          min="0.01"
                          step="0.01"
                          inputMode="decimal"
                          {...register(`lineas.${i}.costo_unitario`)}
                        />
                      </FormField>
                    </td>
                    <td>
                      <FormField
                        id={`lineas-${i}-subtotal`}
                        etiqueta={`Subtotal (línea ${n})`}
                        etiquetaOculta
                      >
                        <input
                          className="cifra numero"
                          value={subtotales[i] ? moneda(subtotales[i]) : ""}
                          readOnly
                          tabIndex={-1}
                        />
                      </FormField>
                    </td>
                    <td>
                      <button
                        className="boton boton-secundario"
                        type="button"
                        aria-label={`Quitar línea ${n}`}
                        disabled={fields.length === 1}
                        onClick={() => remove(i)}
                      >
                        Quitar
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <div className="factura-pie">
          <button
            className="boton boton-secundario"
            type="button"
            disabled={fields.length >= MAXIMO_LINEAS}
            onClick={() =>
              append(lineaVacia(), { focusName: `lineas.${fields.length}.producto_id` })
            }
          >
            Agregar producto
          </button>
          <FormField id="total" etiqueta="Total de la factura">
            <input className="cifra numero" value={moneda(total)} readOnly tabIndex={-1} />
          </FormField>
          <button className="boton" type="submit" disabled={registrar.isPending}>
            Registrar factura
          </button>
        </div>
      </form>
    </section>
  );
}
