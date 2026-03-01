# Semantic Meaningfulness — Güncellenmiş Uygulama Planı

Bu belge, semantic NLP katmanı entegrasyonu için **son planı** tanımlar. Sadece eklemeler yapılacak; mevcut mimari ve API sözleşmeleri değiştirilmeyecek.

---

## 1. Anlamlılık yapısı (KRİTİK)

Mevcut `level` alanının anlamı **değiştirilmeyecek**. Yeni yapı tamamen ek alanlarla genişletilir.

### Zorunlu `meaningful` yapısı

```json
"meaningful": {
  "rule_level": "yüksek | orta | düşük",
  "semantic_level": "high | medium | low",
  "final_level": "yüksek | orta | düşük",
  "reason": "...",
  "rule_score": 0.0,
  "semantic_score": 0.0,
  "final_score": 0.0
}
```

### Kurallar

| Alan | Kaynak | Açıklama |
|------|--------|----------|
| **rule_level** | Mevcut kural tabanlı mantık | `_meaningfulness()` çıktısındaki `level`; değiştirilmez. |
| **semantic_level** | Embedding sonucu | `semantic_score` eşikleri: high / medium / low. |
| **final_level** | Birleşik skor | `final_score` eşiklerinden türetilir (yüksek/orta/düşük). |
| **reason** | Mevcut kural mantığı | Sadece kural tabanlı açıklama; değiştirilmez. |
| **rule_score** | rule_level → sayı | yüksek=1.0, orta=0.5, düşük=0.0. |
| **semantic_score** | Cosine similarity | 0–1. |
| **final_score** | Ağırlıklı toplam | Aşağıdaki formül. |

Mevcut kural çıktısı her zaman görülebilir (`rule_level`, `reason`, `rule_score`).

---

## 2. Skor ağırlıkları

- **semantic_weight = 0.7**
- **rule_weight = 0.3**

Formül:

```text
final_score = (0.7 * semantic_score) + (0.3 * rule_score)
```

**final_level** eşikleri (final_score üzerinden):

- `final_score > 0.75` → **final_level = "yüksek"**
- `0.55 ≤ final_score ≤ 0.75` → **final_level = "orta"**
- `final_score < 0.55` → **final_level = "düşük"**

---

## 3. Öneri (recommendation) mantığı

Sadece final skora değil, **hibrit** kural kullanılacak:

```text
IF final_level == "düşük":
    add recommendation (meaningfulness)

ELIF rule_level == "düşük" AND semantic_level != "high":
    add recommendation (meaningfulness)
```

Gerekçe: Semantic model yanlış pozitif verebileceği için, kural tabanlı “düşük” + semantic’in “high” olmaması da öneri tetikler.

---

## 4. Performans: keyword embedding önbelleği (ZORUNLU)

- **Her keyword yalnızca bir kez encode edilir.**
- Embedding, o keyword için tüm snippet’lerde **tekrar kullanılır**.
- Snippet’ler her seferinde encode edilir; keyword tekrar encode edilmez.

Akış (özet):

```text
keyword_embedding = cache.get(keyword)
if keyword_embedding is None:
    keyword_embedding = encode(expand_keyword(keyword))
    cache.set(keyword, keyword_embedding)

for each placement (title, meta, h1, ...):
    snippet_embedding = encode(snippet)
    semantic_score = cosine_similarity(keyword_embedding, snippet_embedding)
```

Cache: request/analiz süresiyle sınırlı (örn. `analyze_page_keywords` içinde dict) veya modül seviyesi cache; aynı keyword tekrar işlenirken yeniden encode edilmez.

---

## 5. Embedding öncesi intent genişletmesi

Keyword **doğrudan** encode edilmez. Önce **niyet ifadesine** dönüştürülür; bu ifade encode edilir.

Örnek:

- **keyword:** `"diyet yemek servisi"`
- **genişletilmiş ifade:** `"Bu metin diyet yemek servisi hizmetini anlatıyor."`

Semantic benzerlik: **genişletilmiş keyword ifadesi** ↔ **snippet** arasında hesaplanır.

Sabit şablon (Türkçe) önerisi:  
`"Bu metin {keyword} hizmetini/konusunu anlatıyor."`  
(tek bir şablon kullanılacak; gerekirse kelime türüne göre “hizmetini”/“konusunu” seçimi yapılabilir.)

---

## 6. Frontend: badge kuralları

- **semantic_level === "high"** → Badge: **"🧠 Semantic güçlü"**
- **semantic_level === "low"** → Badge: **"⚠️ Semantic zayıf"**
- **semantic_level === "medium"** → Badge **gösterilmez**; sadece nötr metin (ör. “Semantic skor: %XX”).

