import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, errorText } from "../api";
import { canOpen } from "../access";
import { dayBars, statusSlices } from "../charts";
import { Banner, Card, Empty } from "../components/ui";
import { clinicDay, formatWhen, todayClinic } from "../format";
import { useSession } from "../session";
import type { Appointment, AppointmentStats, Notice, Page, Patient } from "../types";

export function DashboardPage() {
  const { account } = useSession();
  const [error, setError] = useState("");
  const [patients, setPatients] = useState(0);
  const [doctors, setDoctors] = useState<number | null>(null);
  const [stats, setStats] = useState<AppointmentStats | null>(null);
  const [today, setToday] = useState(0);
  const [upcoming, setUpcoming] = useState<Appointment[]>([]);
  const [bars, setBars] = useState<{ day: string; citas: number }[]>([]);
  const [notices, setNotices] = useState<Notice[]>([]);

  useEffect(() => {
    const role = account?.role;
    if (!role) return;
    const day = todayClinic();
    Promise.all([
      api.get<Page<Patient>>("/patients", { params: { page: 1, page_size: 1 } }),
      api.get<AppointmentStats>("/appointments/stats"),
      api.get<Page<Appointment>>("/appointments", { params: { page: 1, page_size: 100 } }),
      api.get<Page<Notice>>("/notifications", { params: { page: 1, page_size: 5 } }),
      canOpen(role, "users")
        ? api.get<Page<{ id: string }>>("/users", { params: { role: "DOCTOR", page: 1, page_size: 1 } })
        : Promise.resolve(null),
    ])
      .then(([patientPage, statPage, appointmentPage, noticePage, doctorPage]) => {
        setPatients(patientPage.data.total);
        setStats(statPage.data);
        const items = appointmentPage.data.items;
        setToday(items.filter((item) => clinicDay(item.starts_at) === day && item.status !== "CANCELLED").length);
        setUpcoming(
          items
            .filter((item) => new Date(item.starts_at) > new Date() && item.status !== "CANCELLED")
            .slice(0, 5),
        );
        setBars(dayBars(items.filter((item) => item.status !== "CANCELLED").map((item) => clinicDay(item.starts_at))));
        setNotices(noticePage.data.items);
        setDoctors(doctorPage ? doctorPage.data.total : null);
      })
      .catch((cause: unknown) => setError(errorText(cause)));
  }, [account?.role]);

  const slices = statusSlices(stats?.by_status).filter((item) => item.value > 0);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold">Inicio</h1>
        <p className="text-sm text-brand-mid">Indicadores leídos de las API de la clínica.</p>
      </header>
      {error ? <Banner tone="error">{error}</Banner> : null}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <p className="text-sm text-brand-mid">Pacientes</p>
          <p className="mt-2 text-3xl font-semibold">{patients}</p>
        </Card>
        {doctors !== null ? (
          <Card>
            <p className="text-sm text-brand-mid">Médicos</p>
            <p className="mt-2 text-3xl font-semibold">{doctors}</p>
          </Card>
        ) : null}
        <Card>
          <p className="text-sm text-brand-mid">Citas de hoy</p>
          <p className="mt-2 text-3xl font-semibold">{today}</p>
        </Card>
        <Card>
          <p className="text-sm text-brand-mid">Pendientes</p>
          <p className="mt-2 text-3xl font-semibold">{stats?.by_status.PENDING ?? 0}</p>
        </Card>
        <Card>
          <p className="text-sm text-brand-mid">Completadas</p>
          <p className="mt-2 text-3xl font-semibold">{stats?.by_status.COMPLETED ?? 0}</p>
        </Card>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="font-medium">Citas por estado</h2>
          {slices.length === 0 ? (
            <Empty>Todavía no hay citas registradas.</Empty>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={slices} dataKey="value" nameKey="name" innerRadius={48} outerRadius={80}>
                    {slices.map((item) => (
                      <Cell key={item.name} fill={item.fill} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
        <Card>
          <h2 className="font-medium">Citas por día</h2>
          {bars.length === 0 ? (
            <Empty>La agenda consultada no tiene citas activas.</Empty>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={bars}>
                  <XAxis dataKey="day" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="citas" fill="#6A93A4" radius={8} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="font-medium">Próximas citas</h2>
          {upcoming.length === 0 ? (
            <Empty>No hay citas próximas en la página consultada.</Empty>
          ) : (
            <ul className="mt-3 space-y-3 text-sm">
              {upcoming.map((item) => (
                <li key={item.id} className="flex justify-between gap-3">
                  <Link className="text-brand-primary" to={`/app/citas/${item.id}`}>
                    {item.patient_name}
                  </Link>
                  <span className="text-brand-mid">{formatWhen(item.starts_at)}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <h2 className="font-medium">Avisos recientes</h2>
          {notices.length === 0 ? (
            <Empty>No hay avisos.</Empty>
          ) : (
            <ul className="mt-3 space-y-3 text-sm">
              {notices.map((item) => (
                <li key={item.id}>
                  <p className="font-medium">{item.title}</p>
                  <p className="text-brand-mid">{item.body}</p>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
      <p className="text-xs text-brand-mid">
        Las citas de hoy, la gráfica diaria y las próximas salen de la primera página de la agenda, hasta 100 citas.
        Los totales de estado salen de /appointments/stats.
      </p>
    </div>
  );
}
