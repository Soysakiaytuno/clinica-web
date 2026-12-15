import { useAuth0 } from "@auth0/auth0-react";
import { useState } from "react";
import { Navigate } from "react-router-dom";

export function LoginPage() {
  const { isAuthenticated, isLoading, error, loginWithRedirect } = useAuth0();
  const [errorLocal, setErrorLocal] = useState<string | null>(null);

  if (isLoading) {
    return <div className="center-screen">Verificando sesión...</div>;
  }

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  async function manejarLogin() {
    setErrorLocal(null);
    try {
      await loginWithRedirect();
    } catch (err) {
      setErrorLocal(err instanceof Error ? err.message : "No se pudo redirigir a Auth0.");
    }
  }

  const mensajeError = errorLocal || error?.message || null;

  return (
    <div className="center-screen">
      <section className="card login-card">
        <h1>Clínica Ordoñez</h1>
        <p className="muted">
          Accede con tu cuenta institucional, Google o GitHub mediante Auth0.
        </p>
        {mensajeError && (
          <div className="alert-error" role="alert">
            <span>{mensajeError}</span>
          </div>
        )}
        <button
          type="button"
          className="btn-primary btn-block"
          onClick={() => void manejarLogin()}
        >
          Iniciar sesión con Auth0
        </button>
      </section>
    </div>
  );
}
