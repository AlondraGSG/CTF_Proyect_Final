import { useState, type FormEvent } from "react";
import { api, errorText } from "../api";
import { PASSWORD_HINT, accountPasswordError } from "../accountRules";
import { Banner, Button, Card, Field, control } from "../components/ui";
import { label } from "../format";
import { useSession } from "../session";

export function ProfilePage() {
  const { account, reload } = useSession();
  const [name, setName] = useState(account?.full_name ?? "");
  const [specialty, setSpecialty] = useState(account?.specialty ?? "");
  const [license, setLicense] = useState(account?.license_number ?? "");
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  if (!account) return null;

  async function saveProfile(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await api.patch(`/users/${account?.id}`, {
        full_name: name,
        specialty: account?.role === "DOCTOR" ? specialty : null,
        license_number: account?.role === "DOCTOR" ? license : null,
      });
      await reload();
      setMessage("Perfil actualizado.");
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  async function savePassword(event: FormEvent) {
    event.preventDefault();
    setError("");
    const passwordError = accountPasswordError(next);
    if (passwordError) {
      setError(passwordError);
      return;
    }
    try {
      await api.patch("/auth/password", { current_password: current, new_password: next });
      setCurrent("");
      setNext("");
      setMessage("Contraseña actualizada.");
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Perfil</h1>
      <p className="text-sm text-brand-mid">{account.email} · {label(account.role)}</p>
      {message ? <Banner tone="ok">{message}</Banner> : null}
      {error ? <Banner tone="error">{error}</Banner> : null}
      <Card>
        <form className="grid gap-3" onSubmit={(event) => void saveProfile(event)}>
          <Field label="Nombre"><input className={control} value={name} onChange={(event) => setName(event.target.value)} /></Field>
          {account.role === "DOCTOR" ? (
            <>
              <Field label="Especialidad"><input className={control} value={specialty} onChange={(event) => setSpecialty(event.target.value)} /></Field>
              <Field label="Cédula ficticia"><input className={control} value={license} onChange={(event) => setLicense(event.target.value)} /></Field>
            </>
          ) : null}
          <Button type="submit">Guardar perfil</Button>
        </form>
      </Card>
      <Card>
        <form className="grid gap-3" onSubmit={(event) => void savePassword(event)}>
          <Field label="Contraseña actual"><input className={control} type="password" value={current} onChange={(event) => setCurrent(event.target.value)} /></Field>
          <Field label="Contraseña nueva"><input className={control} type="password" value={next} onChange={(event) => setNext(event.target.value)} /></Field>
          <p className="text-xs text-brand-mid">{PASSWORD_HINT}</p>
          <Button type="submit">Cambiar contraseña</Button>
        </form>
      </Card>
    </div>
  );
}
