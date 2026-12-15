import { Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "./auth/ProtectedRoute";
import { Layout } from "./components/Layout";
import { AccessDeniedPage } from "./pages/AccessDeniedPage";
import { AdminAuditoriaPage } from "./pages/admin/AdminAuditoriaPage";
import { AdminMetricasPage } from "./pages/admin/AdminMetricasPage";
import { AdminUsuariosPage } from "./pages/admin/AdminUsuariosPage";
import { AusenciasPage } from "./pages/AusenciasPage";
import { CitasPage } from "./pages/CitasPage";
import { EnfermeriaPage } from "./pages/EnfermeriaPage";
import { FarmaciaPage } from "./pages/FarmaciaPage";
import { HomeRedirect } from "./pages/HomeRedirect";
import { LaboratorioPage } from "./pages/LaboratorioPage";
import { LoginPage } from "./pages/LoginPage";
import { OrdenesPage } from "./pages/OrdenesPage";
import { PacientePage } from "./pages/PacientePage";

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
                <CitasPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/ordenes"
            element={
              <ProtectedRoute
                allowedRoles={["ADMIN", "MEDICO", "FARMACIA", "LABORATORIO", "ENFERMERIA"]}
              >
                <OrdenesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/ausencias"
            element={
              <ProtectedRoute
                allowedRoles={["ADMIN", "MEDICO", "ENFERMERIA", "LABORATORIO", "FARMACIA"]}
              >
                <AusenciasPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/farmacia"
            element={
              <ProtectedRoute allowedRoles={["ADMIN", "FARMACIA"]}>
                <FarmaciaPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/laboratorio"
            element={
              <ProtectedRoute allowedRoles={["ADMIN", "LABORATORIO", "MEDICO"]}>
                <LaboratorioPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/enfermeria"
            element={
              <ProtectedRoute allowedRoles={["ADMIN", "ENFERMERIA", "MEDICO"]}>
                <EnfermeriaPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/paciente"
            element={
              <ProtectedRoute allowedRoles={["PACIENTE"]}>
                <PacientePage />
              </ProtectedRoute>
            }
          />

          {/* 3 Vistas propias del Panel Admin */}
          <Route
            path="/admin/usuarios"
            element={
              <ProtectedRoute allowedRoles={["ADMIN"]}>
                <AdminUsuariosPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/metricas"
            element={
              <ProtectedRoute allowedRoles={["ADMIN"]}>
                <AdminMetricasPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/auditoria"
            element={
              <ProtectedRoute allowedRoles={["ADMIN"]}>
                <AdminAuditoriaPage />
              </ProtectedRoute>
            }
          />
        </Route>
      </Route>
    </Routes>
  );
}
