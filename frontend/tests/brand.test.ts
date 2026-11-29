import { describe, expect, it } from "vitest";
import { brand } from "../src/brand";

describe("paleta MediCore", () => {
  it("conserva los colores medidos del logotipo", () => {
    expect(brand.accent).toBe("#6A93A4");
    expect(brand.primary).toBe("#3D6577");
    expect(brand.primaryMid).toBe("#51768B");
    expect(brand.surface).toBe("#F4F8F8");
  });
});
