import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiRequestError, DJANGO_URL, FLASK_URL, useApiFetch } from "../api/httpClient";
import { useAuthPerfil } from "../auth/AuthContext";
import { DataState } from "../components/DataState";
import { Pagination } from "../components/Pagination";
import type { MuestraLabItem, OrdenItem, PaginatedResponse } from "../types/api";

export function LaboratorioPage() {
  const { apiFetch } = useApiFetch();
  const { rol, perfil } = useAuthPerfil();

  const [muestras, setMuestras] = useState<MuestraLabItem[]>([]);
  const [ordenesLab, setOrdenesLab] = useState<OrdenItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [estadoFiltro, setEstadoFiltro] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [formOk, setFormOk] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const [ordenId, setOrdenId] = useState("");
  const [pacienteId, setPacienteId] = useState("");
  const [tipoMuestra, setTipoMuestra] = useState("");
  const [ordenFirmada, setOrdenFirmada] = useState(true);
  const [condicionesCumplidas, setCondicionesCumplidas] = useState(true);
  const [esEmergencia, setEsEmergencia] = useState(false);
  const [esSensible, setEsSensible] = useState(false);

  const pageSize = 20;

  useEffect(() => {
    if (rol !== "LABORATORIO") return;
    void apiFetch<PaginatedResponse<OrdenItem>>(
      `${DJANGO_URL}/api/ordenes?tipo=LABORATORIO&page=1&page_size=30`,
      { abortKey: "lab-ordenes-select", useCache: true }
    )
      .then((res) => setOrdenesLab(res.items))
      .catch(() => {});
  }, [apiFetch, rol]);

  const cargarMuestras = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (search.trim()) params.set("search", search.trim());
    if (estadoFiltro) params.set("estado", estadoFiltro);

    try {
      const data = await apiFetch<PaginatedResponse<MuestraLabItem>>(
        `${FLASK_URL}/api/laboratorio/muestras?${params.toString()}`,
        { abortKey: "lab-muestras" }
      );
      setMuestras(data.items);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(err instanceof ApiRequestError ? err.detalle : "No se pudieron cargar las muestras.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch, estadoFiltro, page, search]);

  useEffect(() => {
    void cargarMuestras();
  }, [cargarMuestras]);

  async function recepcionar(e: FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setFormError(null);
    setFormOk(null);
    try {
      await apiFetch<MuestraLabItem>(`${FLASK_URL}/api/laboratorio/muestras`, {
        method: "POST",
        body: {
          orden_id: ordenId,
          paciente_id: pacienteId || null,
          tipo_muestra: tipoMuestra,
          orden_firmada: ordenFirmada,
          condiciones_cumplidas: condicionesCumplidas,
          es_emergencia: esEmergencia,
          es_prueba_sensible: esSensible,
        },
        invalidatePrefix: `${FLASK_URL}/api/laboratorio/muestras`,
      });
      setFormOk("Muestra recepcionada correctamente.");
      setTipoMuestra("");
      void cargarMuestras();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo recepcionar la muestra."
      );
    } finally {
      setEnviando(false);
    }
  }

  async function avanzarEstado(m: MuestraLabItem, nuevoEstado: string) {
    setFormError(null);
    setFormOk(null);
    let resultado: string | undefined;
    if (nuevoEstado === "PEND_CONFIRMACION" || nuevoEstado === "VALIDADA") {
      const texto = window.prompt("Resultado clínico (opcional):", m.resultado || "");
      if (texto === null) return;
      resultado = texto;
    }

    try {
      await apiFetch<MuestraLabItem>(`${FLASK_URL}/api/laboratorio/muestras/${m.id}`, {
        method: "PATCH",
        body: {
          estado: nuevoEstado,
          resultado,
          confirmado_por_medico_id:
            nuevoEstado === "VALIDADA" && rol === "MEDICO" ? perfil?.id : undefined,
        },
        invalidatePrefix: `${FLASK_URL}/api/laboratorio/muestras`,
      });
      setFormOk(`Muestra actualizada a ${nuevoEstado}.`);
      void cargarMuestras();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo cambiar el estado."
      );
    }
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Laboratorio Clínico</h1>
          <p className="muted">
            Ventana matutina hasta las 12:00 con excepción de emergencia (RN-03), orden firmada (RN-09) y confirmación médica en pruebas sensibles (RN-10).
          </p>
        </div>
      </div>

      {rol === "LABORATORIO" && (
        <form className="card" onSubmit={(e) => void recepcionar(e)}>
          <strong>Recepcionar nueva muestra</strong>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="lab-orden">Orden médica de laboratorio</label>
              <select
                id="lab-orden"
                className="select"
                value={ordenId}
                onChange={(e) => {
                  const id = e.target.value;
                  setOrdenId(id);
                  const ord = ordenesLab.find((o) => o.id === id);
                  if (ord) {
                    setPacienteId(ord.paciente_id);
                    setOrdenFirmada(ord.firmada);
                    if (!tipoMuestra) setTipoMuestra(ord.descripcion);
                  }
                }}
                required
              >
                <option value="">Selecciona una orden médica...</option>
                {ordenesLab.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.paciente_nombre} · {o.descripcion} ({o.firmada ? "Firmada" : "Sin firma"})
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="lab-tipo">Tipo de prueba / muestra</label>
              <input
                id="lab-tipo"
                className="input"
                value={tipoMuestra}
                onChange={(e) => setTipoMuestra(e.target.value)}
                placeholder="Ej. Hemograma completo / VIH 1/2"
                required
              />
            </div>
            <label className="field-check">
              <input
                type="checkbox"
                checked={ordenFirmada}
                onChange={(e) => setOrdenFirmada(e.target.checked)}
              />
              Orden firmada (RN-09)
            </label>
            <label className="field-check">
              <input
                type="checkbox"
                checked={condicionesCumplidas}
                onChange={(e) => setCondicionesCumplidas(e.target.checked)}
              />
              Condiciones / ayuno cumplidos (RN-03)
            </label>
            <label className="field-check">
              <input
                type="checkbox"
                checked={esEmergencia}
                onChange={(e) => setEsEmergencia(e.target.checked)}
              />
              Es emergencia (RN-03)
            </label>
            <label className="field-check">
              <input
                type="checkbox"
                checked={esSensible}
                onChange={(e) => setEsSensible(e.target.checked)}
              />
              Prueba sensible VIH/VDRL (RN-10)
            </label>
          </div>
          <div style={{ marginTop: "0.75rem" }}>
            <button type="submit" className="btn-primary" disabled={enviando}>
              {enviando ? "Recepcionando..." : "Recepcionar muestra"}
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
          placeholder="Buscar por tipo de muestra..."
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
        />
        <select
          className="select"
          aria-label="Filtrar muestras por estado"
          value={estadoFiltro}
          onChange={(e) => {
            setPage(1);
            setEstadoFiltro(e.target.value);
          }}
        >
          <option value="">Todos los estados</option>
          <option value="TOMADA">TOMADA</option>
          <option value="EN_PROCESO">EN_PROCESO</option>
          <option value="PEND_CONFIRMACION">PEND_CONFIRMACION</option>
          <option value="VALIDADA">VALIDADA</option>
          <option value="RECHAZADA">RECHAZADA</option>
        </select>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={muestras.length === 0}
        onRetry={() => void cargarMuestras()}
      >
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Recepción</th>
                <th>Prueba</th>
                <th>Flags</th>
                <th>Estado</th>
                <th>Resultado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {muestras.map((m) => (
                <tr key={m.id}>
                  <td>{new Date(m.recibida_en).toLocaleString("es-BO")}</td>
                  <td>{m.tipo_muestra}</td>
                  <td>
                    {m.es_emergencia ? "Emergencia" : "Rutina"}
                    {m.es_prueba_sensible ? " · Sensible (RN-10)" : ""}
                  </td>
                  <td>
                    <span className="status-pill">{m.estado}</span>
                  </td>
                  <td>{m.resultado || "Pendiente"}</td>
                  <td>
                    <div className="actions-row">
                      {m.estado === "TOMADA" && (
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => void avanzarEstado(m, "EN_PROCESO")}
                        >
                          En proceso
                        </button>
                      )}
                      {m.estado === "EN_PROCESO" && (
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => void avanzarEstado(m, "PEND_CONFIRMACION")}
                        >
                          A confirmación
                        </button>
                      )}
                      {m.estado === "PEND_CONFIRMACION" && (
                        <button
                          type="button"
                          className="btn-primary btn-sm"
                          onClick={() => void avanzarEstado(m, "VALIDADA")}
                        >
                          Validar
                        </button>
                      )}
                    </div>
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
