import { useEffect, useRef, useState } from "react";
import { getIndexabilityResult, type IndexabilityJobResponse } from "../api";

interface Props {
  jobId: number;
}

const POLL_INTERVAL_MS = 3000;

export function IndexabilityReport({ jobId }: Props) {
  const [data, setData] = useState<IndexabilityJobResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const effectVersionRef = useRef(0);

  useEffect(() => {
    effectVersionRef.current += 1;
    const myVersion = effectVersionRef.current;
    let cancelled = false;
    let timeoutId: ReturnType<typeof setTimeout> | null = null;
    async function poll() {
      try {
        const res = await getIndexabilityResult(jobId);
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
      <p><strong>Durum:</strong> <span className={statusClass}>{data.status}</span></p>
      {data.error_message && <p className="status-error">{data.error_message}</p>}
      {data.status === "completed" && (
        <div>
          <p><strong>Toplam sorun:</strong> {data.issues_count}</p>
          {data.issues.length > 0 && (
            <div style={{ maxHeight: "400px", overflow: "auto" }}>
              <table style={{ width: "100%", fontSize: "0.85rem", borderCollapse: "collapse" }}>
                <thead>
                  <tr style={{ borderBottom: "1px solid #ccc" }}>
                    <th style={{ textAlign: "left", padding: "4px 8px" }}>URL</th>
                    <th style={{ textAlign: "left", padding: "4px 8px" }}>Tip</th>
                    <th style={{ textAlign: "left", padding: "4px 8px" }}>Önem</th>
                    <th style={{ textAlign: "left", padding: "4px 8px" }}>Açıklama</th>
                  </tr>
                </thead>
                <tbody>
                  {data.issues.map((i, idx) => (
                    <tr key={idx} style={{ borderBottom: "1px solid #eee" }}>
                      <td style={{ padding: "4px 8px", maxWidth: "200px", overflow: "hidden", textOverflow: "ellipsis" }} title={i.url}>{i.url}</td>
                      <td style={{ padding: "4px 8px" }}>{i.issue_type}</td>
                      <td style={{ padding: "4px 8px" }}>{i.severity}</td>
                      <td style={{ padding: "4px 8px" }}>{i.detail ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
