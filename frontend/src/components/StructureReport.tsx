import { useEffect, useState } from "react";
import { getStructureReport, type StructureReport } from "../api";

interface Props {
  crawlJobId: number;
}

export function StructureReport({ crawlJobId }: Props) {
  const [report, setReport] = useState<StructureReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getStructureReport(crawlJobId)
      .then((data) => { if (!cancelled) setReport(data.report); })
      .catch((err) => { if (!cancelled) setError(err instanceof Error ? err.message : "Yüklenemedi."); });
    return () => { cancelled = true; };
  }, [crawlJobId]);

  if (error) return <p className="status-error">Hata: {error}</p>;
  if (!report) return <p className="text-muted">Yükleniyor…</p>;

  return (
    <div className="mb-2">
      <p><strong>Toplam sayfa:</strong> {report.total_pages} | <strong>Orphan:</strong> {report.orphan_count} | <strong>Zayıf:</strong> {report.weak_pages_count} | <strong>Hub:</strong> {report.hub_pages_count}</p>
      {report.depth_distribution.length > 0 && (
        <p><strong>Derinlik dağılımı:</strong> {report.depth_distribution.map((d) => `depth ${d.depth}: ${d.count}`).join(", ")}</p>
      )}
      {report.recommendations.length > 0 && (
        <div className="mb-2">
          <strong>Öneriler</strong>
          <ul style={{ fontSize: "0.9rem" }}>{report.recommendations.slice(0, 15).map((r, i) => <li key={i}>{r}</li>)}</ul>
        </div>
      )}
      {report.weak_pages.length > 0 && (
        <div>
          <strong>Zayıf sayfalar (ilk 10)</strong>
          <ul style={{ fontSize: "0.85rem", maxHeight: "120px", overflow: "auto" }}>
            {report.weak_pages.slice(0, 10).map((p, i) => (
              <li key={i}>{p.url} — gelen: {p.in_links}, giden: {p.out_links}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
