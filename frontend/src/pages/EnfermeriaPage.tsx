import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiRequestError, DJANGO_URL, FLASK_URL, useApiFetch } from "../api/httpClient";
import { usePacientesCatalogo } from "../api/useCatalogos";
import { useAuthPerfil } from "../auth/AuthContext";
import { DataState } from "../components/DataState";
import { Pagination } from "../components/Pagination";
import type { OrdenItem, PaginatedResponse, ProcedimientoEnfermeriaItem } from "../types/api";

export function EnfermeriaPage() {
  const { apiFetch } = useApiFetch();
  const { rol } = useAuthPerfil();

  const [buscarPaciente, setBuscarPaciente] = useState("");
  const pacientes = usePacientesCatalogo(buscarPaciente);
  const [ordenesEnf, setOrdenesEnf] = useState<OrdenItem[]>([]);

  const [items, setItems] = useState<ProcedimientoEnfermeriaItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [prioridadFiltro, setPrioridadFiltro] = useState("");
  const [estadoFiltro, setEstadoFiltro] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [formOk, setFormOk] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const [pacienteId, setPacienteId] = useState("");
  const [tipoProcedimiento, setTipoProcedimiento] = useState("Triaje y toma de signos vitales");
  const [prioridadTriaje, setPrioridadTriaje] = useState("VERDE");
  const [requiereMedicacion, setRequiereMedicacion] = useState(false);
  const [ordenId, setOrdenId] = useState("");
  const [ordenFirmada, setOrdenFirmada] = useState(false);
  const [pa, setPa] = useState("120/80");
  const [fc, setFc] = useState("74");
  const [temp, setTemp] = useState("36.6");
  const [observaciones, setObservaciones] = useState("");

  const pageSize = 20;

  useEffect(() => {
    if (rol !== "ENFERMERIA") return;
    void apiFetch<PaginatedResponse<OrdenItem>>(
      `${DJANGO_URL}/api/ordenes?tipo=ENFERMERIA&page=1&page_size=30`,
      { abortKey: "enf-ordenes-select", useCache: true }
    )
      .then((res) => setOrdenesEnf(res.items))
      .catch(() => {});
  }, [apiFetch, rol]);

  const cargarProcedimientos = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (search.trim()) params.set("search", search.trim());
    if (prioridadFiltro) params.set("prioridad_triaje", prioridadFiltro);
    if (estadoFiltro) params.set("estado", estadoFiltro);

    try {
      const data = await apiFetch<PaginatedResponse<ProcedimientoEnfermeriaItem>>(
        `${FLASK_URL}/api/enfermeria/procedimientos?${params.toString()}`,
        { abortKey: "enfermeria-procs" }
      );
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(
        err instanceof ApiRequestError
          ? err.detalle
          : "No se pudieron cargar los procedimientos."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch, estadoFiltro, page, prioridadFiltro, search]);

  useEffect(() => {
    void cargarProcedimientos();
  }, [cargarProcedimientos]);

  async function registrar(e: FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setFormError(null);
    setFormOk(null);
    try {
      await apiFetch<ProcedimientoEnfermeriaItem>(
        `${FLASK_URL}/api/enfermeria/procedimientos`,
        {
          method: "POST",
          body: {
            paciente_id: pacienteId,
            tipo_procedimiento: tipoProcedimiento,
            prioridad_triaje: prioridadTriaje,
            requiere_medicacion: requiereMedicacion,
            orden_id: ordenId || null,
            orden_firmada: ordenFirmada,
            signos_vitales_json: { pa, fc: Number(fc), temp: Number(temp) },
            observaciones,
          },
          invalidatePrefix: `${FLASK_URL}/api/enfermeria/procedimientos`,
        }
      );
      setFormOk("Registro de enfermería asentado correctamente.");
      setObservaciones("");
      void cargarProcedimientos();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo registrar el procedimiento."
      );
    } finally {
      setEnviando(false);
    }
  }

  async function anular(id: string) {
    const motivo = window.prompt("Motivo obligatorio de anulación (RN-05, sin borrado físico):");
    if (motivo === null) return;
    setFormError(null);
    setFormOk(null);
    try {
      await apiFetch(`${FLASK_URL}/api/enfermeria/procedimientos/${id}/anular`, {
        method: "PATCH",
        body: { motivo },
        invalidatePrefix: `${FLASK_URL}/api/enfermeria/procedimientos`,
      });
      setFormOk("Procedimiento anulado lógicamente con trazabilidad (RN-05).");
      void cargarProcedimientos();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo anular el registro."
      );
    }
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Enfermería y Triaje</h1>
          <p className="muted">
            Signos vitales por prioridad, bloqueo sin orden médica firmada en medicación (RN-09) y anulación sin borrado físico (RN-05).
          </p>
        </div>
      </div>

      {rol === "ENFERMERIA" && (
        <form className="card" onSubmit={(e) => void registrar(e)}>
          <strong>Registrar triaje o procedimiento</strong>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="enf-buscar-pac">Filtrar paciente</label>
              <input
                id="enf-buscar-pac"
                className="input"
                placeholder="Nombre o CI..."
                value={buscarPaciente}
                onChange={(e) => setBuscarPaciente(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="enf-pac">Paciente</label>
              <select
                id="enf-pac"
                className="select"
                value={pacienteId}
                onChange={(e) => setPacienteId(e.target.value)}
                required
              >
                <option value="">Selecciona un paciente...</option>
                {pacientes.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.nombre} (CI: {p.documento_identidad})
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="enf-tipo">Tipo de procedimiento</label>
              <input
                id="enf-tipo"
                className="input"
                value={tipoProcedimiento}
                onChange={(e) => setTipoProcedimiento(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="enf-prio">Prioridad de triaje</label>
              <select
                id="enf-prio"
                className="select"
                value={prioridadTriaje}
                onChange={(e) => setPrioridadTriaje(e.target.value)}
              >
                <option value="VERDE">VERDE</option>
                <option value="AMARILLO">AMARILLO</option>
                <option value="NARANJA">NARANJA</option>
                <option value="ROJO">ROJO</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="enf-pa">Presión arterial</label>
              <input id="enf-pa" className="input" value={pa} onChange={(e) => setPa(e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="enf-fc">Frecuencia cardíaca</label>
              <input
                id="enf-fc"
                type="number"
                className="input"
                value={fc}
                onChange={(e) => setFc(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="enf-temp">Temperatura (°C)</label>
              <input
                id="enf-temp"
                type="number"
                step="0.1"
                className="input"
                value={temp}
                onChange={(e) => setTemp(e.target.value)}
              />
            </div>
            <label className="field-check">
              <input
                type="checkbox"
                checked={requiereMedicacion}
                onChange={(e) => setRequiereMedicacion(e.target.checked)}
              />
              Requiere medicación (exige orden RN-09)
            </label>
            {requiereMedicacion && (
              <>
                <div className="field">
                  <label htmlFor="enf-ord">Orden médica de enfermería</label>
                  <select
                    id="enf-ord"
                    className="select"
                    value={ordenId}
                    onChange={(e) => {
                      const id = e.target.value;
                      setOrdenId(id);
                      const ord = ordenesEnf.find((o) => o.id === id);
                      if (ord) {
                        setOrdenFirmada(ord.firmada);
                        if (!pacienteId) setPacienteId(ord.paciente_id);
                      }
                    }}
                  >
                    <option value="">Selecciona una orden médica...</option>
                    {ordenesEnf.map((o) => (
                      <option key={o.id} value={o.id}>
                        {o.paciente_nombre} · {o.descripcion} ({o.firmada ? "Firmada" : "Sin firma"})
                      </option>
                    ))}
                  </select>
                </div>
                <label className="field-check">
                  <input
                    type="checkbox"
                    checked={ordenFirmada}
                    onChange={(e) => setOrdenFirmada(e.target.checked)}
                  />
                  Orden firmada por médico (RN-09)
                </label>
              </>
            )}
            <div className="field">
              <label htmlFor="enf-obs">Observaciones</label>
              <input
                id="enf-obs"
                className="input"
                value={observaciones}
                onChange={(e) => setObservaciones(e.target.value)}
              />
            </div>
          </div>
          <div style={{ marginTop: "0.75rem" }}>
            <button type="submit" className="btn-primary" disabled={enviando}>
              {enviando ? "Registrando..." : "Guardar registro"}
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
          placeholder="Buscar por procedimiento..."
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
        />
        <select
          className="select"
          aria-label="Filtrar por prioridad"
          value={prioridadFiltro}
          onChange={(e) => {
            setPage(1);
            setPrioridadFiltro(e.target.value);
          }}
        >
          <option value="">Todas las prioridades</option>
          <option value="VERDE">VERDE</option>
          <option value="AMARILLO">AMARILLO</option>
          <option value="NARANJA">NARANJA</option>
          <option value="ROJO">ROJO</option>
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
          <option value="REGISTRADO">REGISTRADO</option>
          <option value="ANULADO">ANULADO</option>
        </select>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={items.length === 0}
        onRetry={() => void cargarProcedimientos()}
      >
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Procedimiento</th>
                <th>Triaje</th>
                <th>Signos vitales</th>
                <th>Estado</th>
                <th>Observaciones</th>
                {(rol === "ENFERMERIA" || rol === "ADMIN") && <th>Acciones</th>}
              </tr>
            </thead>
            <tbody>
              {items.map((p) => (
                <tr key={p.id}>
                  <td>{new Date(p.realizado_en).toLocaleString("es-BO")}</td>
                  <td>{p.tipo_procedimiento}</td>
                  <td>
                    <span className="status-pill">{p.prioridad_triaje || "N/D"}</span>
                  </td>
                  <td>{p.signos_vitales_json ? JSON.stringify(p.signos_vitales_json) : "-"}</td>
                  <td>
                    <span
                      className={`status-pill ${
                        p.estado === "REGISTRADO" ? "status-pill--ok" : "status-pill--danger"
                      }`}
                    >
                      {p.estado}
                    </span>
                  </td>
                  <td>{p.observaciones}</td>
                  {(rol === "ENFERMERIA" || rol === "ADMIN") && (
                    <td>
                      {p.estado === "REGISTRADO" && (
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => void anular(p.id)}
                        >
                          Anular (RN-05)
                        </button>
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
