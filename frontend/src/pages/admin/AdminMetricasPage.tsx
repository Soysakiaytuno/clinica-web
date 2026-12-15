import type { MetricasAdminResponse } from "../../types/api";
import { useApiFetch, DJANGO_URL, ApiRequestError } from "../../api/httpClient";
import { DataState } from "../../components/DataState"
import { useCallback, useEffect, useState } from "react";
/**
 * PRÁCTICA MANUAL (Bloque B1):
 * Conecta esta vista al endpoint real `GET ${DJANGO_URL}/api/admin/metricas` usando:
 * - `useApiFetch()` y `DJANGO_URL` desde `../../api/httpClient`
 * - `<DataState loading={loading} error={error} onRetry={cargarMetricas}>`
 * - Estado `metricas` tipado con `MetricasAdminResponse | null`
 *
 * Muestra:
 * 1. Una grilla `.kpi-grid` de tarjetas `.kpi-card` con los 7 valores de `metricas.totales`
 *    (usuarios, pacientes, personal, citas_consultas, recetas_ordenes, auditoria_eventos, ausencias_pendientes).
 * 2. Dos tablas simples con `Object.entries(metricas.citas_por_estado)` y `Object.entries(metricas.ordenes_por_tipo)`.
 */
export function AdminMetricasPage() {
  const { apiFetch } = useApiFetch();

  const [metricas, setMetricas] = useState<MetricasAdminResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const cargarMetricas = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await apiFetch<MetricasAdminResponse>(
        `${DJANGO_URL}/api/admin/metricas`,
        { abortKey: "admin-metricas", useCache: true }
      );
      setMetricas(response);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(
        err instanceof ApiRequestError
          ? err.detalle
          : "Error desconocido al cargar métricas."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    void cargarMetricas();
  }, [cargarMetricas]);

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Admin · Métricas Operativas</h1>
          <p className="muted">Indicadores agregados sobre la base de datos clínica.</p>
        </div>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={!metricas}
        onRetry={() => void cargarMetricas()}
      >
        {metricas && (
          <>
            <section className="kpi-grid">
              <div className="kpi-card">
                <div className="kpi-card__label">Citas y Consultas</div>
                <div className="kpi-card__value">
                  {metricas.totales.citas_consultas.toLocaleString("es-BO")}
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Usuarios</div>
                <div className="kpi-card__value">
                  {metricas.totales.usuarios.toLocaleString("es-BO")}
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Pacientes</div>
                <div className="kpi-card__value">
                  {metricas.totales.pacientes.toLocaleString("es-BO")}
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Personal</div>
                <div className="kpi-card__value">
                  {metricas.totales.personal.toLocaleString("es-BO")}
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Recetas Ordenes</div>
                <div className="kpi-card__value">
                  {metricas.totales.recetas_ordenes.toLocaleString("es-BO")}
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Auditoria eventos</div>
                <div className="kpi-card__value">
                  {metricas.totales.auditoria_eventos.toLocaleString("es-BO")}
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Ausencias pendientes</div>
                <div className="kpi-card__value">
                  {metricas.totales.ausencias_pendientes.toLocaleString("es-BO")}
                </div>
              </div>
            </section>

            {/* Agrega aquí las 2 tablas usando Object.entries(metricas.citas_por_estado)
                y Object.entries(metricas.ordenes_por_tipo) */}
          </>
        )}
      </DataState>
    </div>
  );
}