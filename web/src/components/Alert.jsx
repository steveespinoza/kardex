/** Mensaje no bloqueante. Los errores se anuncian de inmediato a lectores de pantalla. */
export default function Alert({ tipo = "info", children }) {
  if (!children) return null;
  return (
    <div className={`alerta alerta-${tipo}`} role={tipo === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}
