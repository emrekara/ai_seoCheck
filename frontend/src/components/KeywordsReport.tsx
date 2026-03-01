import { useEffect, useRef, useState } from "react";
import { getKeywordsAnalysis, type KeywordJobResponse, type KeywordAnalysisResult } from "../api";

interface Props {
  jobId: number;
}

const POLL_INTERVAL_MS = 3000;

export function KeywordsReport({ jobId }: Props) {
  const [data, setData] = useState<KeywordJobResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const effectVersionRef = useRef(0);

  useEffect(() => {
    effectVersionRef.current += 1;
    const myVersion = effectVersionRef.current;
    let cancelled = false;
    let timeoutId: ReturnType<typeof setTimeout> | null = null;
    async function poll() {
      try {
        const res = await getKeywordsAnalysis(jobId);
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
              {info.google_selection && typeof info.google_selection.selection_score === "number" && (
                <div className="mt-2" style={{ borderTop: "1px solid #e5e7eb", paddingTop: "0.75rem" }}>
                  <h4 style={{ marginBottom: "0.5rem" }}>🧠 Google Bu Sayfayı Neden Seçer?</h4>
                  <div style={{ display: "flex", alignItems: "center", gap: "1rem", flexWrap: "wrap", marginBottom: "0.75rem" }}>
                    <div
                      style={{
                        width: 56,
                        height: 56,
                        borderRadius: "50%",
                        background: `conic-gradient(#3b82f6 ${info.google_selection.selection_score * 3.6}deg, #e5e7eb 0)`,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                      }}
                    >
                      <span style={{ background: "#fff", borderRadius: "50%", width: 44, height: 44, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 600, fontSize: "0.9rem" }}>
                        {info.google_selection.selection_score}
                      </span>
                    </div>
                    <div style={{ flex: 1, minWidth: 120 }}>
                      <div style={{ fontSize: "0.85rem", color: "#666", marginBottom: "0.25rem" }}>Genel skor (0–100)</div>
                      <div style={{ height: 8, background: "#e5e7eb", borderRadius: 4, overflow: "hidden" }}>
                        <div style={{ width: `${info.google_selection.selection_score}%`, height: "100%", background: info.google_selection.selection_score >= 70 ? "#22c55e" : info.google_selection.selection_score >= 40 ? "#eab308" : "#ef4444", transition: "width 0.2s" }} />
                      </div>
                    </div>
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))", gap: "0.5rem", marginBottom: "0.75rem", fontSize: "0.8rem" }}>
                    <div><strong>Niyet eşleşmesi:</strong> {info.google_selection.intent_match_score}/20</div>
                    <div><strong>Anahtar kelime alaka:</strong> {info.google_selection.keyword_relevance_score}/20</div>
                    <div><strong>İçerik derinliği:</strong> {info.google_selection.content_depth_score}/20</div>
                    <div><strong>Yapı kalitesi:</strong> {info.google_selection.structure_quality_score}/20</div>
                    <div><strong>İç otorite:</strong> {info.google_selection.internal_authority_score}/20</div>
                  </div>
                  {info.google_selection.summary && (
                    <p style={{ fontSize: "0.9rem", marginBottom: "0.75rem" }}>{info.google_selection.summary}</p>
                  )}
                  {info.google_selection.strengths && info.google_selection.strengths.length > 0 && (
                    <div className="mb-1">
                      <strong>Güçlü yönler</strong>
                      <ul style={{ fontSize: "0.9rem", margin: "0.25rem 0 0" }}>{info.google_selection.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul>
                    </div>
                  )}
                  {info.google_selection.weaknesses && info.google_selection.weaknesses.length > 0 && (
                    <div>
                      <strong>Zayıf yönler</strong>
                      <ul style={{ fontSize: "0.9rem", margin: "0.25rem 0 0" }}>{info.google_selection.weaknesses.map((w, i) => <li key={i}>{w}</li>)}</ul>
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
