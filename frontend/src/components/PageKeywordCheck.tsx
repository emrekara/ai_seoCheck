import { useState } from "react";
import {
  checkPageKeywords,
  type PageKeywordCheckResult,
  type PageKeywordPerKeyword,
} from "../api";

export function PageKeywordCheck() {
  const [url, setUrl] = useState("");
  const [keywordInput, setKeywordInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PageKeywordCheckResult | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);
    const keywords = keywordInput
      .split(/[,;]/)
      .map((k) => k.trim())
      .filter(Boolean);
    if (!url.trim()) {
      setError("URL girin.");
      return;
    }
    if (keywords.length === 0) {
      setError("En az bir anahtar kelime girin (virgül veya noktalı virgül ile ayırın).");
      return;
    }
    setLoading(true);
    try {
      const data = await checkPageKeywords(url.trim(), keywords);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "İstek başarısız.");
    } finally {
      setLoading(false);
    }
  }

  function renderCell(ok: boolean) {
    return ok ? <span style={{ color: "green" }}>✓</span> : <span style={{ color: "#999" }}>✗</span>;
  }

  function statusLabel(p: PageKeywordPerKeyword) {
    if (p.status === "tam") return "Tam";
    if (p.status === "kısmi") return "Kısmi";
    return "Yok";
  }

  return (
    <div className="card">
      <h2>Sayfa – Kelime Analizi</h2>
      <p className="text-muted" style={{ fontSize: "0.9rem", marginBottom: "0.75rem" }}>
        Bir sayfa URL'i ve anahtar kelimeleri girin; sayfada hangi kelimelerin nerede geçtiği ve SEO önerileri listelenir.
      </p>
      <form onSubmit={handleSubmit} className="mb-2">
        <label className="label">Sayfa URL'i</label>
        <input
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://example.com/tr/sayfa"
          className="mb-1"
          style={{ width: "100%", maxWidth: "500px" }}
          disabled={loading}
        />
        <label className="label">Anahtar kelimeler (virgül veya noktalı virgül ile ayırın)</label>
        <input
          type="text"
          value={keywordInput}
          onChange={(e) => setKeywordInput(e.target.value)}
          placeholder="diyet, yemek servisi, kalori"
          className="mb-1"
          style={{ width: "100%", maxWidth: "500px" }}
          disabled={loading}
        />
        <button type="submit" disabled={loading}>
          {loading ? "Kontrol ediliyor…" : "Kontrol Et"}
        </button>
      </form>
      {error && <p className="status-error mb-1">{error}</p>}
      {result && (
        <div>
          <h3>Özet</h3>
          <p>
            <strong>{result.summary.found_count} / {result.summary.total_keywords}</strong> anahtar kelime bu sayfada geçiyor.
          </p>
          {result.summary.by_placement && (
            <p style={{ fontSize: "0.9rem", color: "#555" }}>
              Title'da {result.summary.by_placement.in_title}, meta'da {result.summary.by_placement.in_meta}, H1'de {result.summary.by_placement.in_h1}, başlıklarda {result.summary.by_placement.in_headings}, içerikte {result.summary.by_placement.in_body} kelime.
            </p>
          )}
          {result.per_keyword.length > 0 && (
            <>
              <h3>Kelime bazında</h3>
              <div style={{ overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" }}>
                  <thead>
                    <tr>
                      <th style={{ textAlign: "left", padding: "0.35rem 0.5rem", borderBottom: "1px solid #e5e7eb" }}>Kelime</th>
                      <th style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #e5e7eb" }}>Title</th>
                      <th style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #e5e7eb" }}>Meta</th>
                      <th style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #e5e7eb" }}>H1</th>
                      <th style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #e5e7eb" }}>Başlıklar</th>
                      <th style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #e5e7eb" }}>İçerik</th>
                      <th style={{ textAlign: "left", padding: "0.35rem 0.5rem", borderBottom: "1px solid #e5e7eb" }}>Durum</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.per_keyword.map((p, i) => (
                      <tr key={i}>
                        <td style={{ padding: "0.35rem 0.5rem", borderBottom: "1px solid #eee" }}>{p.keyword}</td>
                        <td style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #eee" }}>{renderCell(p.in_title)}</td>
                        <td style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #eee" }}>{renderCell(p.in_meta)}</td>
                        <td style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #eee" }}>{renderCell(p.in_h1)}</td>
                        <td style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #eee" }}>{renderCell(p.in_headings)}</td>
                        <td style={{ textAlign: "center", padding: "0.35rem 0.5rem", borderBottom: "1px solid #eee" }}>{renderCell(p.in_body)}</td>
                        <td style={{ padding: "0.35rem 0.5rem", borderBottom: "1px solid #eee" }}>{statusLabel(p)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {result.recommendations.length > 0 && (
            <>
              <h3>SEO önerileri</h3>
              <ul>
                {result.recommendations.map((r, i) => (
                  <li key={i} style={{ marginBottom: "0.25rem" }}>{r.message}</li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </div>
  );
}
