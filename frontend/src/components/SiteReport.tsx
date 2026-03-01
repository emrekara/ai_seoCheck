import { useEffect, useRef, useState } from "react";
import { getSiteAnalysis, type SiteJobResponse } from "../api";

interface Props {
  jobId: number;
}

const POLL_INTERVAL_MS = 3000;

export function SiteReport({ jobId }: Props) {
  const [data, setData] = useState<SiteJobResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const effectVersionRef = useRef(0);

  useEffect(() => {
    effectVersionRef.current += 1;
    const myVersion = effectVersionRef.current;
    let cancelled = false;
    let timeoutId: ReturnType<typeof setTimeout> | null = null;
    async function poll() {
      try {
        const res = await getSiteAnalysis(jobId);
        if (cancelled || myVersion !== effectVersionRef.current) return;
        setData(res);
        if (res.status === "completed" || res.status === "failed") return;
        timeoutId = setTimeout(poll, POLL_INTERVAL_MS);
      } catch (err) {
        if (!cancelled && myVersion === effectVersionRef.current) setError(err instanceof Error ? err.message : "Yüklenemedi.");
      }
    }
    const deferredId = setTimeout(() => {
      if (myVersion !== effectVersionRef.current) return;
      poll();
    }, 0);
    return () => {
      cancelled = true;
      clearTimeout(deferredId);
      if (timeoutId !== null) clearTimeout(timeoutId);
    };
  }, [jobId]);

  if (error) return <p className="status-error">Hata: {error}</p>;
  if (!data) return <p className="text-muted">Yükleniyor…</p>;

  const statusClass = data.status === "completed" ? "status-ok" : data.status === "failed" ? "status-error" : "status-pending";
  return (
    <div className="mb-2">
      <p><strong>Durum:</strong> <span className={statusClass}>{data.status}</span> {data.status === "running" && "(Analiz sürüyor…)"}</p>
      {data.error_message && <p className="status-error">{data.error_message}</p>}
      {data.status === "completed" && data.result && (
        <div>
          {data.result.single_page_mode && (
            <p className="text-muted" style={{ fontSize: "0.9rem" }}><strong>Tek sayfa analizi</strong> — Sadece verilen URL incelendi.</p>
          )}
          {data.result.summary && (
            <p>Skor: {data.result.summary.score ?? "—"} | Sorun sayısı: {data.result.summary.issues_count ?? 0} | Eksiklik olan sayfa: {data.result.summary.pages_with_issues_count ?? 0}</p>
          )}
          {data.result.issues && data.result.issues.length > 0 && (
            <div className="mb-2">
              <strong>Eksiklikler / Sorunlar (özet)</strong>
              <ul>{data.result.issues.map((i, idx) => <li key={idx}>{i}</li>)}</ul>
            </div>
          )}
          {data.result.pages_with_issues && data.result.pages_with_issues.length > 0 && (
            <div className="mb-2">
              <strong>Sayfa bazında eksiklikler — Bu sayfada şunlar eksik</strong>
              <p className="text-muted" style={{ fontSize: "0.9rem" }}>Her sayfa için nokta atışı eksik ve öneri listesi.</p>
              <div style={{ maxHeight: "420px", overflow: "auto" }}>
                {data.result.pages_with_issues.map((page, idx) => (
                  <div key={idx} className="card mb-1" style={{ padding: "0.75rem" }}>
                    <div><strong>{page.path || page.url}</strong></div>
                    {page.title && <div style={{ fontSize: "0.9rem", color: "#555" }}>Title: {page.title}</div>}
                    {page.word_count != null && <span style={{ fontSize: "0.85rem" }}>Kelime: {page.word_count}</span>}
                    <ul style={{ margin: "0.5rem 0 0 0", paddingLeft: "1.2rem" }}>
                      {page.issues.map((issue, i) => (
                        <li key={i} className="status-error" style={{ fontSize: "0.9rem" }}>{issue}</li>
                      ))}
                    </ul>
                    <div style={{ marginTop: "0.5rem" }}>
                      <strong style={{ fontSize: "0.9rem" }}>Bu sayfa için yapılacaklar:</strong>
                      <ul style={{ margin: "0.25rem 0 0 0", paddingLeft: "1.2rem", fontSize: "0.9rem" }}>
                        {page.recommendations.map((rec, i) => (
                          <li key={i}>{rec}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
          {data.result.recommendations && data.result.recommendations.length > 0 && (
            <div className="mb-2">
              <strong>Genel öneriler</strong>
              <ul>{data.result.recommendations.map((r, idx) => <li key={idx}>{r}</li>)}</ul>
            </div>
          )}
          {data.result.pages && data.result.pages.length > 0 && !data.result.pages_with_issues?.length && (
            <div>
              <strong>Sayfalar ({data.result.pages.length})</strong>
              <ul style={{ maxHeight: "200px", overflow: "auto" }}>
                {data.result.pages.slice(0, 20).map((p, idx) => (
                  <li key={idx}>{p.title || p.url} — {p.status_code ?? "—"}</li>
                ))}
                {data.result.pages.length > 20 && <li>… ve {data.result.pages.length - 20} sayfa daha</li>}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
