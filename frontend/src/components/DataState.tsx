import type { ReactNode } from "react";

interface DataStateProps {
  loading: boolean;
  error: string | null;
  empty?: boolean;
  emptyMessage?: string;
  onRetry?: () => void;
  children: ReactNode;
}

/** Componente reutilizable de UX Jornada Completa: carga, error con reintento y estado vacío. */
export function DataState({
  loading,
  error,
  empty = false,
  emptyMessage = "No se encontraron registros con los filtros aplicados.",
  onRetry,
  children,
}: DataStateProps) {
  if (loading) {
    return (
      <div className="state-box" role="status" aria-live="polite">
        Cargando información...
      </div>
    );
  }

  if (error) {
    return (
      <div className="state-box state-box--error" role="alert">
        <p>{error}</p>
        {onRetry && (
          <button type="button" className="btn-primary" onClick={onRetry}>
            Reintentar
          </button>
        )}
      </div>
    );
  }

  if (empty) {
    return <div className="state-box">{emptyMessage}</div>;
  }

  return <>{children}</>;
}
