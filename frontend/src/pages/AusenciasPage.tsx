import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiRequestError, DJANGO_URL, useApiFetch } from "../api/httpClient";
import { usePersonalCatalogo } from "../api/useCatalogos";
import { useAuthPerfil } from "../auth/AuthContext";
import { DataState } from "../components/DataState";
import { Pagination } from "../components/Pagination";
import type { AusenciaItem, PaginatedResponse } from "../types/api";

export function AusenciasPage() {
  const { apiFetch } = useApiFetch();
  const { rol } = useAuthPerfil();
  const personal = usePersonalCatalogo();

  const [items, setItems] = useState<AusenciaItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [estadoFiltro, setEstadoFiltro] = useState("");
  const [suplentePorAusencia, setSuplentePorAusencia] = useState<Record<string, string>>({});

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [formOk, setFormOk] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const [fechaInicio, setFechaInicio] = useState("");
  const [fechaFin, setFechaFin] = useState("");
  const [motivo, setMotivo] = useState("");

  const pageSize = 20;

  const cargarAusencias = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (estadoFiltro) params.set("estado", estadoFiltro);

    try {
      const data = await apiFetch<PaginatedResponse<AusenciaItem>>(
        `${DJANGO_URL}/api/ausencias?${params.toString()}`,
        { abortKey: "ausencias-lista" }
      );
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(
        err instanceof ApiRequestError ? err.detalle : "No se pudieron cargar las ausencias."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch, estadoFiltro, page]);

  useEffect(() => {
    void cargarAusencias();
  }, [cargarAusencias]);

  async function solicitarAusencia(e: FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setFormError(null);
    setFormOk(null);
    try {
      await apiFetch<AusenciaItem>(`${DJANGO_URL}/api/ausencias`, {
        method: "POST",
        body: { fecha_inicio: fechaInicio, fecha_fin: fechaFin, motivo },
        invalidatePrefix: `${DJANGO_URL}/api/ausencias`,
      });
      setFormOk("Solicitud de ausencia registrada a tu nombre (RN-08).");
      setMotivo("");
      void cargarAusencias();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo registrar la ausencia."
      );
    } finally {
      setEnviando(false);
    }
  }

  async function resolverAusencia(id: string, nuevoEstado: "APROBADA" | "RECHAZADA") {
    const suplenteId = nuevoEstado === "APROBADA" ? suplentePorAusencia[id] || undefined : undefined;
    setFormError(null);
    setFormOk(null);
    try {
      await apiFetch(`${DJANGO_URL}/api/ausencias/${id}/resolver`, {
        method: "PATCH",
        body: { estado: nuevoEstado, suplente_id: suplenteId },
        invalidatePrefix: `${DJANGO_URL}/api/ausencias`,
      });
      setFormOk(`Ausencia marcada como ${nuevoEstado}.`);
      void cargarAusencias();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo resolver la solicitud."
      );
    }
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Ausencias y Suplencias</h1>
          <p className="muted">
            Aviso obligatorio con 7 a 14 días de anticipación y asignación de suplente (RN-08).
          </p>
        </div>
      </div>

      <form className="card" onSubmit={(e) => void solicitarAusencia(e)}>
        <strong>Solicitar ausencia (se registra automáticamente con tu perfil actual)</strong>
        <div className="form-grid">
          <div className="field">
            <label htmlFor="aus-inicio">Fecha inicio</label>
            <input
              id="aus-inicio"
              type="date"
              className="input"
              value={fechaInicio}
              onChange={(e) => setFechaInicio(e.target.value)}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="aus-fin">Fecha fin</label>
            <input
              id="aus-fin"
              type="date"
              className="input"
              value={fechaFin}
              onChange={(e) => setFechaFin(e.target.value)}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="aus-motivo">Motivo</label>
            <input
              id="aus-motivo"
              className="input"
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              required
            />
          </div>
        </div>
        <div style={{ marginTop: "0.75rem" }}>
          <button type="submit" className="btn-primary" disabled={enviando}>
            {enviando ? "Enviando..." : "Solicitar ausencia"}
          </button>
        </div>
      </form>

      {formError && (
        <div className="alert-error" role="alert">
          <span>{formError}</span>
        </div>
      )}
      {formOk && (
        <div className="alert-success" role="status">
          {formOk}
        </div>
      )}

      <div className="card filters-bar">
        <select
          className="select"
          aria-label="Filtrar por estado"
          value={estadoFiltro}
          onChange={(e) => {
            setPage(1);
            setEstadoFiltro(e.target.value);
          }}
        >
          <option value="">Todos los estados</option>
          <option value="PENDIENTE">PENDIENTE</option>
          <option value="APROBADA">APROBADA</option>
          <option value="RECHAZADA">RECHAZADA</option>
          <option value="CANCELADA">CANCELADA</option>
        </select>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={items.length === 0}
        onRetry={() => void cargarAusencias()}
      >
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Personal</th>
                <th>Desde</th>
                <th>Hasta</th>
                <th>Motivo</th>
                <th>Suplente</th>
                <th>Estado</th>
                {rol === "ADMIN" && <th>Acciones</th>}
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td>{a.personal_nombre}</td>
                  <td>{a.fecha_inicio}</td>
                  <td>{a.fecha_fin}</td>
                  <td>{a.motivo}</td>
                  <td>{a.suplente_nombre || "Sin asignar"}</td>
                  <td>
                    <span className="status-pill">{a.estado}</span>
                  </td>
                  {rol === "ADMIN" && (
                    <td>
                      {a.estado === "PENDIENTE" && (
                        <div className="actions-row">
                          <select
                            className="select"
                            aria-label={`Suplente para ${a.personal_nombre}`}
                            value={suplentePorAusencia[a.id] || ""}
                            onChange={(e) =>
                              setSuplentePorAusencia((prev) => ({
                                ...prev,
                                [a.id]: e.target.value,
                              }))
                            }
                          >
                            <option value="">Elegir suplente...</option>
                            {personal
                              .filter((p) => p.id !== a.personal_id)
                              .map((p) => (
                                <option key={p.id} value={p.id}>
                                  {p.nombre} ({p.area})
                                </option>
                              ))}
                          </select>
                          <button
                            type="button"
                            className="btn-primary btn-sm"
                            onClick={() => void resolverAusencia(a.id, "APROBADA")}
                          >
                            Aprobar
                          </button>
                          <button
                            type="button"
                            className="btn-secondary btn-sm"
                            onClick={() => void resolverAusencia(a.id, "RECHAZADA")}
                          >
                            Rechazar
                          </button>
                        </div>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination page={page} pageSize={pageSize} total={total} onPageChange={setPage} />
      </DataState>
    </div>
  );
}
