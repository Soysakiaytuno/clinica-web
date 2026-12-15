import { Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "./auth/ProtectedRoute";
import { Layout } from "./components/Layout";
import { AccessDeniedPage } from "./pages/AccessDeniedPage";
import { HomeRedirect } from "./pages/HomeRedirect";
import { LoginPage } from "./pages/LoginPage";
import { ModulePlaceholderPage } from "./pages/ModulePlaceholderPage";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route index element={<HomeRedirect />} />
          <Route path="/403" element={<AccessDeniedPage />} />

          {/* Vistas clínicas y operativas */}
          <Route
            path="/citas"
            element={
              <ProtectedRoute allowedRoles={["ADMIN", "MEDICO", "ENFERMERIA"]}>
                <ModulePlaceholderPage
                  titulo="Consultas y Citas Médicas"
                  descripcion="Gestión de consultas, reconsultas (RN-02), integridad por autoría (RN-04), anulación con auditoría (RN-05) y reprogramación (RN-06)."
                  endpointBase="GET/POST /api/citas · POST /api/reconsultas"
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/ordenes"
            element={
              <ProtectedRoute
                allowedRoles={["ADMIN", "MEDICO", "FARMACIA", "LABORATORIO", "ENFERMERIA"]}
              >
                <ModulePlaceholderPage
                  titulo="Recetas y Órdenes Clínicas"
                  descripcion="Emisión y consulta de recetas controladas (RN-01) y órdenes firmadas de laboratorio y enfermería (RN-09)."
                  endpointBase="GET/POST /api/ordenes"
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/ausencias"
            element={
              <ProtectedRoute
                allowedRoles={["ADMIN", "MEDICO", "ENFERMERIA", "LABORATORIO", "FARMACIA"]}
              >
                <ModulePlaceholderPage
                  titulo="Ausencias y Suplencias"
                  descripcion="Solicitudes de ausencia con anticipación de 7 a 14 días y asignación de suplente (RN-08)."
                  endpointBase="GET/POST /api/ausencias · PATCH /api/ausencias/:id/resolver"
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/farmacia"
            element={
              <ProtectedRoute allowedRoles={["ADMIN", "FARMACIA"]}>
                <ModulePlaceholderPage
                  titulo="Farmacia, Lotes y Dispensaciones"
                  descripcion="Control trimestral de vencimientos (RN-07), vigencia controlada (RN-01), ajuste parametrizado (RN-11) y entrega parcial (RN-12)."
                  endpointBase="GET/POST /api/farmacia/lotes · /api/farmacia/dispensaciones"
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/laboratorio"
            element={
              <ProtectedRoute allowedRoles={["ADMIN", "LABORATORIO", "MEDICO"]}>
                <ModulePlaceholderPage
                  titulo="Laboratorio Clínico"
                  descripcion="Recepción de muestras con ventana matutina 12:00 / emergencia (RN-03) y doble confirmación en pruebas sensibles (RN-10)."
                  endpointBase="GET/POST/PATCH /api/laboratorio/muestras"
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/enfermeria"
            element={
              <ProtectedRoute allowedRoles={["ADMIN", "ENFERMERIA", "MEDICO"]}>
                <ModulePlaceholderPage
                  titulo="Enfermería y Triaje"
                  descripcion="Registro de signos vitales por prioridad, procedimientos con orden firmada (RN-09) y anulación sin borrado físico (RN-05)."
                  endpointBase="GET/POST /api/enfermeria/procedimientos"
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/paciente"
            element={
              <ProtectedRoute allowedRoles={["PACIENTE"]}>
                <ModulePlaceholderPage
                  titulo="Portal del Paciente"
                  descripcion="Resumen personal de citas, recetas vigentes y resultados de laboratorio validados (RN-10)."
                  endpointBase="GET /api/paciente/resumen · GET /api/laboratorio/muestras"
                />
              </ProtectedRoute>
            }
          />

          {/* 3 Vistas propias del Panel Admin */}
          <Route
            path="/admin/usuarios"
            element={
              <ProtectedRoute allowedRoles={["ADMIN"]}>
                <ModulePlaceholderPage
                  titulo="Panel Admin · Usuarios y Roles"
                  descripcion="Gestión de cuentas sincronizadas con Auth0, asignación de roles y activación/desactivación."
                  endpointBase="GET/PATCH /api/admin/usuarios"
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/metricas"
            element={
              <ProtectedRoute allowedRoles={["ADMIN"]}>
                <ModulePlaceholderPage
                  titulo="Panel Admin · Métricas Operativas"
                  descripcion="Indicadores agregados sobre consultas, órdenes, ausencias pendientes y volumen transaccional."
                  endpointBase="GET /api/admin/metricas"
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/auditoria"
            element={
              <ProtectedRoute allowedRoles={["ADMIN"]}>
                <ModulePlaceholderPage
                  titulo="Panel Admin · Bitácora de Auditoría"
                  descripcion="Consulta filtrable y paginada de eventos inmutables en clinica.auditoria_eventos (RN-05)."
                  endpointBase="GET /api/admin/auditoria"
                />
              </ProtectedRoute>
            }
          />
        </Route>
      </Route>
    </Routes>
  );
}
