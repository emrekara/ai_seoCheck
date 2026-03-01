import { useState } from "react";
import {
  checkPageKeywords,
  type PageKeywordCheckResult,
  type PageKeywordPerKeyword,
} from "../api";

export function PageKeywordCheck() {
  const [url, setUrl] = useState("https://www.fitchef.com.tr/");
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
              {result.per_keyword.some((p) => p.contexts && Object.keys(p.contexts).length > 0) && (
                <div style={{ marginTop: "1rem" }}>
                  <h3>Bağlam ve anlamlılık</h3>
                  <p className="text-muted" style={{ fontSize: "0.85rem", marginBottom: "0.75rem" }}>
                    Kelimenin geçtiği bölümün kısa metni, kural tabanlı ve semantic anlamlılık değerlendirmesi.
                  </p>
                  {result.per_keyword.map((p, i) => {
                    const ctx = p.contexts;
                    if (!ctx || Object.keys(ctx).length === 0) return null;
                    const labels: Record<string, string> = { title: "Title", meta: "Meta", h1: "H1", headings: "Başlıklar", body: "İçerik" };
                    return (
                      <div key={i} style={{ marginBottom: "1rem", padding: "0.75rem", background: "#f9fafb", borderRadius: 8, border: "1px solid #e5e7eb" }}>
                        <strong style={{ display: "block", marginBottom: "0.5rem" }}>{p.keyword}</strong>
                        {Object.entries(ctx).map(([key, val]) => {
                          if (!val) return null;
                          const m = val.meaningful;
                          const displayLevel = m?.final_level ?? m?.rule_level ?? m?.level;
                          const levelColor = displayLevel === "yüksek" ? "#059669" : displayLevel === "orta" ? "#d97706" : "#dc2626";
                          const hasSemantic = typeof m?.semantic_score === "number";
                          const semanticLevel = m?.semantic_level;
                          const finalLevel = m?.final_level;
                          const googleUyumu = finalLevel === "yüksek" ? "güçlü" : finalLevel === "orta" ? "orta" : finalLevel === "düşük" ? "zayıf" : null;
                          return (
                            <div key={key} style={{ fontSize: "0.9rem", marginBottom: "0.5rem" }}>
                              <span style={{ fontWeight: 600, color: "#374151" }}>{labels[key] || key}:</span>{" "}
                              <span style={{ color: "#4b5563" }}>{val.snippet || "—"}</span>
                              {m && (
                                <div style={{ marginTop: "0.25rem", marginLeft: "0.5rem", fontSize: "0.85rem" }}>
                                  {displayLevel != null && (
                                    <span style={{ color: levelColor, fontWeight: 600 }}>Anlamlılık: {displayLevel}</span>
                                  )}
                                  {hasSemantic && (
                                    <>
                                      {" · "}
                                      <span style={{ color: "#4b5563" }}>Semantic skor: %{Math.round((m.semantic_score ?? 0) * 100)}</span>
                                      {semanticLevel === "high" && <span style={{ marginLeft: "0.35rem" }}>🧠 Semantic güçlü</span>}
                                      {semanticLevel === "low" && <span style={{ marginLeft: "0.35rem" }}>⚠️ Semantic zayıf</span>}
                                    </>
                                  )}
                                  {googleUyumu != null && (
                                    <span style={{ marginLeft: "0.5rem", color: "#374151" }}>Google uyumu: {googleUyumu}</span>
                                  )}
                                  <div style={{ marginTop: "0.15rem", color: "#6b7280" }}>{m.reason}</div>
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    );
                  })}
                </div>
              )}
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
