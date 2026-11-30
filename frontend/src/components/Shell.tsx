import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { canOpen, type Area } from "../access";
import { label } from "../format";
import { useSession } from "../session";
import type { Role } from "../types";
import { Logo } from "./ui";

const links: { area: Area; to: string; title: string }[] = [
  { area: "dashboard", to: "/app", title: "Inicio" },
  { area: "patients", to: "/app/pacientes", title: "Pacientes" },
  { area: "doctors", to: "/app/medicos", title: "Médicos" },
  { area: "appointments", to: "/app/citas", title: "Citas" },
  { area: "records", to: "/app/expedientes", title: "Expedientes" },
  { area: "notifications", to: "/app/avisos", title: "Avisos" },
  { area: "users", to: "/app/usuarios", title: "Usuarios" },
  { area: "profile", to: "/app/perfil", title: "Perfil" },
];

export function Shell({ children }: { children: ReactNode }) {
  const { account, logout } = useSession();
  const role = account?.role ?? "RECEPTIONIST";
  const visible = links.filter((item) => canOpen(role as Role, item.area));

  return (
    <div className="min-h-screen bg-surface text-brand-ink md:grid md:grid-cols-[240px_1fr]">
      <aside className="border-b border-brand-halo bg-white md:min-h-screen md:border-b-0 md:border-r">
        <div className="flex items-center gap-3 px-4 py-4">
          <Logo className="h-12 w-auto" />
          <div>
            <p className="text-sm font-semibold">MediCore</p>
            <p className="text-xs text-brand-mid">{label(role)}</p>
          </div>
        </div>
        <nav className="flex gap-2 overflow-x-auto px-3 pb-3 md:block md:space-y-1 md:px-3">
          {visible.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/app"}
              className={({ isActive }) =>
                `block whitespace-nowrap rounded-xl px-3 py-2 text-sm ${
                  isActive ? "bg-brand-halo font-medium text-brand-primary" : "text-brand-mid"
                }`
              }
            >
              {item.title}
            </NavLink>
          ))}
        </nav>
        <div className="hidden px-4 py-4 md:block">
          <p className="truncate text-sm">{account?.full_name}</p>
          <button type="button" className="mt-2 text-sm text-brand-primary" onClick={() => void logout()}>
            Cerrar sesión
          </button>
        </div>
      </aside>
      <div>
        <header className="flex items-center justify-between border-b border-brand-halo bg-white px-4 py-3 md:hidden">
          <p className="truncate text-sm">{account?.full_name}</p>
          <button type="button" className="text-sm text-brand-primary" onClick={() => void logout()}>
            Salir
          </button>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-6">{children}</main>
      </div>
    </div>
  );
}
