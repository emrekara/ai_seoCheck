import { useEffect, useRef, useState } from "react";
import { getCrawlResult, startIndexability, startTechnicalSeo, type CrawlJobResponse } from "../api";

interface Props {
  jobId: number;
  onIndexabilityStarted?: (indexabilityJobId: number) => void;
  onTechnicalSeoStarted?: (technicalSeoJobId: number) => void;
  onStructureRequested?: (crawlJobId: number) => void;
  onTemplateRequested?: (crawlJobId: number) => void;
}

const POLL_INTERVAL_MS = 3000;

export function CrawlReport({ jobId, onIndexabilityStarted, onTechnicalSeoStarted, onStructureRequested, onTemplateRequested }: Props) {
  const [data, setData] = useState<CrawlJobResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [indexabilityLoading, setIndexabilityLoading] = useState(false);
  const [technicalSeoLoading, setTechnicalSeoLoading] = useState(false);
  const effectVersionRef = useRef(0);

  useEffect(() => {
    effectVersionRef.current += 1;
    const myVersion = effectVersionRef.current;
    let cancelled = false;
    let timeoutId: ReturnType<typeof setTimeout> | null = null;
    async function poll() {
      try {
        const res = await getCrawlResult(jobId);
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
  const progress = data.progress_total ? Math.round((data.progress_current / data.progress_total) * 100) : 0;

  return (
    <div className="mb-2">
      <p><strong>Durum:</strong> <span className={statusClass}>{data.status}</span> {data.status === "running" && "(Crawl sürüyor…)"}</p>
      {(data.status === "running" || data.status === "completed") && data.progress_total > 0 && (
        <p><strong>İlerleme:</strong> {data.progress_current} / {data.progress_total} ({progress}%)</p>
      )}
      {data.error_message && <p className="status-error">{data.error_message}</p>}
      {data.status === "completed" && data.result && (
        <div>
          {(onIndexabilityStarted || onTechnicalSeoStarted || onStructureRequested || onTemplateRequested) && (
          <div className="mb-2" style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            {onIndexabilityStarted && (
              <button
                type="button"
                disabled={indexabilityLoading}
                onClick={async () => {
                  setIndexabilityLoading(true);
                  try {
                    const res = await startIndexability(jobId);
                    onIndexabilityStarted(res.job_id);
                  } finally {
                    setIndexabilityLoading(false);
                  }
                }}
              >
                {indexabilityLoading ? "Başlatılıyor…" : "Indexability analizi çalıştır"}
              </button>
            )}
            {onTechnicalSeoStarted && (
              <button
                type="button"
                disabled={technicalSeoLoading}
                onClick={async () => {
                  setTechnicalSeoLoading(true);
                  try {
                    const res = await startTechnicalSeo(jobId);
                    onTechnicalSeoStarted(res.job_id);
                  } finally {
                    setTechnicalSeoLoading(false);
                  }
                }}
              >
                {technicalSeoLoading ? "Başlatılıyor…" : "Technical SEO çalıştır"}
              </button>
            )}
            {onStructureRequested && (
              <button type="button" onClick={() => onStructureRequested(jobId)}>Yapı raporu</button>
            )}
            {onTemplateRequested && (
              <button type="button" onClick={() => onTemplateRequested(jobId)}>Şablon analizi</button>
            )}
          </div>
          )}
          <div className="mb-2">
            <strong>Özet:</strong> {data.result.summary.total_crawled} sayfa tarandı, {data.result.summary.total_broken} kırık link, {data.result.summary.total_orphans} orphan sayfa.
          </div>
          {data.result.broken_links.length > 0 && (
            <div className="mb-2">
              <strong>Kırık linkler ({data.result.broken_links.length})</strong>
              <ul style={{ maxHeight: "120px", overflow: "auto", fontSize: "0.9rem" }}>
                {data.result.broken_links.slice(0, 50).map((url, i) => <li key={i}>{url}</li>)}
                {data.result.broken_links.length > 50 && <li>… ve {data.result.broken_links.length - 50} tane daha</li>}
              </ul>
            </div>
          )}
          {data.result.orphan_urls.length > 0 && (
            <div className="mb-2">
              <strong>Orphan sayfalar ({data.result.orphan_urls.length})</strong>
              <ul style={{ maxHeight: "120px", overflow: "auto", fontSize: "0.9rem" }}>
                {data.result.orphan_urls.slice(0, 30).map((url, i) => <li key={i}>{url}</li>)}
                {data.result.orphan_urls.length > 30 && <li>… ve {data.result.orphan_urls.length - 30} tane daha</li>}
              </ul>
            </div>
          )}
          {data.result.redirect_chains.length > 0 && (
            <div className="mb-2">
              <strong>Yönlendirme zincirleri ({data.result.redirect_chains.length})</strong>
              <ul style={{ maxHeight: "120px", overflow: "auto", fontSize: "0.85rem" }}>
                {data.result.redirect_chains.slice(0, 10).map((chain, i) => (
                  <li key={i}>{chain.join(" → ")}</li>
                ))}
                {data.result.redirect_chains.length > 10 && <li>… ve {data.result.redirect_chains.length - 10} zincir daha</li>}
              </ul>
            </div>
          )}
          {data.result.pages.length > 0 && (
            <div>
              <strong>Sayfalar ({data.result.pages.length})</strong>
              <div style={{ maxHeight: "320px", overflow: "auto" }}>
                <table style={{ width: "100%", fontSize: "0.85rem", borderCollapse: "collapse" }}>
                  <thead>
                    <tr style={{ borderBottom: "1px solid #ccc" }}>
                      <th style={{ textAlign: "left", padding: "4px 8px" }}>URL</th>
                      <th style={{ textAlign: "left", padding: "4px 8px" }}>Durum</th>
                      <th style={{ textAlign: "left", padding: "4px 8px" }}>Derinlik</th>
                      <th style={{ textAlign: "left", padding: "4px 8px" }}>Gelen / Giden link</th>
                      <th style={{ textAlign: "left", padding: "4px 8px" }}>Kırık</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.result.pages.slice(0, 100).map((p, idx) => (
                      <tr key={idx} style={{ borderBottom: "1px solid #eee" }}>
                        <td style={{ padding: "4px 8px", maxWidth: "280px", overflow: "hidden", textOverflow: "ellipsis" }} title={p.url}>{p.url}</td>
                        <td style={{ padding: "4px 8px" }}>{p.status_code ?? "—"}</td>
                        <td style={{ padding: "4px 8px" }}>{p.depth}</td>
                        <td style={{ padding: "4px 8px" }}>{p.in_link_count} / {p.out_link_count}</td>
                        <td style={{ padding: "4px 8px" }}>{p.is_broken ? "Evet" : "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {data.result.pages.length > 100 && <p className="text-muted">İlk 100 sayfa gösteriliyor; toplam {data.result.pages.length}.</p>}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
