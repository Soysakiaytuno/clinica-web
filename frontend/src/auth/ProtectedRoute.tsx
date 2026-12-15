import type { ReactNode } from "react";
import { Outlet } from "react-router-dom";
import type { Rol } from "../types/api";

export interface ProtectedRouteProps {
  allowedRoles?: Rol[];
  children?: ReactNode;
}

/**
 * PRÁCTICA MANUAL:
 * Completa la lógica del guard de rutas usando `useAuth0()`, `useAuthPerfil()`,
 * `<Navigate to="/login" replace />` y `<AccessDeniedPage />`:
 *
 * 1. Mientras `isLoading` o `cargandoPerfil` sean `true`, muestra un estado de carga simple.
 * 2. Si `!isAuthenticated`, redirige a `/login` con `<Navigate to="/login" replace />`.
 * 3. Si `allowedRoles` tiene elementos y `!rol || !allowedRoles.includes(rol)`,
 *    renderiza `<AccessDeniedPage />` (403).
 * 4. Si todo es válido, renderiza `children ?? <Outlet />`.
 */
export function ProtectedRoute({ allowedRoles, children }: ProtectedRouteProps) {
  // TODO: reemplaza estas líneas con los 4 pasos descritos arriba
  void allowedRoles;
  return <>{children ?? <Outlet />}</>;
}
