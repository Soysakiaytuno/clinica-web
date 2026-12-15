import { useCallback, useEffect, useState } from "react";
import { ApiRequestError, DJANGO_URL, FLASK_URL, useApiFetch } from "../api/httpClient";
import { DataState } from "../components/DataState";
import type {
  MuestraLabItem,
  PaginatedResponse,
  ResumenPacienteResponse,
} from "../types/api";

export function PacientePage() {
  const { apiFetch } = useApiFetch();

  const [resumen, setResumen] = useState<ResumenPacienteResponse | null>(null);
  const [muestras, setMuestras] = useState<MuestraLabItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const cargarPortal = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [resPaciente, resLab] = await Promise.all([
        apiFetch<ResumenPacienteResponse>(`${DJANGO_URL}/api/paciente/resumen`, {
          abortKey: "paciente-resumen",
        }),
        apiFetch<PaginatedResponse<MuestraLabItem>>(
          `${FLASK_URL}/api/laboratorio/muestras?page=1&page_size=10`,
          { abortKey: "paciente-lab" }
        ).catch(() => ({ items: [], page: 1, page_size: 10, total: 0 })),
      ]);
      setResumen(resPaciente);
      setMuestras(resLab.items);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(
        err instanceof ApiRequestError
          ? err.detalle
          : "No se pudo cargar tu resumen clínico."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    void cargarPortal();
  }, [cargarPortal]);

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Portal del Paciente</h1>
          <p className="muted">
            Consulta tus citas, recetas vigentes y resultados de laboratorio validados (RN-10).
          </p>
        </div>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={!resumen}
        onRetry={() => void cargarPortal()}
      >
        {resumen && (
          <>
            <section className="kpi-grid">
              <div className="kpi-card">
                <div className="kpi-card__label">Paciente</div>
                <div className="user-name">
                  {resumen.paciente.nombres} {resumen.paciente.apellidos}
                </div>
                <div className="muted">
                  CI: {resumen.paciente.documento_identidad || "Sin registrar"}
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Grupo sanguíneo / Alergias</div>
                <div className="user-name">{resumen.paciente.grupo_sanguineo || "N/D"}</div>
                <div className="muted">{resumen.paciente.alergias || "Ninguna"}</div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Total de citas</div>
                <div className="kpi-card__value">{resumen.total_citas}</div>
              </div>
              <div className="kpi-card">
                <div className="kpi-card__label">Total de recetas / órdenes</div>
                <div className="kpi-card__value">{resumen.total_ordenes}</div>
              </div>
            </section>

            <section className="card">
              <h2>Citas recientes</h2>
              {resumen.citas_recientes.length === 0 ? (
                <p className="muted">Aún no tienes citas registradas.</p>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Fecha</th>
                        <th>Tipo</th>
                        <th>Médico</th>
                        <th>Estado</th>
                        <th>Motivo</th>
                      </tr>
                    </thead>
                    <tbody>
                      {resumen.citas_recientes.map((c) => (
                        <tr key={c.id}>
                          <td>{new Date(c.fecha_hora_programada).toLocaleString("es-BO")}</td>
                          <td>{c.tipo}</td>
                          <td>{c.medico_nombre}</td>
                          <td>
                            <span className="status-pill">{c.estado}</span>
                          </td>
                          <td>{c.motivo_consulta}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            <section className="card">
              <h2>Resultados de laboratorio disponibles (RN-10)</h2>
              {muestras.length === 0 ? (
                <p className="muted">No tienes resultados validados disponibles por el momento.</p>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Fecha</th>
                        <th>Prueba</th>
                        <th>Estado</th>
                        <th>Resultado</th>
                      </tr>
                    </thead>
                    <tbody>
                      {muestras.map((m) => (
                        <tr key={m.id}>
                          <td>{new Date(m.recibida_en).toLocaleDateString("es-BO")}</td>
                          <td>{m.tipo_muestra}</td>
                          <td>
                            <span className="status-pill status-pill--ok">{m.estado}</span>
                          </td>
                          <td>{m.resultado}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </DataState>
    </div>
  );
}
