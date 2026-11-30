const OFFICIAL_EMAIL_DOMAINS = new Set([
  "gmail.com",
  "googlemail.com",
  "outlook.com",
  "outlook.es",
  "outlook.com.mx",
  "hotmail.com",
  "hotmail.es",
  "hotmail.com.mx",
  "live.com",
  "live.com.mx",
  "msn.com",
  "yahoo.com",
  "yahoo.es",
  "yahoo.com.mx",
  "icloud.com",
  "me.com",
  "mac.com",
  "proton.me",
  "protonmail.com",
  "aol.com",
  "gmx.com",
  "gmx.es",
  "zoho.com",
  "mail.com",
]);

export const PASSWORD_HINT =
  "Mínimo 8 caracteres, con una minúscula, una mayúscula, un número, un carácter especial y sin números seguidos, como 12 o 21.";

export function officialEmailError(value: string): string {
  const text = value.trim().toLowerCase();
  const parts = text.split("@");
  if (parts.length !== 2 || !parts[0] || !OFFICIAL_EMAIL_DOMAINS.has(parts[1])) {
    return "Usa un correo de un dominio oficial, como Gmail u Outlook.";
  }
  return "";
}

export function accountPasswordError(value: string): string {
  if (value.length < 8 || value.length > 128) {
    return "La contraseña debe tener entre 8 y 128 caracteres.";
  }
  if (!/[a-z]/.test(value)) return "La contraseña necesita una minúscula.";
  if (!/[A-Z]/.test(value)) return "La contraseña necesita una mayúscula.";
  if (!/\d/.test(value)) return "La contraseña necesita un número.";
  if (!/[^A-Za-z0-9]/.test(value)) return "La contraseña necesita un carácter especial.";
  for (let index = 1; index < value.length; index += 1) {
    const previous = value[index - 1];
    const current = value[index];
    if (/\d/.test(previous) && /\d/.test(current) && Math.abs(Number(previous) - Number(current)) === 1) {
      return "La contraseña no puede tener números continuos, como 12 o 21.";
    }
  }
  return "";
}
