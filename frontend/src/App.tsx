import { type ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { canOpen, type Area } from "./access";
import { Shell } from "./components/Shell";
import { Splash } from "./components/ui";
import { AppointmentDetailPage, AppointmentFormPage, AppointmentListPage } from "./pages/Appointments";
import { DashboardPage } from "./pages/Dashboard";
import { LoginPage } from "./pages/Login";
import { NotificationsPage } from "./pages/Notifications";
import { PatientDetailPage, PatientFormPage, PatientListPage } from "./pages/Patients";
import { ProfilePage } from "./pages/Profile";
import { RecordDetailPage, RecordListPage } from "./pages/Records";
import { ForbiddenPage, NotFoundPage } from "./pages/Status";
import { DoctorsPage, UsersPage } from "./pages/Users";
import { useSession } from "./session";
import type { Role } from "./types";

function Guard({ area, children }: { area: Area; children: ReactNode }) {
  const { account, ready } = useSession();
  if (!ready) return <Splash />;
  if (!account) return <Navigate to="/" replace />;
  if (!canOpen(account.role as Role, area)) return <ForbiddenPage />;
  return <Shell>{children}</Shell>;
}

export function App() {
  const { ready } = useSession();
  if (!ready) return <Splash />;
  return (
    <Routes>
      <Route path="/" element={<LoginPage />} />
      <Route path="/app" element={<Guard area="dashboard"><DashboardPage /></Guard>} />
      <Route path="/app/pacientes" element={<Guard area="patients"><PatientListPage /></Guard>} />
      <Route path="/app/pacientes/nuevo" element={<Guard area="patients"><PatientFormPage /></Guard>} />
      <Route path="/app/pacientes/:id" element={<Guard area="patients"><PatientDetailPage /></Guard>} />
      <Route path="/app/medicos" element={<Guard area="doctors"><DoctorsPage /></Guard>} />
      <Route path="/app/citas" element={<Guard area="appointments"><AppointmentListPage /></Guard>} />
      <Route path="/app/citas/nueva" element={<Guard area="appointments"><AppointmentFormPage /></Guard>} />
      <Route path="/app/citas/:id" element={<Guard area="appointments"><AppointmentDetailPage /></Guard>} />
      <Route path="/app/expedientes" element={<Guard area="records"><RecordListPage /></Guard>} />
      <Route path="/app/expedientes/:id" element={<Guard area="records"><RecordDetailPage /></Guard>} />
      <Route path="/app/avisos" element={<Guard area="notifications"><NotificationsPage /></Guard>} />
      <Route path="/app/usuarios" element={<Guard area="users"><UsersPage /></Guard>} />
      <Route path="/app/perfil" element={<Guard area="profile"><ProfilePage /></Guard>} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
