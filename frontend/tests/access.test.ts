import { describe, expect, it } from "vitest";
import { canOpen, canSchedule, canWriteNotes, canWritePatients } from "../src/access";
import { dayBars, statusSlices } from "../src/charts";

describe("permisos de la interfaz", () => {
  it("oculta expedientes a recepción y usuarios al médico", () => {
    expect(canOpen("RECEPTIONIST", "records")).toBe(false);
    expect(canOpen("RECEPTIONIST", "patients")).toBe(true);
    expect(canOpen("DOCTOR", "users")).toBe(false);
    expect(canOpen("DOCTOR", "records")).toBe(true);
    expect(canOpen("ADMIN", "users")).toBe(true);
  });

  it("reserva el alta de pacientes y citas al personal de agenda", () => {
    expect(canWritePatients("DOCTOR")).toBe(false);
    expect(canSchedule("RECEPTIONIST")).toBe(true);
    expect(canWriteNotes("DOCTOR")).toBe(true);
    expect(canWriteNotes("ADMIN")).toBe(false);
  });
});

describe("gráficas", () => {
  it("usa los conteos devueltos por la API", () => {
    expect(statusSlices({ PENDING: 2, COMPLETED: 1 }).map((item) => item.value)).toEqual([
      2, 0, 1, 0,
    ]);
    expect(dayBars(["2026-11-30", "2026-11-30", "2026-12-01"])).toEqual([
      { day: "2026-11-30", citas: 2 },
      { day: "2026-12-01", citas: 1 },
    ]);
  });
});
