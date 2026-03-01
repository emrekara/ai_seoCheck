# Semantic Meaningfulness — Kalibrasyon ve Tutarlılık Planı

Mevcut mimari ve formüller korunur; sadece eşikler, kısa snippet koruması ve semantic tutarlılık analizi **eklenir**. Refactor yok.

---

## Adım 1 — Türkçe eşik kalibrasyonu

**Dosya:** `backend/app/services/semantic_meaningfulness.py`

**Kaldırılacak (sabitler):**
- `SEMANTIC_HIGH = 0.75`
- `SEMANTIC_MEDIUM = 0.55`

**Yeni (zorunlu):**

| semantic_score        | semantic_level |
|-----------------------|----------------|
| `>= 0.68`             | **high**       |
| `0.50 <= score < 0.68`| **medium**     |
| `< 0.50`              | **low**        |

**Gerekçe:** Türkçe embedding’lerde kosinüs benzerliği genelde daha düşük; eşikler buna göre düşürülüyor.

**Uygulama:** `_score_to_level(score)` ve sabitler güncellenecek; başka dosyada değişiklik yok.

---

## Adım 2 — Kısa snippet koruması (kritik)

**Dosya:** `backend/app/services/semantic_meaningfulness.py`

**Davranış:** `semantic_similarity(keyword, snippet, ...)` içinde, **embedding/benzerlik hesaplamadan önce**:

```
IF snippet kelime sayısı < 5:
    encoding yapma
    return {
      "semantic_score": 0.5,
      "semantic_level": "medium",
      "semantic_skipped": true,
      "semantic_reason": "snippet_too_short"
    }
```

- Snippet boş/çok kısa ise encoding çağrılmayacak (yanlış düşük skor önlenir).
- Mevcut akış bozulmayacak; diğer durumlarda çıktıya sadece `semantic_skipped` / `semantic_reason` (isteğe bağlı) eklenir.

**Kelime sayısı:** `len(snippet.strip().split())` veya eşdeğeri.

---

## Adım 3 — Semantic tutarlılık (yeni özellik)

**Amaç:** Sayfa bölümleri (title, h1, headings, body) arasında semantic anlamın tutarlılığını ölçmek.

**Kullanılan bölümler:** title, h1, headings, body (meta dahil değil).

**Algoritma:**
1. İlgili placement’lar için **mevcut** `semantic_score` değerleri toplanır (yeniden encoding yok).
2. Toplanan skorlardan: `spread = max(scores) - min(scores)`.
3. Tutarlılık seviyesi:
   - `spread <= 0.15` → **high**
   - `0.15 < spread <= 0.30` → **medium**
   - `spread > 0.30` → **low**
4. `reason`: Türkçe kısa açıklama (ör. "Title semantic güçlü ama içerik semantik olarak zayıf.").

**Çıktı (her keyword için):**

```json
"semantic_consistency": {
  "consistency_level": "high | medium | low",
  "spread": 0.12,
  "reason": "..."
}
```

**Geriye uyum:** Alan opsiyonel; hesaplanamazsa (örn. yeterli placement yok) eklenmeyebilir.

---

## Adım 4 — Final skor kararlılığı

**Değişmeyecek:**
- Kural ağırlığı (0.3) ve semantic ağırlığı (0.7).
- `final_score = 0.7 * semantic_score + 0.3 * rule_score` formülü.
- Öneri mantığı (final_level / rule_level + semantic_level).

Sadece semantic tarafındaki eşik ve kısa-snippet davranışı iyileşiyor; final skor formülü ve öneri kuralları aynı kalacak.

---

## Adım 5 — Çıktı genişletmesi

**meaningful objesi içinde (opsiyonel alanlar):**
- `semantic_skipped?: boolean`
- `semantic_reason?: string`

**Rapor seviyesi:** Her **keyword** için (yani `result.per_keyword[i]` içinde) opsiyonel:
- `semantic_consistency?: { consistency_level, spread, reason }`

Böylece rapor cevabında tutarlılık bilgisi var; geriye dönük uyum için hepsi opsiyonel.

---

## Adım 6 — Frontend (minimal)

**Dosya:** `frontend/src/components/PageKeywordCheck.tsx`

