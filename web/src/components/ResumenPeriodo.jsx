import Moneda from "./Moneda";

function Cantidad({ valor, unidad }) {
  return (
    <>
      <span className="cifra">{valor}</span> {unidad}
    </>
  );
}

function Saldo({ titulo, saldo, unidad }) {
  return (
    <div className="resumen-bloque">
      <dt>{titulo}</dt>
      <dd>
        <Cantidad valor={saldo.cantidad} unidad={unidad} />
      </dd>
      <dd>
        C.P. <Moneda valor={saldo.costo_promedio} />
      </dd>
      <dd>
        Valor <Moneda valor={saldo.valor} />
      </dd>
    </div>
  );
}

function Total({ titulo, total, unidad }) {
  return (
    <div className="resumen-bloque">
      <dt>{titulo}</dt>
      <dd>
        <Cantidad valor={total.cantidad} unidad={unidad} />
      </dd>
      <dd>
        <Moneda valor={total.valor} />
      </dd>
    </div>
  );
}

/**
 * Resumen de un rango de fechas del kardex (spec 007, RN-6): saldo inicial, entradas, salidas y
 * saldo final, tal como los calcula la API. Avisa si hay fechas fuera de orden (RN-12).
 */
export default function ResumenPeriodo({ periodo, unidad }) {
  return (
    <section className="resumen-periodo" aria-label="Resumen del periodo">
      <dl>
        <Saldo titulo="Saldo inicial" saldo={periodo.saldo_inicial} unidad={unidad} />
        <Total titulo="Entradas" total={periodo.entradas} unidad={unidad} />
        <Total titulo="Salidas" total={periodo.salidas} unidad={unidad} />
        <Saldo titulo="Saldo final" saldo={periodo.saldo_final} unidad={unidad} />
      </dl>
      {periodo.fuera_de_orden && (
        <p role="note" className="resumen-nota">
          Hay movimientos registrados fuera de orden de fecha en este periodo, por eso el saldo
          inicial más las entradas y menos las salidas puede no dar el saldo final.
        </p>
      )}
    </section>
  );
}