---

## 7. UI: skor + yorum etiketi

- **Semantic skor:** “Semantic skor: %XX” (semantic_score * 100).
- **Google uyumu (final_level’a göre):**
  - final_level **yüksek** → “Google uyumu: güçlü”
  - final_level **orta** → “Google uyumu: orta”
  - final_level **düşük** → “Google uyumu: zayıf”

Mevcut “Bağlam ve anlamlılık” bölümüne eklenir; mevcut tasarım bozulmaz.

---

## 8. Geriye dönük uyumluluk

- Yeni semantic alanları (`semantic_score`, `semantic_level`, `rule_score`, `final_score`, `final_level`, `rule_level`) **opsiyonel**.
- Bu alanlar yoksa (eski API / hata):
  - Sadece **kural tabanlı** gösterim: `level` + `reason` (mevcut davranış).
  - Eski `level` alanı, geriye uyum için korunabilir: semantic hesaplanamadığında `level = rule_level` atanır; frontend “level” veya “rule_level” ile aynı davranışı sürdürür.

Mevcut UI bu sayede kırılmaz.

---

## 9. Uygulama kısıtları

- Mevcut analyzer **refactor edilmez**; sadece semantic çağrı ve yeni alan atamaları **eklenir**.
- Dosya/Modül adları **değiştirilmez** (`page_keyword_analyzer.py`, `semantic_meaningfulness.py`).
- API sözleşmesi **değiştirilmez**; yanıt sadece **genişletilir** (yeni alanlar eklenir).

Sadece **eklemeler** yapılacak.

---

## 10. Son veri yapısı özeti

### Backend: `contexts[placement].meaningful`

```json
{
  "rule_level": "yüksek",
  "semantic_level": "high",
  "final_level": "yüksek",
  "reason": "Kelime title'da doğal bir ifade içinde.",
  "rule_score": 1.0,
  "semantic_score": 0.82,
  "final_score": 0.874
}
```

- **rule_level / reason / rule_score:** Mevcut `_meaningfulness()` çıktısından.
- **semantic_score / semantic_level:** `semantic_meaningfulness.semantic_similarity(expanded_keyword, snippet)`.
- **final_score / final_level:** 0.7 * semantic + 0.3 * rule ve eşikler.

Geriye uyum için isteğe bağlı: `"level": "yüksek"` (final_level ile aynı) korunabilir; frontend eski sürümler `level` okuyabilir.

### Frontend: `PageKeywordMeaningful` (genişletilmiş)

```ts
{
  rule_level?: "yüksek" | "orta" | "düşük";
  semantic_level?: "high" | "medium" | "low";
  final_level?: "yüksek" | "orta" | "düşük";
  reason: string;
  rule_score?: number;
  semantic_score?: number;
  final_score?: number;
  // Geriye uyum: eski "level" (final_level ile doldurulabilir veya sadece rule_level)
  level?: "yüksek" | "orta" | "düşük";
}
```

Yeni alanlar yoksa: yalnızca `level` + `reason` gösterilir (mevcut davranış).

---

## 11. Etkilenen dosyalar

| Dosya | İşlem |
|-------|--------|
| `backend/app/services/semantic_meaningfulness.py` | **Yeni.** Model singleton, keyword expand, keyword embedding cache, `semantic_similarity(expanded_keyword, snippet)`, semantic_level eşikleri. |
| `backend/app/services/page_keyword_analyzer.py` | **Sadece ekleme.** Semantic çağrı (expand + cache kullanımı), rule_score, final_score, final_level; meaningful objesine rule_level, semantic_*, final_* alanları. Mevcut `_meaningfulness` ve `level`/`reason` aynen kalır. |
| `backend/requirements.txt` | **Ekleme.** `sentence-transformers`. |
| `frontend/src/api.ts` | **Ekleme.** `PageKeywordMeaningful` için rule_level, semantic_level, final_level, rule_score, semantic_score, final_score (opsiyonel). |
| `frontend/src/components/PageKeywordCheck.tsx` | **Ekleme.** Semantic skor %XX, badge (sadece high/low), “Google uyumu: güçlü/orta/zayıf”; yeni alanlar yoksa eski davranış. |

---

## Onay

Bu plan onaylandıktan sonra uygulama adım adım kod ile yapılacaktır. Mimari ve mevcut sözleşmeler değiştirilmeyecek; yalnızca yukarıdaki eklemeler ve kurallar uygulanacaktır.
