import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiRequestError, DJANGO_URL, useApiFetch } from "../api/httpClient";
import { useAuthPerfil } from "../auth/AuthContext";
import { DataState } from "../components/DataState";
import { Pagination } from "../components/Pagination";
import type { CitaItem, OrdenItem, PaginatedResponse } from "../types/api";

export function OrdenesPage() {
  const { apiFetch } = useApiFetch();
  const { rol } = useAuthPerfil();

  const [items, setItems] = useState<OrdenItem[]>([]);
  const [citasDisponibles, setCitasDisponibles] = useState<CitaItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [tipoFiltro, setTipoFiltro] = useState("");
  const [estadoFiltro, setEstadoFiltro] = useState("");
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [formOk, setFormOk] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const [consultaId, setConsultaId] = useState("");
  const [pacienteId, setPacienteId] = useState("");
  const [tipo, setTipo] = useState("RECETA");
  const [esControlado, setEsControlado] = useState(false);
  const [firmada, setFirmada] = useState(true);
  const [descripcion, setDescripcion] = useState("");
  const [indicaciones, setIndicaciones] = useState("");

  const pageSize = 20;

  useEffect(() => {
    if (rol !== "MEDICO" && rol !== "ADMIN") return;
    void apiFetch<PaginatedResponse<CitaItem>>(`${DJANGO_URL}/api/citas?page=1&page_size=30`, {
      abortKey: "ordenes-citas-select",
      useCache: true,
    })
      .then((res) => setCitasDisponibles(res.items))
      .catch(() => {});
  }, [apiFetch, rol]);

  const cargarOrdenes = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (tipoFiltro) params.set("tipo", tipoFiltro);
    if (estadoFiltro) params.set("estado", estadoFiltro);
    if (search.trim()) params.set("search", search.trim());

    try {
      const data = await apiFetch<PaginatedResponse<OrdenItem>>(
        `${DJANGO_URL}/api/ordenes?${params.toString()}`,
        { abortKey: "ordenes-lista" }
      );
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(err instanceof ApiRequestError ? err.detalle : "No se pudieron cargar las órdenes.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch, estadoFiltro, page, search, tipoFiltro]);

  useEffect(() => {
    void cargarOrdenes();
  }, [cargarOrdenes]);

  async function emitirOrden(e: FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setFormError(null);
    setFormOk(null);
    try {
      await apiFetch<OrdenItem>(`${DJANGO_URL}/api/ordenes`, {
        method: "POST",
        body: {
          consulta_id: consultaId,
          paciente_id: pacienteId,
          tipo,
          es_controlado: esControlado,
          firmada,
          descripcion,
          indicaciones,
        },
        invalidatePrefix: `${DJANGO_URL}/api/ordenes`,
      });
      setFormOk("Receta / orden emitida correctamente.");
      setDescripcion("");
      setIndicaciones("");
      void cargarOrdenes();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError ? `${err.status} · ${err.detalle}` : "Error al emitir orden."
      );
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Recetas y Órdenes Clínicas</h1>
          <p className="muted">
            Emisión y seguimiento de recetas controladas (RN-01) y órdenes firmadas de laboratorio o enfermería (RN-09).
          </p>
        </div>
      </div>

      {(rol === "MEDICO" || rol === "ADMIN") && (
        <form className="card" onSubmit={(e) => void emitirOrden(e)}>
          <strong>Emitir receta u orden</strong>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="ord-consulta">Consulta / Paciente</label>
              <select
                id="ord-consulta"
                className="select"
                value={consultaId}
                onChange={(e) => {
                  const id = e.target.value;
                  setConsultaId(id);
                  const cita = citasDisponibles.find((c) => c.id === id);
                  if (cita) setPacienteId(cita.paciente_id);
                }}
                required
              >
                <option value="">Selecciona una consulta...</option>
                {citasDisponibles.map((c) => (
                  <option key={c.id} value={c.id}>
                    {new Date(c.fecha_hora_programada).toLocaleDateString("es-BO")} · {c.paciente_nombre} ({c.medico_nombre})
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="ord-tipo">Tipo</label>
              <select
                id="ord-tipo"
                className="select"
                value={tipo}
                onChange={(e) => setTipo(e.target.value)}
              >
                <option value="RECETA">RECETA</option>
                <option value="LABORATORIO">LABORATORIO</option>
                <option value="ENFERMERIA">ENFERMERIA</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="ord-desc">Descripción</label>
              <input
                id="ord-desc"
                className="input"
                value={descripcion}
                onChange={(e) => setDescripcion(e.target.value)}
                placeholder="Ej. Amoxicilina 500 mg / Hemograma completo"
                required
              />
            </div>
            <div className="field">
              <label htmlFor="ord-ind">Indicaciones</label>
              <input
                id="ord-ind"
                className="input"
                value={indicaciones}
                onChange={(e) => setIndicaciones(e.target.value)}
              />
            </div>
            <label className="field-check">
              <input
                type="checkbox"
                checked={esControlado}
                onChange={(e) => setEsControlado(e.target.checked)}
              />
              Medicamento controlado (RN-01)
            </label>
            <label className="field-check">
              <input
                type="checkbox"
                checked={firmada}
                onChange={(e) => setFirmada(e.target.checked)}
              />
              Firmada por médico (RN-09)
            </label>
          </div>
          <div style={{ marginTop: "0.75rem" }}>
            <button type="submit" className="btn-primary" disabled={enviando}>
              {enviando ? "Emitiendo..." : "Emitir orden"}
            </button>
          </div>
        </form>
      )}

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
        <input
          type="search"
          className="input"
          placeholder="Buscar por descripción o indicaciones..."
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
        />
        <select
          className="select"
          aria-label="Filtrar por tipo"
          value={tipoFiltro}
          onChange={(e) => {
            setPage(1);
            setTipoFiltro(e.target.value);
          }}
        >
          <option value="">Todos los tipos</option>
          <option value="RECETA">RECETA</option>
          <option value="LABORATORIO">LABORATORIO</option>
          <option value="ENFERMERIA">ENFERMERIA</option>
        </select>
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
          <option value="EMITIDA">EMITIDA</option>
          <option value="PARCIAL">PARCIAL</option>
          <option value="COMPLETADA">COMPLETADA</option>
          <option value="ANULADA">ANULADA</option>
          <option value="VENCIDA">VENCIDA</option>
        </select>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={items.length === 0}
        onRetry={() => void cargarOrdenes()}
      >
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Emisión</th>
                <th>Tipo</th>
                <th>Paciente</th>
                <th>Médico</th>
                <th>Descripción</th>
                <th>Controlado / Firma</th>
                <th>Estado</th>
              </tr>
            </thead>
            <tbody>
              {items.map((o) => (
                <tr key={o.id}>
                  <td>{new Date(o.fecha_emision).toLocaleDateString("es-BO")}</td>
                  <td>{o.tipo}</td>
                  <td>{o.paciente_nombre}</td>
                  <td>{o.medico_nombre}</td>
                  <td>{o.descripcion}</td>
                  <td>
                    {o.es_controlado ? "Controlado" : "Estándar"} · {o.firmada ? "Firmada" : "Sin firma"}
                  </td>
                  <td>
                    <span className="status-pill">{o.estado}</span>
                  </td>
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
