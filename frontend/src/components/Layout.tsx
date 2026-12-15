import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuthPerfil } from "../auth/AuthContext";
import type { Rol } from "../types/api";

interface MenuItem {
  path: string;
  label: string;
  roles: Rol[];
}

export const MENU_ITEMS: MenuItem[] = [
  { path: "/citas", label: "Consultas y Citas", roles: ["ADMIN", "MEDICO", "ENFERMERIA"] },
  {
    path: "/ordenes",
    label: "Recetas y Órdenes",
    roles: ["ADMIN", "MEDICO", "FARMACIA", "LABORATORIO", "ENFERMERIA"],
  },
  {
    path: "/ausencias",
    label: "Ausencias y Suplencias",
    roles: ["ADMIN", "MEDICO", "ENFERMERIA", "LABORATORIO", "FARMACIA"],
  },
  { path: "/farmacia", label: "Farmacia y Lotes", roles: ["ADMIN", "FARMACIA"] },
  { path: "/laboratorio", label: "Laboratorio", roles: ["ADMIN", "LABORATORIO", "MEDICO"] },
  { path: "/enfermeria", label: "Enfermería y Triaje", roles: ["ADMIN", "ENFERMERIA", "MEDICO"] },
  { path: "/paciente", label: "Portal Paciente", roles: ["PACIENTE"] },
  // 3 Vistas del Panel Admin Propio
  { path: "/admin/usuarios", label: "Admin · Usuarios y Roles", roles: ["ADMIN"] },
  { path: "/admin/metricas", label: "Admin · Métricas", roles: ["ADMIN"] },
  { path: "/admin/auditoria", label: "Admin · Auditoría", roles: ["ADMIN"] },
];

export function Layout() {
  const { perfil, rol, errorPerfil, recargarPerfil, cerrarSesion } = useAuthPerfil();
  const [menuAbierto, setMenuAbierto] = useState(false);

  // Navegación por teclado: Escape cierra el menú lateral en pantallas móviles
  useEffect(() => {
    function manejarTecla(ev: KeyboardEvent) {
      if (ev.key === "Escape" && menuAbierto) {
        setMenuAbierto(false);
      }
    }
    window.addEventListener("keydown", manejarTecla);
    return () => window.removeEventListener("keydown", manejarTecla);
  }, [menuAbierto]);

  const seccionesPermitidas = rol
    ? MENU_ITEMS.filter((item) => item.roles.includes(rol))
    : [];

  return (
    <div className="app-shell">
      <aside
        className={`sidebar ${menuAbierto ? "sidebar--open" : ""}`}
        aria-label="Navegación principal"
      >
        <div className="sidebar__header">
          <strong className="brand">Clínica Ordoñez</strong>
          <button
            type="button"
            className="btn-ghost sidebar__close"
            onClick={() => setMenuAbierto(false)}
            aria-label="Cerrar menú lateral"
          >
            ✕
          </button>
        </div>

        <div className="sidebar__user">
          <div className="user-name">{perfil?.nombre_completo || "Usuario autenticado"}</div>
          <div className="user-email">{perfil?.email || ""}</div>
          {rol && <span className="badge-role">{rol}</span>}
        </div>

        <nav className="sidebar__nav">
          <ul>
            {seccionesPermitidas.map((item) => (
              <li key={item.path}>
                <NavLink
                  to={item.path}
                  className={({ isActive }) =>
                    `nav-link ${isActive ? "nav-link--active" : ""}`
                  }
                  onClick={() => setMenuAbierto(false)}
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div className="sidebar__footer">
          <button type="button" className="btn-secondary btn-block" onClick={cerrarSesion}>
            Cerrar sesión
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <button
            type="button"
            className="btn-ghost topbar__menu-btn"
            onClick={() => setMenuAbierto((prev) => !prev)}
            aria-expanded={menuAbierto}
            aria-label="Abrir menú de navegación"
          >
            ☰ Menú
          </button>
          <span className="topbar__title">Sistema Clínico y Operativo</span>
        </header>

        <main className="content">
          {errorPerfil && (
            <div className="alert-error" role="alert">
              <span>{errorPerfil}</span>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => void recargarPerfil()}
              >
                Reintentar
              </button>
            </div>
          )}
          <Outlet />
        </main>
      </div>
    </div>
  );
}
