import { useState } from "react";
import { startCrawl } from "../api";

interface Props {
  onStarted: (jobId: number) => void;
}

export function CrawlForm({ onStarted }: Props) {
  const [siteUrl, setSiteUrl] = useState("https://www.fitchef.com.tr/");
  const [maxPages, setMaxPages] = useState(500);
  const [maxDepth, setMaxDepth] = useState(5);
  const [respectRobots, setRespectRobots] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!siteUrl.trim()) return;
    setLoading(true);
    try {
      const data = await startCrawl({
        site_url: siteUrl.trim(),
        max_pages: maxPages,
        max_depth: maxDepth,
        respect_robots: respectRobots,
      });
      onStarted(data.job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Crawl başlatılamadı.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mb-2">
      <div className="mb-2">
        <label className="label">Site URL</label>
        <input
          type="url"
          value={siteUrl}
          onChange={(e) => setSiteUrl(e.target.value)}
          placeholder="https://example.com"
          style={{ width: "100%", maxWidth: "400px" }}
          disabled={loading}
        />
      </div>
      <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", alignItems: "center" }}>
        <label>
          Max sayfa: <input type="number" min={1} max={10000} value={maxPages} onChange={(e) => setMaxPages(Number(e.target.value))} style={{ width: "80px" }} disabled={loading} />
        </label>
        <label>
          Max derinlik: <input type="number" min={0} max={20} value={maxDepth} onChange={(e) => setMaxDepth(Number(e.target.value))} style={{ width: "60px" }} disabled={loading} />
        </label>
        <label>
          <input type="checkbox" checked={respectRobots} onChange={(e) => setRespectRobots(e.target.checked)} disabled={loading} /> robots.txt’e uy
        </label>
        <button type="submit" disabled={loading}>
          {loading ? "Başlatılıyor…" : "Crawl Başlat"}
        </button>
      </div>
      {error && <p className="status-error mb-1">{error}</p>}
    </form>
  );
}
