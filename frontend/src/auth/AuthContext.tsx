import { useAuth0 } from "@auth0/auth0-react";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { limpiarTodaLaCache } from "../api/cache";
import { ApiRequestError, DJANGO_URL, useApiFetch } from "../api/httpClient";
import { ROLES_SISTEMA, type PerfilUsuario, type Rol } from "../types/api";

const ROLE_CLAIM = "https://clinica-web/rol";

interface AuthContextValue {
  perfil: PerfilUsuario | null;
  rol: Rol | null;
  cargandoPerfil: boolean;
  errorPerfil: string | null;
  recargarPerfil: () => Promise<void>;
  cerrarSesion: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function normalizarRol(valor: unknown): Rol | null {
  if (typeof valor !== "string") return null;
  const upper = valor.toUpperCase() as Rol;
  return ROLES_SISTEMA.includes(upper) ? upper : null;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading, user, logout } = useAuth0();
  const { apiFetch } = useApiFetch();

  const [perfil, setPerfil] = useState<PerfilUsuario | null>(null);
  const [rol, setRol] = useState<Rol | null>(null);
  const [cargandoPerfil, setCargandoPerfil] = useState(false);
  const [sincronizado, setSincronizado] = useState(false);
  const [errorPerfil, setErrorPerfil] = useState<string | null>(null);

  const sincronizarPerfil = useCallback(async () => {
    if (!isAuthenticated) {
      setPerfil(null);
      setRol(null);
      setErrorPerfil(null);
      setSincronizado(false);
      return;
    }

    // Lectura preliminar del rol desde el claim del token antes de sincronizar con Django
    const rolClaim = normalizarRol(user?.[ROLE_CLAIM]);
    if (rolClaim) {
      setRol(rolClaim);
    }

    setCargandoPerfil(true);
    setErrorPerfil(null);
    try {
      const datos = await apiFetch<PerfilUsuario>(`${DJANGO_URL}/api/auth/me`, {
        method: "GET",
        abortKey: "auth-me",
      });
      setPerfil(datos);
      setRol(normalizarRol(datos.rol) || rolClaim);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      const mensaje =
        err instanceof ApiRequestError
          ? err.detalle
          : "No se pudo sincronizar el perfil con el servidor.";
      setErrorPerfil(mensaje);
    } finally {
      setCargandoPerfil(false);
      setSincronizado(true);
    }
  }, [apiFetch, isAuthenticated, user]);

  useEffect(() => {
    if (!isLoading) {
      void sincronizarPerfil();
    }
  }, [isLoading, sincronizarPerfil]);

  const cerrarSesion = useCallback(() => {
    // Limpieza total en memoria, caché de consultas y storages locales antes de redirigir
    setPerfil(null);
    setRol(null);
    setErrorPerfil(null);
    setSincronizado(false);
    limpiarTodaLaCache();
    window.localStorage.clear();
    window.sessionStorage.clear();
    logout({
      logoutParams: {
        returnTo: window.location.origin,
      },
    });
  }, [logout]);

  const estaCargando = isAuthenticated && (!sincronizado || cargandoPerfil);

  return (
    <AuthContext.Provider
      value={{
        perfil,
        rol,
        cargandoPerfil: estaCargando,
        errorPerfil,
        recargarPerfil: sincronizarPerfil,
        cerrarSesion,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuthPerfil(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuthPerfil debe usarse dentro de <AuthProvider>.");
  }
  return ctx;
}
