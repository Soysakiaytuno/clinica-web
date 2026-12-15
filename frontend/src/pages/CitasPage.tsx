import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiRequestError, DJANGO_URL, useApiFetch } from "../api/httpClient";
import { usePacientesCatalogo, usePersonalCatalogo } from "../api/useCatalogos";
import { DataState } from "../components/DataState";
import { Pagination } from "../components/Pagination";
import type { CitaItem, PaginatedResponse } from "../types/api";

export function CitasPage() {
  const { apiFetch } = useApiFetch();

  const [items, setItems] = useState<CitaItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [estadoFiltro, setEstadoFiltro] = useState("");
  const [tipoFiltro, setTipoFiltro] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [formOk, setFormOk] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  // Selectores legibles por nombre (cero UUIDs escritos a mano)
  const [buscarPaciente, setBuscarPaciente] = useState("");
  const pacientes = usePacientesCatalogo(buscarPaciente);
  const medicos = usePersonalCatalogo("MEDICO");

  const [pacienteId, setPacienteId] = useState("");
  const [medicoId, setMedicoId] = useState("");
  const [tipo, setTipo] = useState("NORMAL");
  const [consultaOrigenId, setConsultaOrigenId] = useState("");
  const [fechaHora, setFechaHora] = useState("");
  const [motivo, setMotivo] = useState("");

  const pageSize = 20;

  const cargarCitas = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (search.trim()) params.set("search", search.trim());
    if (estadoFiltro) params.set("estado", estadoFiltro);
    if (tipoFiltro) params.set("tipo", tipoFiltro);

    try {
      const data = await apiFetch<PaginatedResponse<CitaItem>>(
        `${DJANGO_URL}/api/citas?${params.toString()}`,
        { abortKey: "citas-lista" }
      );
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(err instanceof ApiRequestError ? err.detalle : "No se pudieron cargar las citas.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch, estadoFiltro, page, search, tipoFiltro]);

  useEffect(() => {
    void cargarCitas();
  }, [cargarCitas]);

  const consultasCompletadas = items.filter((c) => c.estado === "COMPLETADA");

  async function manejarCrear(e: FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setFormError(null);
    setFormOk(null);
    try {
      const url = tipo === "RECONSULTA" ? `${DJANGO_URL}/api/reconsultas` : `${DJANGO_URL}/api/citas`;
      const body =
        tipo === "RECONSULTA"
          ? {
              consulta_origen_id: consultaOrigenId,
              medico_id: medicoId,
              fecha_hora_programada: fechaHora,
              motivo_consulta: motivo,
            }
          : {
              paciente_id: pacienteId,
              medico_id: medicoId,
              tipo,
              fecha_hora_programada: fechaHora,
              motivo_consulta: motivo,
            };

      await apiFetch<CitaItem>(url, {
        method: "POST",
        body,
        invalidatePrefix: `${DJANGO_URL}/api/citas`,
      });
      setFormOk("Cita registrada correctamente.");
      setMotivo("");
      setConsultaOrigenId("");
      void cargarCitas();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError ? `${err.status} · ${err.detalle}` : "Error al crear la cita."
      );
    } finally {
      setEnviando(false);
    }
  }

  async function anularCita(id: string) {
    const motivoAnulacion = window.prompt("Motivo obligatorio de anulación (RN-05):");
    if (motivoAnulacion === null) return;
    setFormError(null);
    setFormOk(null);
    try {
      await apiFetch(`${DJANGO_URL}/api/citas/${id}/anular`, {
        method: "POST",
        body: { motivo: motivoAnulacion },
        invalidatePrefix: `${DJANGO_URL}/api/citas`,
      });
      setFormOk("Cita anulada con registro en auditoría (RN-05).");
      void cargarCitas();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError ? `${err.status} · ${err.detalle}` : "No se pudo anular."
      );
    }
  }

  async function reprogramarCita(id: string) {
    const nuevaFecha = window.prompt(
      "Nueva fecha y hora ISO (ej. 2026-12-20T10:00:00Z) para reprogramar (RN-06):"
    );
    if (!nuevaFecha) return;
    setFormError(null);
    setFormOk(null);
    try {
      await apiFetch(`${DJANGO_URL}/api/citas/${id}/reprogramar`, {
        method: "POST",
        body: { fecha_hora_programada: nuevaFecha, motivo: "Reprogramación desde panel médico" },
        invalidatePrefix: `${DJANGO_URL}/api/citas`,
      });
      setFormOk("Cita reprogramada enlazando consulta_origen (RN-06).");
      void cargarCitas();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo reprogramar."
      );
    }
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Consultas y Citas Médicas</h1>
          <p className="muted">
            Reconsultas 3–5 días (RN-02), integridad por autoría (RN-04), anulación auditable (RN-05) y reprogramación (RN-06).
          </p>
        </div>
      </div>

      <form className="card" onSubmit={(e) => void manejarCrear(e)}>
        <strong>Nueva cita / reconsulta</strong>
        <div className="form-grid">
          <div className="field">
            <label htmlFor="cita-tipo">Tipo</label>
            <select
              id="cita-tipo"
              className="select"
              value={tipo}
              onChange={(e) => setTipo(e.target.value)}
            >
              <option value="NORMAL">NORMAL</option>
              <option value="RECONSULTA">RECONSULTA (RN-02)</option>
              <option value="EMERGENCIA">EMERGENCIA</option>
            </select>
          </div>

          {tipo === "RECONSULTA" ? (
            <div className="field">
              <label htmlFor="cita-origen">Consulta de origen (completada)</label>
              <select
                id="cita-origen"
                className="select"
                value={consultaOrigenId}
                onChange={(e) => setConsultaOrigenId(e.target.value)}
                required
              >
                <option value="">Selecciona una consulta previa...</option>
                {consultasCompletadas.map((c) => (
                  <option key={c.id} value={c.id}>
                    {new Date(c.fecha_hora_programada).toLocaleDateString("es-BO")} · {c.paciente_nombre} · {c.diagnostico || c.motivo_consulta}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <>
              <div className="field">
                <label htmlFor="cita-buscar-pac">Filtrar paciente</label>
                <input
                  id="cita-buscar-pac"
                  className="input"
                  placeholder="Nombre o CI..."
                  value={buscarPaciente}
                  onChange={(e) => setBuscarPaciente(e.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="cita-paciente">Paciente</label>
                <select
                  id="cita-paciente"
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
            </>
          )}

          <div className="field">
            <label htmlFor="cita-medico">Médico</label>
            <select
              id="cita-medico"
              className="select"
              value={medicoId}
              onChange={(e) => setMedicoId(e.target.value)}
              required
            >
              <option value="">Selecciona un médico...</option>
              {medicos.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.nombre} — {m.especialidad || m.area}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor="cita-fecha">Fecha y hora</label>
            <input
              id="cita-fecha"
              type="datetime-local"
              className="input"
              value={fechaHora}
              onChange={(e) => setFechaHora(e.target.value)}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="cita-motivo">Motivo de consulta</label>
            <input
              id="cita-motivo"
              className="input"
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Ej. Control de seguimiento"
            />
          </div>
        </div>
        <div style={{ marginTop: "0.75rem" }}>
          <button type="submit" className="btn-primary" disabled={enviando}>
            {enviando ? "Guardando..." : "Registrar cita"}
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
        <input
          type="search"
          className="input"
          placeholder="Buscar por paciente, motivo o diagnóstico..."
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
        />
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
          <option value="PROGRAMADA">PROGRAMADA</option>
          <option value="EN_CURSO">EN_CURSO</option>
          <option value="COMPLETADA">COMPLETADA</option>
          <option value="NO_ASISTIO">NO_ASISTIO</option>
          <option value="REPROGRAMADA">REPROGRAMADA</option>
          <option value="CANCELADA">CANCELADA</option>
        </select>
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
          <option value="NORMAL">NORMAL</option>
          <option value="RECONSULTA">RECONSULTA</option>
          <option value="EMERGENCIA">EMERGENCIA</option>
        </select>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={items.length === 0}
        onRetry={() => void cargarCitas()}
      >
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Programada</th>
                <th>Paciente</th>
                <th>Médico</th>
                <th>Tipo</th>
                <th>Estado</th>
                <th>Motivo / Diagnóstico</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td>{new Date(c.fecha_hora_programada).toLocaleString("es-BO")}</td>
                  <td>{c.paciente_nombre}</td>
                  <td>{c.medico_nombre}</td>
                  <td>{c.tipo}</td>
                  <td>
                    <span className="status-pill">{c.estado}</span>
                  </td>
                  <td>{c.diagnostico || c.motivo_consulta}</td>
                  <td>
                    <div className="actions-row">
                      {c.estado === "COMPLETADA" && (
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => {
                            setTipo("RECONSULTA");
                            setConsultaOrigenId(c.id);
                            setMedicoId(c.medico_id);
                          }}
                        >
                          Reconsulta
                        </button>
                      )}
                      {(c.estado === "PROGRAMADA" || c.estado === "NO_ASISTIO") && (
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => void reprogramarCita(c.id)}
                        >
                          Reprogramar
                        </button>
                      )}
                      {c.estado === "PROGRAMADA" && (
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => void anularCita(c.id)}
                        >
                          Anular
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
