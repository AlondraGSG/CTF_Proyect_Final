import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, errorText } from "../api";
import { canWritePatients } from "../access";
import { Banner, Button, Card, Empty, Field, control } from "../components/ui";
import { label } from "../format";
import { useSession } from "../session";
import type { Page, Patient } from "../types";

const empty = {
  given_name: "",
  family_name: "",
  birth_date: "1990-01-15",
  sex: "UNSPECIFIED",
  phone: "",
  email: "",
  address: "",
};

export function PatientListPage() {
  const { account } = useSession();
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<Patient[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");

  function load(search: string) {
    const request = search.trim().length >= 2
      ? api.get<Page<Patient>>("/patients/search", { params: { q: search.trim(), page: 1, page_size: 20 } })
      : api.get<Page<Patient>>("/patients", { params: { page: 1, page_size: 20 } });
    request
      .then((response) => {
        setItems(response.data.items);
        setTotal(response.data.total);
      })
      .catch((cause: unknown) => setError(errorText(cause)));
  }

  useEffect(() => {
    load("");
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Pacientes</h1>
          <p className="text-sm text-brand-mid">{total} en el resultado.</p>
        </div>
        {account && canWritePatients(account.role) ? (
          <Link to="/app/pacientes/nuevo">
            <Button>Registrar</Button>
          </Link>
        ) : null}
      </div>
      {error ? <Banner tone="error">{error}</Banner> : null}
      <form
        className="flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          load(query);
        }}
      >
        <input
          className={control}
          placeholder="Buscar por nombre o código"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <Button type="submit">Buscar</Button>
      </form>
      {items.length === 0 ? (
        <Empty>No hay pacientes para mostrar.</Empty>
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="text-brand-mid">
              <tr>
                <th className="px-4 py-3 font-medium">Código</th>
                <th className="px-4 py-3 font-medium">Nombre</th>
                <th className="px-4 py-3 font-medium">Teléfono</th>
                <th className="px-4 py-3 font-medium">Estado</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id} className="border-t border-brand-halo">
                  <td className="px-4 py-3">{item.code}</td>
                  <td className="px-4 py-3">
                    <Link className="text-brand-primary" to={`/app/pacientes/${item.id}`}>
                      {item.full_name}
                    </Link>
                  </td>
                  <td className="px-4 py-3">{item.phone}</td>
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

export function PatientFormPage() {
  const navigate = useNavigate();
  const { account } = useSession();
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");

  if (account && !canWritePatients(account.role)) {
    return <Banner tone="error">Tu rol no registra pacientes.</Banner>;
  }

  function update(name: keyof typeof empty, value: string) {
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const response = await api.post<Patient>("/patients", {
        ...form,
        email: form.email || null,
      });
      navigate(`/app/pacientes/${response.data.id}`);
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  return (
    <Card>
      <h1 className="text-2xl font-semibold">Registrar paciente</h1>
      <form className="mt-4 grid gap-4 sm:grid-cols-2" onSubmit={(event) => void submit(event)}>
        {error ? <div className="sm:col-span-2"><Banner tone="error">{error}</Banner></div> : null}
        <Field label="Nombre"><input className={control} value={form.given_name} onChange={(event) => update("given_name", event.target.value)} /></Field>
        <Field label="Apellidos"><input className={control} value={form.family_name} onChange={(event) => update("family_name", event.target.value)} /></Field>
        <Field label="Nacimiento"><input className={control} type="date" value={form.birth_date} onChange={(event) => update("birth_date", event.target.value)} /></Field>
        <Field label="Sexo">
          <select className={control} value={form.sex} onChange={(event) => update("sex", event.target.value)}>
            <option value="FEMALE">Femenino</option>
            <option value="MALE">Masculino</option>
            <option value="UNSPECIFIED">No especificado</option>
          </select>
        </Field>
        <Field label="Teléfono"><input className={control} value={form.phone} onChange={(event) => update("phone", event.target.value)} /></Field>
        <Field label="Correo"><input className={control} value={form.email} onChange={(event) => update("email", event.target.value)} /></Field>
        <div className="sm:col-span-2">
          <Field label="Dirección"><input className={control} value={form.address} onChange={(event) => update("address", event.target.value)} /></Field>
        </div>
        <Button type="submit">Guardar</Button>
      </form>
    </Card>
  );
}

export function PatientDetailPage() {
  const { id = "" } = useParams();
  const { account } = useSession();
  const [patient, setPatient] = useState<Patient | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    api.get<Patient>(`/patients/${id}`).then((response) => setPatient(response.data)).catch((cause: unknown) => setError(errorText(cause)));
  }, [id]);

  async function setStatus(status: "ACTIVE" | "INACTIVE") {
    if (!patient || !window.confirm("¿Confirmas el cambio de estado?")) return;
    try {
      const response = await api.patch<Patient>(`/patients/${patient.id}/status`, { status });
      setPatient(response.data);
      setMessage("Estado actualizado.");
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  if (error && !patient) return <Banner tone="error">{error}</Banner>;
  if (!patient) return <p className="text-sm text-brand-mid">Cargando…</p>;

  return (
    <Card className="space-y-3">
      <p className="text-sm text-brand-mid">{patient.code}</p>
      <h1 className="text-2xl font-semibold">{patient.full_name}</h1>
      {message ? <Banner tone="ok">{message}</Banner> : null}
      {error ? <Banner tone="error">{error}</Banner> : null}
      <dl className="grid gap-2 text-sm sm:grid-cols-2">
        <div><dt className="text-brand-mid">Nacimiento</dt><dd>{patient.birth_date}</dd></div>
        <div><dt className="text-brand-mid">Sexo</dt><dd>{label(patient.sex)}</dd></div>
        <div><dt className="text-brand-mid">Teléfono</dt><dd>{patient.phone}</dd></div>
        <div><dt className="text-brand-mid">Correo</dt><dd>{patient.email || "Sin correo"}</dd></div>
        <div className="sm:col-span-2"><dt className="text-brand-mid">Dirección</dt><dd>{patient.address}</dd></div>
        <div><dt className="text-brand-mid">Estado</dt><dd>{label(patient.status)}</dd></div>
      </dl>
      {account && canWritePatients(account.role) ? (
        <div className="flex gap-2">
          <Button tone="ghost" onClick={() => void setStatus(patient.status === "ACTIVE" ? "INACTIVE" : "ACTIVE")}>
            {patient.status === "ACTIVE" ? "Marcar inactivo" : "Reactivar"}
          </Button>
        </div>
      ) : null}
    </Card>
  );
}
