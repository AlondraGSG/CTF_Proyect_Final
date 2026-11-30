import type { ReactNode } from "react";

export function Logo({ className = "h-16 w-auto" }: { className?: string }) {
  return (
    <img
      src="/assets/brand/medicore-logo.png"
      alt="Símbolo de MediCore"
      className={className}
    />
  );
}

export function Splash() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-surface">
      <div className="animate-rise text-center">
        <Logo className="mx-auto h-28 w-auto" />
        <p className="mt-4 text-sm tracking-wide text-brand-mid">Preparando la clínica</p>
      </div>
    </div>
  );
}

export function Banner({
  tone,
  children,
}: {
  tone: "ok" | "error";
  children: ReactNode;
}) {
  const color =
    tone === "ok" ? "bg-[#e7f4ef] text-[#1f5c4e]" : "bg-[#f8ecee] text-[#8d3038]";
  return <p className={`rounded-xl px-4 py-3 text-sm ${color}`}>{children}</p>;
}

export function Field({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <label className="block text-sm text-brand-ink">
      <span className="mb-1 block font-medium">{label}</span>
      {children}
    </label>
  );
}

export const control =
  "w-full rounded-xl border border-brand-halo bg-white px-3 py-2 text-brand-ink outline-none focus:border-brand-accent";

export function Button({
  children,
  tone = "primary",
  type = "button",
  disabled,
  onClick,
}: {
  children: ReactNode;
  tone?: "primary" | "ghost" | "danger";
  type?: "button" | "submit";
  disabled?: boolean;
  onClick?: () => void;
}) {
  const styles = {
    primary: "bg-brand-primary text-white hover:bg-brand-mid",
    ghost: "bg-white text-brand-primary ring-1 ring-brand-halo hover:bg-brand-halo/40",
    danger: "bg-[#B4454E] text-white hover:bg-[#93343c]",
  }[tone];
  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={`rounded-xl px-4 py-2 text-sm font-medium transition disabled:opacity-60 ${styles}`}
    >
      {children}
    </button>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-2xl bg-white p-5 shadow-sm shadow-brand-primary/5 ${className}`}>
      {children}
    </section>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="rounded-xl bg-surface px-4 py-8 text-center text-sm text-brand-mid">{children}</p>;
}

export function Modal({
  title,
  children,
  onClose,
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
}) {
  return (
    <div className="fixed inset-0 z-20 flex items-end justify-center bg-brand-ink/40 p-4 sm:items-center">
      <div className="w-full max-w-md rounded-2xl bg-white p-5 shadow-lg">
        <div className="mb-4 flex items-start justify-between gap-4">
          <h2 className="text-lg font-semibold">{title}</h2>
          <button type="button" className="text-sm text-brand-mid" onClick={onClose}>
            Cerrar
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
