import { moneda } from "../utils/formato";

export default function Moneda({ valor }) {
  return <span className="numero">{moneda(valor)}</span>;
}
