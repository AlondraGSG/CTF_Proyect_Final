import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, errorText } from "../api";
import { canSchedule } from "../access";
import { Banner, Button, Card, Empty, Field, Modal, control } from "../components/ui";
import { formatWhen, label, withClinicOffset } from "../format";
import { useSession } from "../session";
import type { Account, Appointment, Page, Patient } from "../types";

export function AppointmentListPage() {
  const { account } = useSession();
  const [items, setItems] = useState<Appointment[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get<Page<Appointment>>("/appointments", { params: { page: 1, page_size: 50 } })
      .then((response) => setItems(response.data.items))
      .catch((cause: unknown) => setError(errorText(cause)));
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Citas</h1>
        {account && canSchedule(account.role) ? (
          <Link to="/app/citas/nueva"><Button>Nueva cita</Button></Link>
        ) : null}
      </div>
      {error ? <Banner tone="error">{error}</Banner> : null}
      {items.length === 0 ? (
        <Empty>No hay citas en esta página.</Empty>
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="text-brand-mid">
              <tr>
                <th className="px-4 py-3 font-medium">Horario</th>
                <th className="px-4 py-3 font-medium">Paciente</th>
                <th className="px-4 py-3 font-medium">Médico</th>
                <th className="px-4 py-3 font-medium">Estado</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id} className="border-t border-brand-halo">
                  <td className="px-4 py-3">
                    <Link className="text-brand-primary" to={`/app/citas/${item.id}`}>{formatWhen(item.starts_at)}</Link>
                  </td>
                  <td className="px-4 py-3">{item.patient_name}</td>
                  <td className="px-4 py-3">{item.doctor_name}</td>
                  <td className="px-4 py-3">{label(item.status)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

export function AppointmentFormPage() {
  const { account } = useSession();
  const navigate = useNavigate();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [doctors, setDoctors] = useState<Account[]>([]);
  const [patientId, setPatientId] = useState("");
  const [doctorId, setDoctorId] = useState("");
  const [startsAt, setStartsAt] = useState("2026-11-30T09:00");
  const [reason, setReason] = useState("Control administrativo");
  const [slots, setSlots] = useState<string[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get<Page<Patient>>("/patients", { params: { page: 1, page_size: 50, status: "ACTIVE" } })
      .then((response) => {
        setPatients(response.data.items);
        setPatientId(response.data.items[0]?.id ?? "");
      })
      .catch((cause: unknown) => setError(errorText(cause)));
    if (account?.role === "ADMIN") {
      api.get<Page<Account>>("/users", { params: { role: "DOCTOR", page: 1, page_size: 50 } })
        .then((response) => {
          setDoctors(response.data.items);
          setDoctorId(response.data.items[0]?.id ?? "");
        })
        .catch((cause: unknown) => setError(errorText(cause)));
    }
  }, [account?.role]);

  async function lookupSlots() {
    if (!doctorId) return;
    const day = startsAt.slice(0, 10);
    const response = await api.get<{ slots: string[] }>("/appointments/availability", {
      params: { doctor_id: doctorId, on: `${day}T08:00:00-06:00` },
    });
    setSlots(response.data.slots);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const response = await api.post<Appointment>("/appointments", {
        patient_id: patientId,
        doctor_id: doctorId,
        starts_at: withClinicOffset(startsAt),
        reason,
      });
      navigate(`/app/citas/${response.data.id}`);
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  if (account && !canSchedule(account.role)) {
    return <Banner tone="error">Tu rol no crea citas.</Banner>;
  }

  return (
    <Card>
      <h1 className="text-2xl font-semibold">Nueva cita</h1>
      <form className="mt-4 grid gap-4" onSubmit={(event) => void submit(event)}>
        {error ? <Banner tone="error">{error}</Banner> : null}
        <Field label="Paciente">
          <select className={control} value={patientId} onChange={(event) => setPatientId(event.target.value)}>
            {patients.map((item) => <option key={item.id} value={item.id}>{item.full_name}</option>)}
          </select>
        </Field>
        {account?.role === "ADMIN" ? (
          <Field label="Médico">
            <select className={control} value={doctorId} onChange={(event) => setDoctorId(event.target.value)}>
              {doctors.map((item) => <option key={item.id} value={item.id}>{item.full_name}</option>)}
            </select>
          </Field>
        ) : (
          <Field label="Identificador del médico">
            <input className={control} value={doctorId} onChange={(event) => setDoctorId(event.target.value)} />
          </Field>
        )}
        <Field label="Inicio, hora de la clínica">
          <input className={control} type="datetime-local" value={startsAt} onChange={(event) => setStartsAt(event.target.value)} />
        </Field>
        <Field label="Motivo administrativo">
          <input className={control} value={reason} onChange={(event) => setReason(event.target.value)} />
        </Field>
        <div className="flex flex-wrap gap-2">
          <Button type="button" tone="ghost" onClick={() => void lookupSlots().catch((cause: unknown) => setError(errorText(cause)))}>
            Ver horarios libres
          </Button>
          <Button type="submit">Guardar</Button>
        </div>
        {slots.length > 0 ? (
          <p className="text-sm text-brand-mid">{slots.length} horarios libres ese día. El primero es {formatWhen(slots[0])}.</p>
        ) : null}
      </form>
    </Card>
  );
}

export function AppointmentDetailPage() {
  const { id = "" } = useParams();
  const [item, setItem] = useState<Appointment | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [canceling, setCanceling] = useState(false);
  const [reason, setReason] = useState("El paciente reprograma");

  useEffect(() => {
    api.get<Appointment>(`/appointments/${id}`).then((response) => setItem(response.data)).catch((cause: unknown) => setError(errorText(cause)));
  }, [id]);

  async function setStatus(status: "CONFIRMED" | "COMPLETED") {
    if (!item) return;
    try {
      const response = await api.patch<Appointment>(`/appointments/${item.id}/status`, { status, version: item.version });
      setItem(response.data);
      setMessage("Estado actualizado.");
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  async function cancel() {
    if (!item) return;
    try {
      const response = await api.patch<Appointment>(`/appointments/${item.id}/cancel`, { reason, version: item.version });
      setItem(response.data);
      setCanceling(false);
      setMessage("Cita cancelada.");
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  if (error && !item) return <Banner tone="error">{error}</Banner>;
  if (!item) return <p className="text-sm text-brand-mid">Cargando…</p>;
  const closed = item.status === "CANCELLED" || item.status === "COMPLETED";

  return (
    <Card className="space-y-3">
      <h1 className="text-2xl font-semibold">{formatWhen(item.starts_at)}</h1>
      {message ? <Banner tone="ok">{message}</Banner> : null}
      {error ? <Banner tone="error">{error}</Banner> : null}
      <dl className="grid gap-2 text-sm sm:grid-cols-2">
        <div><dt className="text-brand-mid">Paciente</dt><dd>{item.patient_name} ({item.patient_code})</dd></div>
        <div><dt className="text-brand-mid">Médico</dt><dd>{item.doctor_name}</dd></div>
        <div><dt className="text-brand-mid">Estado</dt><dd>{label(item.status)}</dd></div>
        <div><dt className="text-brand-mid">Motivo</dt><dd>{item.reason}</dd></div>
      </dl>
      {closed ? null : (
        <div className="flex flex-wrap gap-2">
          {item.status === "PENDING" ? <Button onClick={() => void setStatus("CONFIRMED")}>Confirmar</Button> : null}
          {item.status === "CONFIRMED" ? <Button onClick={() => void setStatus("COMPLETED")}>Completar</Button> : null}
          <Button tone="danger" onClick={() => setCanceling(true)}>Cancelar cita</Button>
        </div>
      )}
      {canceling ? (
        <Modal title="Cancelar cita" onClose={() => setCanceling(false)}>
          <Field label="Motivo">
            <input className={control} value={reason} onChange={(event) => setReason(event.target.value)} />
          </Field>
          <div className="mt-4">
            <Button tone="danger" onClick={() => void cancel()}>Confirmar cancelación</Button>
          </div>
        </Modal>
      ) : null}
    </Card>
  );
}
