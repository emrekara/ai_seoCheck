import { useEffect, useState } from "react";
import { getKeywordsAnalysis, type KeywordJobResponse, type KeywordAnalysisResult } from "../api";

interface Props {
  jobId: number;
}

const POLL_INTERVAL_MS = 3000;

export function KeywordsReport({ jobId }: Props) {
  const [data, setData] = useState<KeywordJobResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function poll() {
      try {
        const res = await getKeywordsAnalysis(jobId);
        if (!cancelled) setData(res);
        if (res.status === "completed" || res.status === "failed") return;
        setTimeout(poll, POLL_INTERVAL_MS);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Yüklenemedi.");
      }
    }
    poll();
    return () => { cancelled = true; };
  }, [jobId]);

  if (error) return <p className="status-error">Hata: {error}</p>;
  if (!data) return <p className="text-muted">Yükleniyor…</p>;

  const statusClass = data.status === "completed" ? "status-ok" : data.status === "failed" ? "status-error" : "status-pending";
  const result = data.result as KeywordAnalysisResult | null;
  const byKeyword = result?.by_keyword ?? {};

  return (
    <div className="mb-2">
      <p><strong>Durum:</strong> <span className={statusClass}>{data.status}</span> {data.status === "running" && "(Analiz sürüyor…)"}</p>
      {data.error_message && <p className="status-error">{data.error_message}</p>}
      {data.status === "completed" && result && Object.keys(byKeyword).length > 0 && (
        <div>
          {Object.entries(byKeyword).map(([keyword, info]) => (
            <div key={keyword} className="card mb-1">
              <h3>{keyword}</h3>
              <p><strong>İlk 100’de:</strong> {info.in_top_100 ? "Evet" : "Hayır"}</p>
              {info.ranking_page_summary && (
                <div className="mb-1" style={{ background: info.ranking_page_summary.is_homepage ? "#f0f9ff" : "#fef3c7", padding: "0.5rem 0.75rem", borderRadius: 6 }}>
                  <strong>Bu kelimede sıralanan sayfa:</strong> {info.ranking_page_summary.path}
                  {!info.ranking_page_summary.is_homepage && (
                    <span className="status-pending" style={{ marginLeft: "0.5rem" }}>— Anasayfa değil, alt sayfa çıkıyor</span>
                  )}
                  <div style={{ fontSize: "0.9rem", marginTop: "0.25rem" }}>{info.ranking_page_summary.title}</div>
                  <div style={{ fontSize: "0.85rem", color: "#666" }}>Sıra: #{info.ranking_page_summary.position}</div>
                </div>
              )}
              {info.matches && info.matches.length > 1 && (
                <div style={{ fontSize: "0.9rem" }}>
                  <strong>Diğer sıralanan sayfalar:</strong>
                  <ul>
                    {info.matches.filter((m) => m.url !== info.ranking_page_summary?.url).map((m, i) => (
                      <li key={i}>#{m.position} — {m.path || m.url}</li>
                    ))}
                  </ul>
                </div>
              )}
              {info.done && info.done.length > 0 && (
                <div>
                  <strong>Yapılanlar</strong>
                  <ul>{info.done.map((d, i) => <li key={i}>{d}</li>)}</ul>
                </div>
              )}
              {info.todo && info.todo.length > 0 && (
                <div>
                  <strong>Yapılacaklar</strong>
                  <ul>{info.todo.map((t, i) => <li key={i}>{t}</li>)}</ul>
                </div>
              )}
              {info.competitors_preview && info.competitors_preview.length > 0 && (
                <div>
                  <strong>Üst sıralardaki rakipler (özet)</strong>
                  <ul style={{ fontSize: "0.9rem" }}>
                    {info.competitors_preview.slice(0, 5).map((c, i) => (
                      <li key={i}>#{c.position} {c.domain} — {c.title}</li>
                    ))}
                  </ul>
                </div>
              )}
              {info.page_strategy && Object.keys(info.page_strategy).length > 0 && (
                <div className="mt-2" style={{ borderTop: "1px solid #e5e7eb", paddingTop: "0.75rem" }}>
                  <h4 style={{ marginBottom: "0.5rem" }}>Bu Sayfa Bu Kelimede Nasıl Yükselir?</h4>
                  {info.page_strategy.why_google_selected_this_page && (
                    <div className="mb-1">
                      <strong>Neden Google Bu Sayfayı Seçti?</strong>
                      <p style={{ margin: "0.25rem 0 0", fontSize: "0.9rem" }}>{info.page_strategy.why_google_selected_this_page}</p>
                    </div>
                  )}
                  {info.page_strategy.content_optimization && info.page_strategy.content_optimization.length > 0 && (
                    <div className="mb-1">
                      <strong>İçerik optimizasyonu</strong>
                      <ul style={{ fontSize: "0.9rem", margin: "0.25rem 0 0" }}>{info.page_strategy.content_optimization.map((s, i) => <li key={i}>{s}</li>)}</ul>
                    </div>
                  )}
                  {info.page_strategy.keyword_placement && info.page_strategy.keyword_placement.length > 0 && (
                    <div className="mb-1">
                      <strong>Anahtar kelime yerleşimi</strong>
                      <ul style={{ fontSize: "0.9rem", margin: "0.25rem 0 0" }}>{info.page_strategy.keyword_placement.map((s, i) => <li key={i}>{s}</li>)}</ul>
                    </div>
                  )}
                  {info.page_strategy.internal_link_plan && info.page_strategy.internal_link_plan.length > 0 && (
                    <div className="mb-1">
                      <strong>İç bağlantı planı</strong>
                      <ul style={{ fontSize: "0.9rem", margin: "0.25rem 0 0" }}>{info.page_strategy.internal_link_plan.map((s, i) => <li key={i}>{s}</li>)}</ul>
                    </div>
                  )}
                  {info.page_strategy.content_gap_analysis && info.page_strategy.content_gap_analysis.length > 0 && (
                    <div className="mb-1">
                      <strong>İçerik açığı</strong>
                      <ul style={{ fontSize: "0.9rem", margin: "0.25rem 0 0" }}>{info.page_strategy.content_gap_analysis.map((s, i) => <li key={i}>{s}</li>)}</ul>
                    </div>
                  )}
                  {info.page_strategy.quick_wins && info.page_strategy.quick_wins.length > 0 && (
                    <div>
                      <strong>Hızlı kazanımlar</strong>
                      <ul style={{ fontSize: "0.9rem", margin: "0.25rem 0 0" }}>{info.page_strategy.quick_wins.map((s, i) => <li key={i}>{s}</li>)}</ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
