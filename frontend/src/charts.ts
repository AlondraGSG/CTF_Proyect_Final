export type Slice = { name: string; value: number; fill: string };

const ORDER = [
  ["PENDING", "Pendientes", "#C48A2A"],
  ["CONFIRMED", "Confirmadas", "#51768B"],
  ["COMPLETED", "Completadas", "#2F7D6D"],
  ["CANCELLED", "Canceladas", "#B4454E"],
] as const;

export function statusSlices(byStatus: Record<string, number> | undefined): Slice[] {
  const counts = byStatus ?? {};
  return ORDER.map(([key, name, fill]) => ({
    name,
    value: counts[key] ?? 0,
    fill,
  }));
}

export function dayBars(days: string[]): { day: string; citas: number }[] {
  const counts = new Map<string, number>();
  for (const day of days) {
    counts.set(day, (counts.get(day) ?? 0) + 1);
  }
  return [...counts.entries()]
    .sort(([left], [right]) => left.localeCompare(right))
    .map(([day, citas]) => ({ day, citas }));
}
