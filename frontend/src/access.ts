import type { Role } from "./types";

export type Area =
  | "dashboard"
  | "patients"
  | "doctors"
  | "appointments"
  | "records"
  | "notifications"
  | "users"
  | "profile";

const hidden: Record<Role, Area[]> = {
  ADMIN: [],
  DOCTOR: ["doctors", "users"],
  RECEPTIONIST: ["doctors", "users", "records"],
};

export function canOpen(role: Role, area: Area): boolean {
  return !hidden[role].includes(area);
}

export function canWritePatients(role: Role): boolean {
  return role === "ADMIN" || role === "RECEPTIONIST";
}

export function canSchedule(role: Role): boolean {
  return role === "ADMIN" || role === "RECEPTIONIST";
}

export function canWriteNotes(role: Role): boolean {
  return role === "DOCTOR";
}
