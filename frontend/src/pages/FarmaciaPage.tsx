import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiRequestError, DJANGO_URL, FLASK_URL, useApiFetch } from "../api/httpClient";
import { useAuthPerfil } from "../auth/AuthContext";
import { DataState } from "../components/DataState";
import { Pagination } from "../components/Pagination";
import type {
  DispensacionItem,
  LoteFarmaciaItem,
  OrdenItem,
  PaginatedResponse,
} from "../types/api";

export function FarmaciaPage() {
  const { apiFetch } = useApiFetch();
  const { rol } = useAuthPerfil();

  const [lotes, setLotes] = useState<LoteFarmaciaItem[]>([]);
  const [recetas, setRecetas] = useState<OrdenItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [estadoFiltro, setEstadoFiltro] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [formOk, setFormOk] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const [loteId, setLoteId] = useState("");
  const [ordenId, setOrdenId] = useState("");
  const [cantidadSolicitada, setCantidadSolicitada] = useState("1");
  const [cantidadEntregada, setCantidadEntregada] = useState("1");
  const [esControlado, setEsControlado] = useState(false);
  const [fechaEmisionReceta, setFechaEmisionReceta] = useState("");
  const [observaciones, setObservaciones] = useState("");

  const pageSize = 20;

  useEffect(() => {
    if (rol !== "FARMACIA") return;
    void apiFetch<PaginatedResponse<OrdenItem>>(
      `${DJANGO_URL}/api/ordenes?tipo=RECETA&page=1&page_size=30`,
      { abortKey: "farmacia-recetas-select", useCache: true }
    )
      .then((res) => setRecetas(res.items))
      .catch(() => {});
  }, [apiFetch, rol]);

  const cargarLotes = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (search.trim()) params.set("search", search.trim());
    if (estadoFiltro) params.set("estado", estadoFiltro);

    try {
      const data = await apiFetch<PaginatedResponse<LoteFarmaciaItem>>(
        `${FLASK_URL}/api/farmacia/lotes?${params.toString()}`,
        { abortKey: "farmacia-lotes" }
      );
      setLotes(data.items);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(err instanceof ApiRequestError ? err.detalle : "No se pudieron cargar los lotes.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch, estadoFiltro, page, search]);

  useEffect(() => {
    void cargarLotes();
  }, [cargarLotes]);

  async function evaluarVencimientos() {
    setFormError(null);
    setFormOk(null);
    try {
      const res = await apiFetch<{
        VIGENTE: number;
        PROXIMO_VENCER: number;
        VENCIDO: number;
        actualizados: number;
      }>(`${FLASK_URL}/api/farmacia/lotes/evaluar-vencimiento`, {
        method: "POST",
        invalidatePrefix: `${FLASK_URL}/api/farmacia/lotes`,
      });
      setFormOk(
        `Evaluación trimestral (RN-07): ${res.VIGENTE} vigentes, ${res.PROXIMO_VENCER} próximos a vencer, ${res.VENCIDO} vencidos (${res.actualizados} actualizados).`
      );
      void cargarLotes();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo evaluar los lotes."
      );
    }
  }

  async function registrarDispensacion(e: FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setFormError(null);
    setFormOk(null);
    try {
      const disp = await apiFetch<DispensacionItem>(`${FLASK_URL}/api/farmacia/dispensaciones`, {
        method: "POST",
        body: {
          lote_id: loteId,
          orden_id: ordenId || null,
          cantidad_solicitada: Number(cantidadSolicitada),
          cantidad_entregada: Number(cantidadEntregada),
          es_controlado: esControlado,
          fecha_emision_receta: fechaEmisionReceta || null,
          observaciones,
        },
        invalidatePrefix: `${FLASK_URL}/api/farmacia/lotes`,
      });
      setFormOk(
        `Dispensación ${disp.estado} registrada · Precio final: Bs. ${disp.precio_final} (ajuste ${(Number(disp.porcentaje_ajuste) * 100).toFixed(0)}%).`
      );
      setObservaciones("");
      void cargarLotes();
    } catch (err) {
      setFormError(
        err instanceof ApiRequestError
          ? `${err.status} · ${err.detalle}`
          : "No se pudo dispensar."
      );
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Farmacia, Lotes y Dispensaciones</h1>
          <p className="muted">
            Control de recetas controladas (RN-01), vencimientos 90 días (RN-07), ajuste 10%–20% (RN-11) y entrega parcial (RN-12).
          </p>
        </div>
        <button type="button" className="btn-secondary" onClick={() => void evaluarVencimientos()}>
          Evaluar vencimientos (RN-07)
        </button>
      </div>

      {rol === "FARMACIA" && (
        <form className="card" onSubmit={(e) => void registrarDispensacion(e)}>
          <strong>Dispensar medicamento</strong>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="disp-lote">Lote de medicamento</label>
              <select
                id="disp-lote"
                className="select"
                value={loteId}
                onChange={(e) => {
                  const id = e.target.value;
                  setLoteId(id);
                  const found = lotes.find((l) => l.id === id);
                  if (found) setEsControlado(found.es_controlado);
                }}
                required
              >
                <option value="">Selecciona un lote (o pulsa "Usar lote")...</option>
                {lotes.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.codigo_lote} · {l.medicamento_nombre} (Stock: {l.stock_actual} · {l.estado})
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="disp-orden">Receta médica (opcional)</label>
              <select
                id="disp-orden"
                className="select"
                value={ordenId}
                onChange={(e) => {
                  const id = e.target.value;
                  setOrdenId(id);
                  const rec = recetas.find((r) => r.id === id);
                  if (rec) {
                    setEsControlado(rec.es_controlado);
                    setFechaEmisionReceta(rec.fecha_emision.slice(0, 10));
                  }
                }}
              >
                <option value="">Venta libre / sin receta seleccionada</option>
                {recetas.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.paciente_nombre} · {r.descripcion} ({r.estado})
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="disp-sol">Cantidad solicitada</label>
              <input
                id="disp-sol"
                type="number"
                min={1}
                className="input"
                value={cantidadSolicitada}
                onChange={(e) => setCantidadSolicitada(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="disp-ent">Cantidad entregada (RN-12)</label>
              <input
                id="disp-ent"
                type="number"
                min={1}
                className="input"
                value={cantidadEntregada}
                onChange={(e) => setCantidadEntregada(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="disp-fecha">Fecha emisión receta (controlado)</label>
              <input
                id="disp-fecha"
                type="date"
                className="input"
                value={fechaEmisionReceta}
                onChange={(e) => setFechaEmisionReceta(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="disp-obs">Observaciones</label>
              <input
                id="disp-obs"
                className="input"
                value={observaciones}
                onChange={(e) => setObservaciones(e.target.value)}
              />
            </div>
            <label className="field-check">
              <input
                type="checkbox"
                checked={esControlado}
                onChange={(e) => setEsControlado(e.target.checked)}
              />
              Receta controlada (RN-01)
            </label>
          </div>
          <div style={{ marginTop: "0.75rem" }}>
            <button type="submit" className="btn-primary" disabled={enviando}>
              {enviando ? "Procesando..." : "Registrar dispensación"}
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
          placeholder="Buscar por medicamento o código de lote..."
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
        />
        <select
          className="select"
          aria-label="Filtrar lotes por estado"
          value={estadoFiltro}
          onChange={(e) => {
            setPage(1);
            setEstadoFiltro(e.target.value);
          }}
        >
          <option value="">Todos los estados</option>
          <option value="VIGENTE">VIGENTE</option>
          <option value="PROXIMO_VENCER">PROXIMO_VENCER</option>
          <option value="VENCIDO">VENCIDO</option>
        </select>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={lotes.length === 0}
        onRetry={() => void cargarLotes()}
      >
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Código</th>
                <th>Medicamento</th>
                <th>Tipo</th>
                <th>Stock</th>
                <th>Precio (Bs.)</th>
                <th>Vencimiento</th>
                <th>Estado</th>
                {rol === "FARMACIA" && <th>Seleccionar</th>}
              </tr>
            </thead>
            <tbody>
              {lotes.map((l) => (
                <tr key={l.id}>
                  <td>{l.codigo_lote}</td>
                  <td>{l.medicamento_nombre}</td>
                  <td>
                    {l.es_controlado ? "Controlado" : l.es_venta_libre ? "Venta libre" : "Receta"}
                  </td>
                  <td>{l.stock_actual}</td>
                  <td>{l.precio_unitario}</td>
                  <td>{l.fecha_vencimiento}</td>
                  <td>
                    <span
                      className={`status-pill ${
                        l.estado === "VIGENTE"
                          ? "status-pill--ok"
                          : l.estado === "PROXIMO_VENCER"
                            ? "status-pill--warn"
                            : "status-pill--danger"
                      }`}
                    >
                      {l.estado}
                    </span>
                  </td>
                  {rol === "FARMACIA" && (
                    <td>
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={() => {
                          setLoteId(l.id);
                          setEsControlado(l.es_controlado);
                        }}
                      >
                        Usar lote
                      </button>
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
