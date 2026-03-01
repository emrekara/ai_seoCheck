import { useEffect, useState } from "react";
import { getChanges, type ChangesResponse } from "../api";

interface Props {
  url: string;
}

export function ChangesReport({ url }: Props) {
  const [data, setData] = useState<ChangesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!url.trim()) return;
    let cancelled = false;
    getChanges(url.trim())
      .then((res) => { if (!cancelled) setData(res); })
      .catch((err) => { if (!cancelled) setError(err instanceof Error ? err.message : "Yüklenemedi."); });
    return () => { cancelled = true; };
  }, [url]);

  if (!url.trim()) return <p className="text-muted">URL girin.</p>;
  if (error) return <p className="status-error">Hata: {error}</p>;
  if (!data) return <p className="text-muted">Yükleniyor…</p>;

  return (
    <div className="mb-2">
      <p><strong>URL:</strong> {data.url}</p>
      {data.latest && (
        <p><strong>Son snapshot:</strong> {data.latest.captured_at} — title: {data.latest.title || "—"}, kelime: {data.latest.word_count ?? "—"}</p>
      )}
      {data.changes.length > 0 && (
        <div>
          <strong>Değişiklikler (önceki → son)</strong>
          <ul>{data.changes.map((c, i) => <li key={i}>{c.summary}</li>)}</ul>
        </div>
      )}
      {data.snapshots.length > 0 && data.changes.length === 0 && (
        <p className="text-muted">Henüz değişiklik yok (tek snapshot).</p>
      )}
      {data.snapshots.length === 0 && <p className="text-muted">Bu URL için snapshot yok.</p>}
    </div>
  );
}
