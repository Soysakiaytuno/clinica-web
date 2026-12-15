import { Link } from "react-router-dom";
import { useAuthPerfil } from "../auth/AuthContext";

export function AccessDeniedPage() {
  const { rol } = useAuthPerfil();

  return (
    <section className="card" role="alert">
      <h1>403 · Acceso denegado</h1>
      <p>
        Tu rol actual ({rol || "sin rol asignado"}) no tiene autorización para acceder a esta
        sección.
      </p>
      <Link to="/" className="btn-primary">
        Volver a mi inicio
      </Link>
    </section>
  );
}
