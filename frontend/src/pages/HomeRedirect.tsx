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
  const { rol, cargandoPerfil } = useAuthPerfil();

  if (cargandoPerfil) {
    return <div className="state-box">Sincronizando perfil clínico...</div>;
  }

  const destino = rol ? RUTA_INICIO_POR_ROL[rol] : "/login";
  return <Navigate to={destino} replace />;
}
