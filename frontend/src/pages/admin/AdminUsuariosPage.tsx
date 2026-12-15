import { useCallback, useEffect, useState } from "react";
import { ApiRequestError, DJANGO_URL, useApiFetch } from "../../api/httpClient";
import { DataState } from "../../components/DataState";
import { Pagination } from "../../components/Pagination";
import {
  ROLES_SISTEMA,
  type PaginatedResponse,
  type Rol,
  type UsuarioAdminItem,
} from "../../types/api";

export function AdminUsuariosPage() {
  const { apiFetch } = useApiFetch();

  const [items, setItems] = useState<UsuarioAdminItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [rolFiltro, setRolFiltro] = useState("");
  const [activoFiltro, setActivoFiltro] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mensajeOk, setMensajeOk] = useState<string | null>(null);
  const [guardandoId, setGuardandoId] = useState<string | null>(null);

  const pageSize = 20;

  const cargarUsuarios = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (search.trim()) params.set("search", search.trim());
    if (rolFiltro) params.set("rol", rolFiltro);
    if (activoFiltro) params.set("activo", activoFiltro);

    try {
      const data = await apiFetch<PaginatedResponse<UsuarioAdminItem>>(
        `${DJANGO_URL}/api/admin/usuarios?${params.toString()}`,
        { abortKey: "admin-usuarios" }
      );
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(
        err instanceof ApiRequestError ? err.detalle : "No se pudieron cargar los usuarios."
      );
    } finally {
      setLoading(false);
    }
  }, [activoFiltro, apiFetch, page, rolFiltro, search]);

  useEffect(() => {
    void cargarUsuarios();
  }, [cargarUsuarios]);

  async function actualizarUsuario(usuarioId: string, cambios: { rol?: Rol; activo?: boolean }) {
    setGuardandoId(usuarioId);
    setError(null);
    setMensajeOk(null);
    try {
      const actualizado = await apiFetch<UsuarioAdminItem>(
        `${DJANGO_URL}/api/admin/usuarios/${usuarioId}`,
        {
          method: "PATCH",
          body: cambios,
          invalidatePrefix: `${DJANGO_URL}/api/admin/usuarios`,
        }
      );
      setItems((prev) => prev.map((u) => (u.id === usuarioId ? actualizado : u)));
      setMensajeOk(`Usuario ${actualizado.email} actualizado correctamente.`);
    } catch (err) {
      setError(
        err instanceof ApiRequestError ? err.detalle : "No se pudo actualizar el usuario."
      );
    } finally {
      setGuardandoId(null);
    }
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Admin · Usuarios y Roles</h1>
          <p className="muted">
            Administra cuentas sincronizadas con Auth0, asigna roles y activa o desactiva accesos.
          </p>
        </div>
      </div>

      <div className="card filters-bar">
        <input
          type="search"
          className="input"
          placeholder="Buscar por nombre o correo..."
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
        />
        <select
          className="select"
          aria-label="Filtrar por rol"
          value={rolFiltro}
          onChange={(e) => {
            setPage(1);
            setRolFiltro(e.target.value);
          }}
        >
          <option value="">Todos los roles</option>
          {ROLES_SISTEMA.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
        <select
          className="select"
          aria-label="Filtrar por estado activo"
          value={activoFiltro}
          onChange={(e) => {
            setPage(1);
            setActivoFiltro(e.target.value);
          }}
        >
          <option value="">Todos los estados</option>
          <option value="true">Activos</option>
          <option value="false">Inactivos</option>
        </select>
      </div>

      {mensajeOk && (
        <div className="alert-success" role="status">
          {mensajeOk}
        </div>
      )}

      <DataState
        loading={loading}
        error={error}
        empty={items.length === 0}
        onRetry={() => void cargarUsuarios()}
      >
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Nombre completo</th>
                <th>Correo</th>
                <th>Rol</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {items.map((u) => (
                <tr key={u.id}>
                  <td>{u.nombre_completo}</td>
                  <td>{u.email}</td>
                  <td>
                    <select
                      className="select"
                      aria-label={`Rol de ${u.email}`}
                      value={u.rol}
                      disabled={guardandoId === u.id}
                      onChange={(e) =>
                        void actualizarUsuario(u.id, { rol: e.target.value as Rol })
                      }
                    >
                      {ROLES_SISTEMA.map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <span
                      className={`status-pill ${u.activo ? "status-pill--ok" : "status-pill--danger"}`}
                    >
                      {u.activo ? "ACTIVO" : "INACTIVO"}
                    </span>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn-secondary"
                      disabled={guardandoId === u.id}
                      onClick={() => void actualizarUsuario(u.id, { activo: !u.activo })}
                    >
                      {u.activo ? "Desactivar" : "Activar"}
                    </button>
                  </td>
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
