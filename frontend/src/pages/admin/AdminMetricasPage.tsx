import type { MetricasAdminResponse } from "../../types/api";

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
  const _ejemploTipo: MetricasAdminResponse | null = null;
  void _ejemploTipo;

  return (
    <section className="card">
      <h1>Admin · Métricas Operativas</h1>
      <p className="muted">
        Práctica pendiente: conecta esta vista a GET /api/admin/metricas con useApiFetch() y
        DataState para visualizar los totales reales sobre los 600,000 registros.
      </p>
    </section>
  );
}
