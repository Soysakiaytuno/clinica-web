import { useAuth0 } from "@auth0/auth0-react";
import type { ReactNode } from "react";
import { Navigate, Outlet } from "react-router-dom";
import { AccessDeniedPage } from "../pages/AccessDeniedPage";
import type { Rol } from "../types/api";
import { useAuthPerfil } from "./AuthContext";

export interface ProtectedRouteProps {
  allowedRoles?: Rol[];
  children?: ReactNode;
}

export function ProtectedRoute({ allowedRoles, children }: ProtectedRouteProps) {
  const { isAuthenticated, isLoading } = useAuth0();
  const { rol, cargandoPerfil } = useAuthPerfil();

  if (isLoading || cargandoPerfil) {
    return <div className="center-screen">Verificando acceso...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && allowedRoles.length > 0 && (!rol || !allowedRoles.includes(rol))) {
    return <AccessDeniedPage />;
  }

  return <>{children ?? <Outlet />}</>;
}
