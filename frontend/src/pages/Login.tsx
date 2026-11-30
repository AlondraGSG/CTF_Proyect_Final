import { useState, type FormEvent } from "react";
import { Navigate } from "react-router-dom";
import { api, errorText } from "../api";
import { PASSWORD_HINT, accountPasswordError, officialEmailError } from "../accountRules";
import { useSession } from "../session";
import { Banner, Button, Field, Logo, control } from "../components/ui";

type Mode = "login" | "signup";

export function LoginPage() {
  const { account, login } = useSession();
  const [mode, setMode] = useState<Mode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<"DOCTOR" | "RECEPTIONIST">("RECEPTIONIST");
  const [specialty, setSpecialty] = useState("");
  const [licenseNumber, setLicenseNumber] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  if (account) {
    return <Navigate to="/app" replace />;
  }

  function switchMode(next: Mode) {
    setMode(next);
    setError("");
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      if (mode === "signup") {
        const emailError = officialEmailError(email);
        const passwordError = accountPasswordError(password);
        if (emailError || passwordError) {
          setError(emailError || passwordError);
          setPending(false);
          return;
        }
        await api.post("/auth/signup", {
          email,
          password,
          full_name: fullName,
          role,
          specialty: role === "DOCTOR" ? specialty : null,
          license_number: role === "DOCTOR" ? licenseNumber : null,
        });
      }
      await login(email, password);
    } catch (cause) {
      setError(errorText(cause));
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="grid min-h-screen bg-surface lg:grid-cols-2">
      <section className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-md">
          <img
            src="/assets/brand/login-illustration.jpg"
            alt="Ilustración de una consulta médica en tonos de la marca"
            className="mb-6 h-40 w-full rounded-2xl object-cover lg:hidden"
          />
          <Logo className="mb-6 h-28 w-auto" />
          <h1 className="text-3xl font-semibold">MediCore</h1>
          <p className="mt-2 text-sm leading-relaxed text-brand-mid">
            Clínica de demostración. Los datos son ficticios y no sustituyen una valoración médica.
          </p>
          <div className="mt-8 grid grid-cols-2 rounded-xl bg-brand-halo/70 p-1 text-sm font-medium">
            <button
              type="button"
              className={`rounded-lg px-3 py-2 ${mode === "login" ? "bg-white text-brand-primary" : "text-brand-mid"}`}
              onClick={() => switchMode("login")}
            >
              Entrar
            </button>
            <button
              type="button"
              className={`rounded-lg px-3 py-2 ${mode === "signup" ? "bg-white text-brand-primary" : "text-brand-mid"}`}
              onClick={() => switchMode("signup")}
            >
              Crear cuenta
            </button>
          </div>
          <form className="mt-6 space-y-4" onSubmit={(event) => void submit(event)}>
            {error ? <Banner tone="error">{error}</Banner> : null}
            {mode === "signup" ? (
              <>
                <Field label="Nombre">
                  <input className={control} value={fullName} onChange={(event) => setFullName(event.target.value)} required />
                </Field>
                <Field label="Rol">
                  <select
                    className={control}
                    value={role}
                    onChange={(event) => setRole(event.target.value as "DOCTOR" | "RECEPTIONIST")}
                  >
                    <option value="RECEPTIONIST">Recepción</option>
                    <option value="DOCTOR">Médico</option>
                  </select>
                </Field>
                {role === "DOCTOR" ? (
                  <>
                    <Field label="Especialidad">
                      <input className={control} value={specialty} onChange={(event) => setSpecialty(event.target.value)} required />
                    </Field>
                    <Field label="Cédula ficticia">
                      <input className={control} value={licenseNumber} onChange={(event) => setLicenseNumber(event.target.value)} required />
                    </Field>
                  </>
                ) : null}
              </>
            ) : null}
            <Field label="Correo">
              <input className={control} type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
            </Field>
            <Field label="Contraseña">
              <input
                className={control}
                type="password"
                minLength={mode === "signup" ? 8 : undefined}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </Field>
            {mode === "signup" ? (
              <p className="text-xs text-brand-mid">{PASSWORD_HINT}</p>
            ) : null}
            <Button type="submit" disabled={pending}>
              {pending ? "Un momento…" : mode === "login" ? "Entrar" : "Crear cuenta"}
            </Button>
          </form>
        </div>
      </section>
      <section className="relative hidden min-h-screen overflow-hidden bg-brand-halo lg:block">
        <img
          src="/assets/brand/login-illustration.jpg"
          alt="Ilustración de una consulta médica en tonos de la marca"
          className="h-full w-full object-cover"
        />
      </section>
    </main>
  );
}
