import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";

const ACCESS = "medicore.access";
const REFRESH = "medicore.refresh";

export const api = axios.create({ baseURL: "/api" });

export function readTokens(): { access: string; refresh: string } {
  return {
    access: localStorage.getItem(ACCESS) ?? "",
    refresh: localStorage.getItem(REFRESH) ?? "",
  };
}

export function writeTokens(access: string, refresh: string): void {
  localStorage.setItem(ACCESS, access);
  localStorage.setItem(REFRESH, refresh);
}

export function clearTokens(): void {
  localStorage.removeItem(ACCESS);
  localStorage.removeItem(REFRESH);
}

api.interceptors.request.use((config) => {
  const access = localStorage.getItem(ACCESS);
  if (access) {
    config.headers.Authorization = `Bearer ${access}`;
  }
  return config;
});

let refreshing: Promise<string> | null = null;

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as
      | (InternalAxiosRequestConfig & { retried?: boolean })
      | undefined;
    const url = config?.url ?? "";
    const skip =
      url.includes("/auth/login") ||
      url.includes("/auth/signup") ||
      url.includes("/auth/refresh") ||
      url.includes("/auth/logout");
    if (error.response?.status !== 401 || !config || config.retried || skip) {
      throw error;
    }
    const refresh = localStorage.getItem(REFRESH);
    if (!refresh) {
      throw error;
    }
    config.retried = true;
    try {
      refreshing ??= axios
        .post("/api/auth/refresh", { refresh_token: refresh })
        .then((response) => {
          const access = String(response.data.access_token);
          writeTokens(access, String(response.data.refresh_token));
          return access;
        })
        .finally(() => {
          refreshing = null;
        });
      const access = await refreshing;
      config.headers.Authorization = `Bearer ${access}`;
      return api.request(config);
    } catch (refreshError) {
      clearTokens();
      window.dispatchEvent(new Event("medicore-session-lost"));
      throw refreshError;
    }
  },
);

type ProblemBody = {
  detail?: string;
  errors?: { msg: string }[];
};

export function errorText(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return "No se pudo completar la operación.";
  }
  const data = error.response?.data as ProblemBody | undefined;
  if (data?.errors?.length) {
    return data.errors.map((item) => item.msg).join(" ");
  }
  if (typeof data?.detail === "string" && data.detail) {
    return data.detail;
  }
  if (!error.response) {
    return "Los servicios no respondieron. Comprueba que las API locales estén en marcha.";
  }
  return "No se pudo completar la operación.";
}
