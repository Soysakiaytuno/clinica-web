import { useCallback, useEffect, useState } from "react";
import { ApiRequestError, DJANGO_URL, useApiFetch } from "../../api/httpClient";
import { DataState } from "../../components/DataState";
import { Pagination } from "../../components/Pagination";
import type { EventoAuditoriaItem, PaginatedResponse } from "../../types/api";

export function AdminAuditoriaPage() {
  const { apiFetch } = useApiFetch();

  const [items, setItems] = useState<EventoAuditoriaItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [entidad, setEntidad] = useState("");
  const [accion, setAccion] = useState("");
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const pageSize = 20;

  const cargarAuditoria = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (entidad) params.set("entidad", entidad);
    if (accion) params.set("accion", accion);
    if (search.trim()) params.set("search", search.trim());

    try {
      const data = await apiFetch<PaginatedResponse<EventoAuditoriaItem>>(
        `${DJANGO_URL}/api/admin/auditoria?${params.toString()}`,
        { abortKey: "admin-auditoria" }
      );
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(
        err instanceof ApiRequestError
          ? err.detalle
          : "No se pudo cargar la bitácora de auditoría."
      );
    } finally {
      setLoading(false);
    }
  }, [accion, apiFetch, entidad, page, search]);

  useEffect(() => {
    void cargarAuditoria();
  }, [cargarAuditoria]);

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Admin · Bitácora de Auditoría</h1>
          <p className="muted">
            Registro inmutable de acciones y anulaciones en clinica.auditoria_eventos (RN-05).
          </p>
        </div>
      </div>

      <div className="card filters-bar">
        <input
          type="search"
          className="input"
          placeholder="Buscar por motivo o entidad..."
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
        />
        <select
          className="select"
          aria-label="Filtrar por entidad"
          value={entidad}
          onChange={(e) => {
            setPage(1);
            setEntidad(e.target.value);
          }}
        >
          <option value="">Todas las entidades</option>
          <option value="CitaConsulta">CitaConsulta</option>
          <option value="RecetaOrden">RecetaOrden</option>
          <option value="AusenciaPersonal">AusenciaPersonal</option>
        </select>
        <select
          className="select"
          aria-label="Filtrar por acción"
          value={accion}
          onChange={(e) => {
            setPage(1);
            setAccion(e.target.value);
          }}
        >
          <option value="">Todas las acciones</option>
          <option value="CREAR">CREAR</option>
          <option value="COMPLETAR">COMPLETAR</option>
          <option value="EMITIR">EMITIR</option>
          <option value="ACTUALIZAR_ESTADO">ACTUALIZAR_ESTADO</option>
          <option value="REPROGRAMAR">REPROGRAMAR</option>
          <option value="ANULAR">ANULAR</option>
          <option value="RECTIFICAR">RECTIFICAR</option>
        </select>
      </div>

      <DataState
        loading={loading}
        error={error}
        empty={items.length === 0}
        onRetry={() => void cargarAuditoria()}
      >
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Entidad</th>
                <th>Acción</th>
                <th>Usuario</th>
                <th>Motivo</th>
                <th>Detalle</th>
              </tr>
            </thead>
            <tbody>
              {items.map((ev) => (
                <tr key={ev.id}>
                  <td>{new Date(ev.creado_en).toLocaleString("es-BO")}</td>
                  <td>{ev.entidad}</td>
                  <td>
                    <span className="status-pill">{ev.accion}</span>
                  </td>
                  <td>{ev.usuario_email || "Sistema interno"}</td>
                  <td>{ev.motivo}</td>
                  <td>{JSON.stringify(ev.detalle_json)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <Pagination
          page={page}
          pageSize={pageSize}
          total={total}
          onPageChange={setPage}
        />
      </DataState>
    </div>
  );
}
