import { Navigate } from "react-router-dom";
import { useAuthPerfil } from "../auth/AuthContext";
import type { Rol } from "../types/api";

const RUTA_INICIO_POR_ROL: Record<Rol, string> = {
  ADMIN: "/admin/metricas",
  MEDICO: "/citas",
  ENFERMERIA: "/enfermeria",
  LABORATORIO: "/laboratorio",
  FARMACIA: "/farmacia",
  PACIENTE: "/paciente",
};

export function HomeRedirect() {
  const { rol, cargandoPerfil, errorPerfil, recargarPerfil } = useAuthPerfil();

  if (cargandoPerfil) {
    return <div className="state-box">Sincronizando perfil clínico...</div>;
  }

  if (rol) {
    return <Navigate to={RUTA_INICIO_POR_ROL[rol]} replace />;
  }

  return (
    <section className="card">
      <h1>No se pudo determinar tu rol</h1>
      <p className="muted">
        {errorPerfil || "Tu sesión inició en Auth0 pero falta sincronizar el perfil con Django."}
      </p>
      <button type="button" className="btn-primary" onClick={() => void recargarPerfil()}>
        Reintentar sincronización
      </button>
    </section>
  );
}