1. **Semantic atlandığında:**  
   `semantic_skipped === true` ise ilgili bağlam satırında şu metin gösterilecek:  
   `(Semantic analiz atlandı — snippet kısa)`

2. **Yeni blok — "Semantic Tutarlılık":**  
   "Bağlam ve anlamlılık" bölümünde, mevcut kart stiline uygun:
   - Başlık: **Semantic Tutarlılık**
   - Gösterim: **Güçlü / Orta / Zayıf** (consistency_level’a göre)
   - spread değeri (örn. "Spread: 0.12")
   - Varsa `reason` kısa metin

Mevcut tasarım ve kart yapısı korunacak; sadece bu metin ve blok eklenir.

---

## Adım 7 — Performans kuralı

- Keyword embedding cache **aynen** kalacak; ek encoding yok.
- Semantic tutarlılık, **zaten hesaplanmış** placement bazlı `semantic_score` değerleri kullanacak; metin yeniden encode edilmeyecek.
- Kısa snippet guard ile 5 kelimeden kısa snippet’ler hiç encode edilmeyecek.

---

## Tutarlılık hesaplamasının yeri (Step 2 açıklama)

**Nereye eklenecek:** `page_keyword_analyzer.py` içinde, **her keyword için** `result["per_keyword"].append(...)` yapıldıktan **hemen sonra** değil; döngü içinde, **o keyword’ün tüm placement’ları bittikten sonra**, aynı döngü iterasyonunda.

**Mantık:**
- Bir keyword için `contexts` (title, meta, h1, headings, body) zaten doldurulmuş oluyor.
- Aynı iterasyonun sonunda, bu keyword’e ait **title, h1, headings, body** (meta hariç) için `meaningful[*].semantic_score` değerleri toplanacak.  
  (`semantic_skipped` olan placement’lar ya 0.5 kabul edilecek ya da spread hesabına dahil edilmeyecek — plan: skipp edilenler 0.5 ile dahil edilir, böylece spread formülü tek kalır.)
- Bu skorlardan `spread = max - min` ve `consistency_level` + `reason` hesaplanacak.
- Hesaplanan `semantic_consistency` objesi, **aynı keyword’ün** `result["per_keyword"]` elemanına (yani az önce append edilen objeye) **ek alan** olarak yazılacak.

**Akış özeti:**
1. `for kw in keywords:` döngüsünde, mevcut gibi önce tüm placement’lar için context + meaningful hesaplanıyor.
2. Bu keyword için `contexts` tamamlandıktan sonra, aynı döngü içinde:
   - title, h1, headings, body’den `semantic_score` (ve gerekirse semantic_skipped durumu) toplanıyor.
   - En az iki placement varsa `spread` ve `consistency_level` + `reason` hesaplanıyor.
   - `semantic_consistency` dict’i oluşturuluyor.
3. `result["per_keyword"].append({ ..., "contexts": contexts, "semantic_consistency": semantic_consistency })` ile tek append’te hem contexts hem semantic_consistency gönderiliyor.

Böylece tutarlılık, mevcut skorlara dayanır; ek embedding çağrısı olmaz.

---

## Etkilenecek dosyalar

| Dosya | Değişiklik |
|-------|------------|
| `backend/app/services/semantic_meaningfulness.py` | Eşikler (0.68 / 0.50), kısa snippet guard, çıktıda `semantic_skipped`, `semantic_reason`. |
| `backend/app/services/page_keyword_analyzer.py` | Her keyword sonunda semantic_consistency hesaplama; meaningful’e `semantic_skipped`/`semantic_reason` aktarımı; append’e `semantic_consistency` eklenmesi. |
| `frontend/src/api.ts` | (Opsiyonel) `PageKeywordMeaningful` ve per-keyword tipine `semantic_skipped?`, `semantic_reason?`, `semantic_consistency?`. |
| `frontend/src/components/PageKeywordCheck.tsx` | Semantic atlandı mesajı; "Semantic Tutarlılık" bloğu (Güçlü/Orta/Zayıf + spread). |

---

## Onay

Bu plan onaylandıktan sonra yukarıdaki dosyalarda sadece bu eklemeler uygulanacak; mimari ve mevcut formüller değiştirilmeyecek.
