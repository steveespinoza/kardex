import { Navigate, NavLink, Route, Routes } from "react-router";

import Asistente from "./pages/Asistente";
import Entradas from "./pages/Entradas";
import Kardex from "./pages/Kardex";
import Productos from "./pages/Productos";
import Salidas from "./pages/Salidas";

const SECCIONES = [
  { ruta: "/productos", nombre: "Productos", Pagina: Productos },
  { ruta: "/entradas", nombre: "Entradas", Pagina: Entradas },
  { ruta: "/salidas", nombre: "Salidas", Pagina: Salidas },
  { ruta: "/kardex", nombre: "Kardex", Pagina: Kardex },
  { ruta: "/asistente", nombre: "Asistente", Pagina: Asistente },
];

export default function Rutas() {
  return (
    <>
      <header className="cabecera">
        <h1>Kardex</h1>
      </header>
      <nav className="navegacion" aria-label="Secciones">
        {SECCIONES.map((s) => (
          <NavLink key={s.ruta} to={s.ruta}>
            {s.nombre}
          </NavLink>
        ))}
      </nav>
      <main>
        <Routes>
          <Route path="/" element={<Navigate to="/productos" replace />} />
          {SECCIONES.map(({ ruta, Pagina }) => (
            <Route key={ruta} path={ruta} element={<Pagina />} />
          ))}
          <Route path="*" element={<Navigate to="/productos" replace />} />
        </Routes>
      </main>
    </>
  );
}
