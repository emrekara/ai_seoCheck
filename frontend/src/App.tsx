import { useState } from "react";
import { SiteAnalyzeForm } from "./components/SiteAnalyzeForm";
import { KeywordsAnalyzeForm } from "./components/KeywordsAnalyzeForm";
import { SiteReport } from "./components/SiteReport";
import { KeywordsReport } from "./components/KeywordsReport";
import { CrawlForm } from "./components/CrawlForm";
import { CrawlReport } from "./components/CrawlReport";
import { IndexabilityReport } from "./components/IndexabilityReport";
import { TechnicalSeoReport } from "./components/TechnicalSeoReport";
import { StructureReport } from "./components/StructureReport";
import { ChangesReport } from "./components/ChangesReport";
import { TemplateReport } from "./components/TemplateReport";
import { PageKeywordCheck } from "./components/PageKeywordCheck";

type TabId = "site" | "crawl" | "crawl_reports" | "changes" | "keywords" | "page_keywords";

const TABS: { id: TabId; label: string }[] = [
  { id: "site", label: "Site analizi" },
  { id: "crawl", label: "Crawl" },
  { id: "crawl_reports", label: "Crawl raporları" },
  { id: "changes", label: "Değişiklik" },
  { id: "keywords", label: "Anahtar kelime" },
  { id: "page_keywords", label: "Sayfa–Kelime Analizi" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>("site");
  const [siteJobId, setSiteJobId] = useState<number | null>(null);
  const [keywordJobId, setKeywordJobId] = useState<number | null>(null);
  const [crawlJobId, setCrawlJobId] = useState<number | null>(null);
  const [indexabilityJobId, setIndexabilityJobId] = useState<number | null>(null);
  const [technicalSeoJobId, setTechnicalSeoJobId] = useState<number | null>(null);
  const [structureCrawlJobId, setStructureCrawlJobId] = useState<number | null>(null);
  const [templateCrawlJobId, setTemplateCrawlJobId] = useState<number | null>(null);
  const [changesUrl, setChangesUrl] = useState("");
  const [lastSiteUrl, setLastSiteUrl] = useState("https://www.fitchef.com.tr/");

  return (
    <div>
      <h1>SEO Analiz</h1>
      <p className="text-muted mb-2">
        Site adresini girin, analizi başlatın. Ardından anahtar kelime(ler) ile ilk 100 sıra ve öneri raporu alın.
      </p>

      <div
        className="mb-2"
        style={{
          display: "flex",
          gap: 0,
          borderBottom: "1px solid #e5e7eb",
          flexWrap: "wrap",
        }}
      >
        {TABS.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            onClick={() => setActiveTab(id)}
            style={{
              padding: "0.5rem 1rem",
              border: "none",
              borderBottom: activeTab === id ? "2px solid #2563eb" : "2px solid transparent",
              background: activeTab === id ? "#f0f9ff" : "transparent",
              color: activeTab === id ? "#1e40af" : "#1f2937",
              cursor: "pointer",
              fontWeight: activeTab === id ? 600 : 500,
              fontSize: "0.95rem",
              borderRadius: "6px 6px 0 0",
            }}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === "site" && (
      <div className="card mb-2">
        <h2>Site analizi</h2>
        <SiteAnalyzeForm
          onStarted={(jobId, url) => {
            setSiteJobId(jobId);
            setLastSiteUrl(url);
          }}
        />
        {siteJobId !== null && (
          <SiteReport jobId={siteJobId} />
        )}
      </div>
      )}

      {activeTab === "crawl" && (
      <div className="card mb-2">
        <h2>Crawl (site tarama)</h2>
        <p className="text-muted" style={{ fontSize: "0.9rem", marginBottom: "0.5rem" }}>
          Sitemap ve iç linklerle BFS tarama; kırık link, yönlendirme zinciri ve orphan sayfa tespiti.
        </p>
        <CrawlForm onStarted={(jobId) => setCrawlJobId(jobId)} />
        {crawlJobId !== null && (
          <CrawlReport
            jobId={crawlJobId}
            onIndexabilityStarted={setIndexabilityJobId}
            onTechnicalSeoStarted={setTechnicalSeoJobId}
            onStructureRequested={setStructureCrawlJobId}
            onTemplateRequested={setTemplateCrawlJobId}
          />
        )}
      </div>
      )}

      {activeTab === "crawl_reports" && (
      <div>
      <div className="card mb-2">
        <h2>Indexability raporu</h2>
        <p className="text-muted" style={{ fontSize: "0.9rem", marginBottom: "0.5rem" }}>
          Tamamlanmış bir crawl için indexability analizi (canonical, noindex, duplicate title/H1). Crawl tamamlandıktan sonra Crawl sekmesinden tetikleyebilirsiniz.
        </p>
        {indexabilityJobId !== null && (
          <IndexabilityReport jobId={indexabilityJobId} />
        )}
      </div>
      <div className="card mb-2">
        <h2>Technical SEO</h2>
        <p className="text-muted" style={{ fontSize: "0.9rem", marginBottom: "0.5rem" }}>
          Sayfa skoru (0-100), title/meta/içerik/link kuralları.
        </p>
        {technicalSeoJobId !== null && (
          <TechnicalSeoReport jobId={technicalSeoJobId} />
        )}
      </div>
      <div className="card mb-2">
        <h2>Site yapısı</h2>
        <p className="text-muted" style={{ fontSize: "0.9rem", marginBottom: "0.5rem" }}>
          Crawl tamamlandıktan sonra "Yapı raporu" ile orphan, zayıf ve hub sayfaları görün.
        </p>
        {structureCrawlJobId !== null && (
          <StructureReport crawlJobId={structureCrawlJobId} />
        )}
      </div>
      <div className="card mb-2">
        <h2>Şablon analizi</h2>
        <p className="text-muted" style={{ fontSize: "0.9rem", marginBottom: "0.5rem" }}>
          Crawl sonrası URL pattern'e göre gruplar; Technical SEO çalıştırıldıysa ortalama skor gösterilir.
        </p>
        {templateCrawlJobId !== null && (
          <TemplateReport crawlJobId={templateCrawlJobId} />
        )}
      </div>
      </div>
      )}

      {activeTab === "changes" && (
      <div className="card mb-2">
        <h2>Değişiklik takibi</h2>
        <p className="text-muted" style={{ fontSize: "0.9rem", marginBottom: "0.5rem" }}>
          Crawl sonrası snapshot kaydedilir; aynı URL için önceki ile karşılaştırma.
        </p>
        <input
          type="text"
          value={changesUrl}
          onChange={(e) => setChangesUrl(e.target.value)}
          placeholder="https://example.com/sayfa"
          style={{ width: "100%", maxWidth: "400px", marginBottom: "0.5rem" }}
        />
        {changesUrl.trim() && <ChangesReport url={changesUrl} />}
      </div>
      )}

      {activeTab === "keywords" && (
      <div className="card">
        <h2>Anahtar kelime analizi (ilk 100 sıra)</h2>
        <KeywordsAnalyzeForm
          defaultSiteUrl={lastSiteUrl}
          onStarted={(jobId) => setKeywordJobId(jobId)}
        />
        {keywordJobId !== null && (
          <KeywordsReport jobId={keywordJobId} />
        )}
      </div>
      )}

      {activeTab === "page_keywords" && (
      <PageKeywordCheck />
      )}
    </div>
  );
}
