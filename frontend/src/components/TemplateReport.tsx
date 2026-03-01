import { useEffect, useState } from "react";
import { getTemplateGroups, type TemplateGroup } from "../api";

interface Props {
  crawlJobId: number;
}

export function TemplateReport({ crawlJobId }: Props) {
  const [data, setData] = useState<{ groups: TemplateGroup[] } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getTemplateGroups(crawlJobId)
      .then((res) => { if (!cancelled) setData({ groups: res.groups }); })
      .catch((err) => { if (!cancelled) setError(err instanceof Error ? err.message : "Yüklenemedi."); });
    return () => { cancelled = true; };
  }, [crawlJobId]);

  if (error) return <p className="status-error">Hata: {error}</p>;
  if (!data) return <p className="text-muted">Yükleniyor…</p>;

  return (
    <div className="mb-2">
      {data.groups.length === 0 && <p className="text-muted">Şablon grubu yok.</p>}
      {data.groups.map((g, i) => (
        <div key={i} className="mb-2" style={{ padding: "0.5rem", border: "1px solid #eee", borderRadius: "4px" }}>
          <strong>{g.pattern}</strong> — {g.page_count} sayfa
          {g.avg_score != null && ` | Ort. skor: ${g.avg_score}`}
          {g.common_issues.length > 0 && (
            <p style={{ fontSize: "0.85rem", margin: "0.25rem 0 0 0" }}>Yaygın sorunlar: {g.common_issues.join("; ")}</p>
          )}
        </div>
      ))}
    </div>
  );
}
