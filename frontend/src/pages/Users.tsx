import { useEffect, useState, type FormEvent } from "react";
import { api, errorText } from "../api";
import { PASSWORD_HINT, accountPasswordError, officialEmailError } from "../accountRules";
import { Banner, Button, Card, Empty, Field, control } from "../components/ui";
import { label } from "../format";
import type { Account, Page } from "../types";

export function DoctorsPage() {
  const [items, setItems] = useState<Account[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get<Page<Account>>("/users", { params: { role: "DOCTOR", page: 1, page_size: 50 } })
      .then((response) => setItems(response.data.items))
      .catch((cause: unknown) => setError(errorText(cause)));
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Médicos</h1>
      {error ? <Banner tone="error">{error}</Banner> : null}
      {items.length === 0 ? <Empty>No hay médicos registrados.</Empty> : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="text-brand-mid">
              <tr>
                <th className="px-4 py-3 font-medium">Nombre</th>
                <th className="px-4 py-3 font-medium">Especialidad</th>
                <th className="px-4 py-3 font-medium">Cédula</th>
                <th className="px-4 py-3 font-medium">Estado</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id} className="border-t border-brand-halo">
                  <td className="px-4 py-3">{item.full_name}</td>
                  <td className="px-4 py-3">{item.specialty}</td>
                  <td className="px-4 py-3">{item.license_number}</td>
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

export function UsersPage() {
  const [items, setItems] = useState<Account[]>([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [form, setForm] = useState({
    email: "",
    password: "Medicore-Nueva-2026",
    full_name: "",
    role: "RECEPTIONIST",
    specialty: "",
    license_number: "",
  });

  function load() {
    api.get<Page<Account>>("/users", { params: { page: 1, page_size: 50 } })
      .then((response) => setItems(response.data.items))
      .catch((cause: unknown) => setError(errorText(cause)));
  }

  useEffect(() => {
    load();
  }, []);

  async function register(event: FormEvent) {
    event.preventDefault();
    setError("");
    const emailError = officialEmailError(form.email);
    const passwordError = accountPasswordError(form.password);
    if (emailError || passwordError) {
      setError(emailError || passwordError);
      return;
    }
    try {
      await api.post("/auth/register", {
        ...form,
        specialty: form.role === "DOCTOR" ? form.specialty : null,
        license_number: form.role === "DOCTOR" ? form.license_number : null,
      });
      setMessage("Cuenta creada.");
      load();
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  async function toggle(item: Account) {
    if (!window.confirm("¿Confirmas el cambio de estado de la cuenta?")) return;
    try {
      await api.patch(`/users/${item.id}`, { status: item.status === "ACTIVE" ? "INACTIVE" : "ACTIVE" });
      load();
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Usuarios</h1>
      {message ? <Banner tone="ok">{message}</Banner> : null}
      {error ? <Banner tone="error">{error}</Banner> : null}
      <Card>
        <h2 className="font-medium">Nueva cuenta</h2>
        <form className="mt-3 grid gap-3 sm:grid-cols-2" onSubmit={(event) => void register(event)}>
          <Field label="Nombre"><input className={control} value={form.full_name} onChange={(event) => setForm({ ...form, full_name: event.target.value })} /></Field>
          <Field label="Correo"><input className={control} value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} /></Field>
          <Field label="Contraseña"><input className={control} type="password" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} /></Field>
          <Field label="Rol">
            <select className={control} value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })}>
              <option value="ADMIN">Administración</option>
              <option value="DOCTOR">Médico</option>
              <option value="RECEPTIONIST">Recepción</option>
            </select>
          </Field>
          {form.role === "DOCTOR" ? (
            <>
              <Field label="Especialidad"><input className={control} value={form.specialty} onChange={(event) => setForm({ ...form, specialty: event.target.value })} /></Field>
              <Field label="Cédula ficticia"><input className={control} value={form.license_number} onChange={(event) => setForm({ ...form, license_number: event.target.value })} /></Field>
            </>
          ) : null}
          <Button type="submit">Registrar</Button>
          <p className="text-xs text-brand-mid sm:col-span-2">{PASSWORD_HINT} El correo tiene que ser de un dominio oficial, como Gmail u Outlook.</p>
        </form>
      </Card>
      {items.length === 0 ? <Empty>No hay cuentas.</Empty> : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="text-brand-mid">
              <tr>
                <th className="px-4 py-3 font-medium">Nombre</th>
                <th className="px-4 py-3 font-medium">Correo</th>
                <th className="px-4 py-3 font-medium">Rol</th>
                <th className="px-4 py-3 font-medium">Estado</th>
                <th className="px-4 py-3 font-medium" />
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id} className="border-t border-brand-halo">
                  <td className="px-4 py-3">{item.full_name}</td>
                  <td className="px-4 py-3">{item.email}</td>
                  <td className="px-4 py-3">{label(item.role)}</td>
                  <td className="px-4 py-3">{label(item.status)}</td>
                  <td className="px-4 py-3">
                    <Button tone="ghost" onClick={() => void toggle(item)}>
                      {item.status === "ACTIVE" ? "Desactivar" : "Activar"}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
