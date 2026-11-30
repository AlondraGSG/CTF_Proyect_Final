import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, clearTokens, readTokens, writeTokens } from "./api";
import type { Account } from "./types";

type SessionValue = {
  account: Account | null;
  ready: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  reload: () => Promise<void>;
};

const SessionContext = createContext<SessionValue | null>(null);

async function loadMe(): Promise<Account> {
  const response = await api.get<Account>("/auth/me");
  return response.data;
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [account, setAccount] = useState<Account | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const tokens = readTokens();
    if (!tokens.access) {
      setReady(true);
      return;
    }
    loadMe()
      .then(setAccount)
      .catch(() => {
        clearTokens();
        setAccount(null);
      })
      .finally(() => setReady(true));
  }, []);

  useEffect(() => {
    const lost = () => {
      clearTokens();
      setAccount(null);
    };
    window.addEventListener("medicore-session-lost", lost);
    return () => window.removeEventListener("medicore-session-lost", lost);
  }, []);

  const value = useMemo<SessionValue>(
    () => ({
      account,
      ready,
      async login(email: string, password: string) {
        const body = new URLSearchParams({ username: email, password });
        const response = await api.post("/auth/login", body);
        writeTokens(String(response.data.access_token), String(response.data.refresh_token));
        setAccount(await loadMe());
      },
      async logout() {
        const refresh = readTokens().refresh;
        try {
          await api.post("/auth/logout", { refresh_token: refresh || null });
        } finally {
          clearTokens();
          setAccount(null);
        }
      },
      async reload() {
        setAccount(await loadMe());
      },
    }),
    [account, ready],
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionValue {
  const value = useContext(SessionContext);
  if (!value) {
    throw new Error("La sesión no está disponible.");
  }
  return value;
}
