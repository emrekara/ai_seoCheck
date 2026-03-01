import { useState } from "react";
import { startSiteAnalysis } from "../api";

interface Props {
  onStarted: (jobId: number, url: string) => void;
}

export function SiteAnalyzeForm({ onStarted }: Props) {
  const [url, setUrl] = useState("https://www.fitchef.com.tr/");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!url.trim()) return;
    setLoading(true);
    try {
      const data = await startSiteAnalysis(url.trim());
      onStarted(data.job_id, url.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : "İstek başarısız.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mb-2">
      <label className="label">Sayfa veya site URL’i</label>
      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
        <input
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://example.com veya https://example.com/tr/sayfa"
          style={{ flex: "1", minWidth: "200px" }}
          disabled={loading}
        />
        <button type="submit" disabled={loading}>
          {loading ? "Başlatılıyor…" : "Analiz Et"}
        </button>
      </div>
      <p className="text-muted" style={{ fontSize: "0.85rem", marginTop: "0.25rem" }}>
        Yalnızca bu URL analiz edilir; sitedeki diğer sayfalar taranmaz.
      </p>
      {error && <p className="status-error mb-1">{error}</p>}
    </form>
  );
}
