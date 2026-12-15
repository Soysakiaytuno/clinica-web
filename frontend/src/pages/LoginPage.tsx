import { useAuth0 } from "@auth0/auth0-react";
import { Navigate } from "react-router-dom";

export function LoginPage() {
  const { isAuthenticated, isLoading, loginWithRedirect } = useAuth0();

  if (isLoading) {
    return <div className="center-screen">Verificando sesión...</div>;
  }

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return (
    <div className="center-screen">
      <section className="card login-card">
        <h1>Clínica Ordoñez</h1>
        <p className="muted">
          Accede con tu cuenta institucional, Google o GitHub mediante Auth0.
        </p>
        <button
          type="button"
          className="btn-primary btn-block"
          onClick={() => void loginWithRedirect()}
        >
          Iniciar sesión con Auth0
        </button>
      </section>
    </div>
  );
}
