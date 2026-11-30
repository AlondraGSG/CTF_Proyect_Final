import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { api, errorText } from "../api";
import { canWriteNotes } from "../access";
import { Banner, Button, Card, Empty, Field, control } from "../components/ui";
import { formatWhen } from "../format";
import { useSession } from "../session";
import type { ClinicalEntry, Page, Patient, RecordMeta } from "../types";

export function RecordListPage() {
  const { account } = useSession();
  const [items, setItems] = useState<RecordMeta[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patientId, setPatientId] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  function load() {
    api.get<Page<RecordMeta>>("/medical-records", { params: { page: 1, page_size: 50 } })
      .then((response) => setItems(response.data.items))
      .catch((cause: unknown) => setError(errorText(cause)));
  }

  useEffect(() => {
    load();
    if (account && canWriteNotes(account.role)) {
      api.get<Page<Patient>>("/patients", { params: { page: 1, page_size: 50 } })
        .then((response) => {
          setPatients(response.data.items);
          setPatientId(response.data.items[0]?.id ?? "");
        })
        .catch(() => undefined);
    }
  }, [account]);

  async function openRecord(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await api.post("/medical-records", { patient_id: patientId });
      setMessage("Expediente abierto.");
      load();
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Expedientes</h1>
      <p className="text-sm text-brand-mid">
        Administración ve metadatos. El contenido clínico solo llega a un médico con concesión.
      </p>
      {message ? <Banner tone="ok">{message}</Banner> : null}
      {error ? <Banner tone="error">{error}</Banner> : null}
      {account && canWriteNotes(account.role) ? (
        <Card>
          <form className="flex flex-wrap items-end gap-3" onSubmit={(event) => void openRecord(event)}>
            <Field label="Paciente sin expediente">
              <select className={control} value={patientId} onChange={(event) => setPatientId(event.target.value)}>
                {patients.map((item) => <option key={item.id} value={item.id}>{item.full_name}</option>)}
              </select>
            </Field>
            <Button type="submit">Abrir expediente</Button>
          </form>
        </Card>
      ) : null}
      {items.length === 0 ? <Empty>No hay expedientes visibles para tu cuenta.</Empty> : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="text-brand-mid">
              <tr>
                <th className="px-4 py-3 font-medium">Paciente</th>
                <th className="px-4 py-3 font-medium">Código</th>
                <th className="px-4 py-3 font-medium">Entradas</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id} className="border-t border-brand-halo">
                  <td className="px-4 py-3">
                    <Link className="text-brand-primary" to={`/app/expedientes/${item.id}`}>{item.patient_name}</Link>
                  </td>
                  <td className="px-4 py-3">{item.patient_code}</td>
                  <td className="px-4 py-3">{item.entry_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

export function RecordDetailPage() {
  const { id = "" } = useParams();
  const { account } = useSession();
  const [record, setRecord] = useState<RecordMeta | null>(null);
  const [entries, setEntries] = useState<ClinicalEntry[] | null>(null);
  const [note, setNote] = useState("");
  const [symptom, setSymptom] = useState("");
  const [diagnosis, setDiagnosis] = useState("");
  const [doctorId, setDoctorId] = useState("");
  const [level, setLevel] = useState("READ");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    api.get<RecordMeta>(`/medical-records/${id}`).then((response) => setRecord(response.data)).catch((cause: unknown) => setError(errorText(cause)));
    if (account?.role === "DOCTOR") {
      api.get<{ items: ClinicalEntry[] }>(`/medical-records/${id}/entries`)
        .then((response) => setEntries(response.data.items))
        .catch((cause: unknown) => setError(errorText(cause)));
    }
  }, [account?.role, id]);

  async function addEntry(event: FormEvent) {
    event.preventDefault();
    try {
      await api.post(`/medical-records/${id}/entries`, {
        note,
        symptoms: symptom ? [symptom] : [],
        diagnoses: diagnosis ? [diagnosis] : [],
      });
      const response = await api.get<{ items: ClinicalEntry[] }>(`/medical-records/${id}/entries`);
      setEntries(response.data.items);
      setNote("");
      setMessage("Nota registrada.");
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  async function grant(event: FormEvent) {
    event.preventDefault();
    try {
      await api.post(`/medical-records/${id}/access`, { doctor_id: doctorId, level });
      setMessage("Acceso concedido.");
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  if (!record && error) return <Banner tone="error">{error}</Banner>;
  if (!record) return <p className="text-sm text-brand-mid">Cargando…</p>;

  return (
    <div className="space-y-4">
      <Card>
        <p className="text-sm text-brand-mid">{record.patient_code}</p>
        <h1 className="text-2xl font-semibold">{record.patient_name}</h1>
        <p className="mt-2 text-sm text-brand-mid">{record.entry_count} entradas registradas.</p>
        {account?.role === "ADMIN" ? (
          <p className="mt-3 text-sm">El administrador no recibe notas, síntomas ni diagnósticos.</p>
        ) : null}
      </Card>
      {message ? <Banner tone="ok">{message}</Banner> : null}
      {error ? <Banner tone="error">{error}</Banner> : null}
      {account?.role === "DOCTOR" ? (
        <Card>
          <h2 className="font-medium">Notas</h2>
          {entries && entries.length === 0 ? <Empty>Este expediente todavía no tiene notas.</Empty> : null}
          <ul className="mt-3 space-y-3 text-sm">
            {entries?.map((entry) => (
              <li key={entry.id} className="rounded-xl bg-surface p-3">
                <p>{entry.note}</p>
                <p className="mt-2 text-brand-mid">{formatWhen(entry.created_at)}</p>
              </li>
            ))}
          </ul>
          {canWriteNotes(account.role) ? (
            <form className="mt-4 space-y-3" onSubmit={(event) => void addEntry(event)}>
              <Field label="Nota"><textarea className={control} value={note} onChange={(event) => setNote(event.target.value)} /></Field>
              <Field label="Síntoma"><input className={control} value={symptom} onChange={(event) => setSymptom(event.target.value)} /></Field>
              <Field label="Diagnóstico"><input className={control} value={diagnosis} onChange={(event) => setDiagnosis(event.target.value)} /></Field>
              <Button type="submit">Añadir nota</Button>
            </form>
          ) : null}
        </Card>
      ) : null}
      {account && (account.role === "ADMIN" || account.role === "DOCTOR") ? (
        <Card>
          <h2 className="font-medium">Conceder acceso</h2>
          <form className="mt-3 grid gap-3 sm:grid-cols-2" onSubmit={(event) => void grant(event)}>
            <Field label="Identificador del médico">
              <input className={control} value={doctorId} onChange={(event) => setDoctorId(event.target.value)} />
            </Field>
            <Field label="Nivel">
              <select className={control} value={level} onChange={(event) => setLevel(event.target.value)}>
                <option value="READ">Lectura</option>
                <option value="WRITE">Escritura</option>
              </select>
            </Field>
            <Button type="submit">Conceder</Button>
          </form>
        </Card>
      ) : null}
    </div>
  );
}
