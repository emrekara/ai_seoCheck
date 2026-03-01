import { useState, useEffect } from "react";
import { startKeywordsAnalysis } from "../api";

interface Props {
  defaultSiteUrl: string;
  onStarted: (jobId: number) => void;
}

export function KeywordsAnalyzeForm({ defaultSiteUrl, onStarted }: Props) {
  const [siteUrl, setSiteUrl] = useState(defaultSiteUrl || "https://www.fitchef.com.tr/");
  useEffect(() => {
    if (defaultSiteUrl) setSiteUrl(defaultSiteUrl);
    else setSiteUrl("https://www.fitchef.com.tr/");
  }, [defaultSiteUrl]);
  const [keywordInput, setKeywordInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const keywords = keywordInput
      .split(/[,;]/)
      .map((k) => k.trim())
      .filter(Boolean);
    if (!siteUrl.trim() || keywords.length === 0) {
      setError("Site adresi ve en az bir anahtar kelime girin.");
      return;
    }
    setLoading(true);
    try {
      const data = await startKeywordsAnalysis(siteUrl.trim(), keywords);
      onStarted(data.keyword_job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "İstek başarısız.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mb-2">
      <label className="label">Site adresi</label>
      <input
        type="url"
        value={siteUrl}
        onChange={(e) => setSiteUrl(e.target.value)}
        placeholder="https://example.com"
        className="mb-1"
        style={{ width: "100%", maxWidth: "400px" }}
        disabled={loading}
      />
      <label className="label">Anahtar kelimeler (virgül veya noktalı virgül ile ayırın)</label>
      <input
        type="text"
        value={keywordInput}
        onChange={(e) => setKeywordInput(e.target.value)}
        placeholder="seo, dijital pazarlama"
        className="mb-1"
        style={{ width: "100%", maxWidth: "400px" }}
        disabled={loading}
      />
      <button type="submit" disabled={loading}>
        {loading ? "Başlatılıyor…" : "Rapor Oluştur"}
      </button>
      {error && <p className="status-error mb-1">{error}</p>}
    </form>
  );
}
