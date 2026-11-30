const ZONE = "America/Mexico_City";

export function formatWhen(iso: string): string {
  return new Intl.DateTimeFormat("es-MX", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: ZONE,
  }).format(new Date(iso));
}

export function clinicDay(iso: string): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date(iso));
}

export function todayClinic(): string {
  return clinicDay(new Date().toISOString());
}

export function withClinicOffset(localValue: string): string {
  return `${localValue}:00-06:00`;
}

const STATUS: Record<string, string> = {
  PENDING: "Pendiente",
  CONFIRMED: "Confirmada",
  COMPLETED: "Completada",
  CANCELLED: "Cancelada",
  ACTIVE: "Activo",
  INACTIVE: "Inactivo",
  OPEN: "Abierto",
  FEMALE: "Femenino",
  MALE: "Masculino",
  UNSPECIFIED: "No especificado",
  ADMIN: "Administración",
  DOCTOR: "Médico",
  RECEPTIONIST: "Recepción",
};

export function label(value: string): string {
  return STATUS[value] ?? value;
}
