import { Link } from "react-router-dom";
import { Logo } from "../components/ui";

export function ForbiddenPage() {
  return (
    <section className="mx-auto max-w-lg py-16 text-center">
      <h1 className="text-2xl font-semibold">Acceso denegado</h1>
      <p className="mt-3 text-sm text-brand-mid">Tu rol no abre esta sección. El servicio también rechaza la llamada.</p>
      <Link className="mt-6 inline-block text-sm text-brand-primary" to="/app">Volver al inicio</Link>
    </section>
  );
}

export function NotFoundPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-surface px-6">
      <section className="max-w-md text-center">
        <Logo className="mx-auto h-24 w-auto" />
        <h1 className="mt-6 text-3xl font-semibold">Página no encontrada</h1>
        <p className="mt-3 text-sm text-brand-mid">Esa ruta no forma parte de MediCore.</p>
        <Link className="mt-6 inline-block text-sm text-brand-primary" to="/app">Ir al inicio</Link>
      </section>
    </main>
  );
}
