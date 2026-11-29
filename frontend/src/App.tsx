export function App() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-surface px-6 text-brand-ink">
      <section className="w-full max-w-xl text-center">
        <img
          src="/assets/brand/medicore-logo-original.jpg"
          alt="Logotipo oficial de MediCore"
          className="mx-auto mb-8 w-full max-w-md"
        />
        <p className="text-sm font-medium tracking-wide text-brand-mid">Fase 2</p>
        <h1 className="mt-2 text-3xl font-semibold">Esqueleto del proyecto</h1>
        <p className="mt-4 text-base leading-relaxed text-brand-mid">
          La estructura, la configuración y la documentación de diseño ya están en el
          repositorio. La operación de la clínica se construye en las fases siguientes.
        </p>
      </section>
    </main>
  );
}
