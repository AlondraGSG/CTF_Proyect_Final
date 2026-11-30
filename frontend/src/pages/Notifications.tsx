import { useEffect, useState } from "react";
import { api, errorText } from "../api";
import { Banner, Button, Card, Empty } from "../components/ui";
import { formatWhen } from "../format";
import type { Notice, Page } from "../types";

export function NotificationsPage() {
  const [items, setItems] = useState<Notice[]>([]);
  const [error, setError] = useState("");

  function load() {
    api.get<Page<Notice>>("/notifications", { params: { page: 1, page_size: 50 } })
      .then((response) => setItems(response.data.items))
      .catch((cause: unknown) => setError(errorText(cause)));
  }

  useEffect(() => {
    load();
  }, []);

  async function mark(id: string) {
    try {
      await api.patch(`/notifications/${id}/read`);
      load();
    } catch (cause) {
      setError(errorText(cause));
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Avisos</h1>
      {error ? <Banner tone="error">{error}</Banner> : null}
      {items.length === 0 ? <Empty>No tienes avisos.</Empty> : (
        <ul className="space-y-3">
          {items.map((item) => (
            <li key={item.id}>
              <Card>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="font-medium">{item.title}</p>
                    <p className="mt-1 text-sm text-brand-mid">{item.body}</p>
                    <p className="mt-2 text-xs text-brand-soft">{formatWhen(item.created_at)}</p>
                  </div>
                  {item.read_at ? (
                    <span className="text-xs text-brand-mid">Leído</span>
                  ) : (
                    <Button tone="ghost" onClick={() => void mark(item.id)}>Marcar leído</Button>
                  )}
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
