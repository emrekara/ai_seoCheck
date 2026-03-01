# Plesk’te Git ile Kurulum — Ne Yapmalısınız?

Projeyi Plesk’te **Git** ile ekleyip subdomain’de çalıştırmak için sadece aşağıdaki adımları uygulayın. Güncelleme için Plesk’ten **Pull** çektiğinizde aynı adımlar (4 ve 5) tekrarlanır.

---

## 1. Subdomain oluştur

- Plesk → **Domains** → **Subdomains** → **Add Subdomain**
- Subdomain adı yazın (örn. `seo` → `seo.siteniz.com`)
- **Document root** boş bırakabilir veya örn. `seo-app` gibi bir klasör adı verin; Git repo’yu bu alana veya altına deploy edeceksiniz.

---

## 2. Git repo’yu Plesk’e ekle

- Plesk → **Git** (veya ilgili domain/subdomain → **Git**)
- **Add Repository** (veya **Install**)
- **Repository URL:** Projenin Git adresi (örn. `https://github.com/KULLANICI/ai_seoMaping.git`)
- **Branch:** `main` (veya kullandığınız branch)
- **Destination path / Document root:** Subdomain’in kökü olacak klasör (Plesk’in verdiği path, örn. `httpdocs` veya `seo-app`). Repo bu klasöre clone edilir.
- **Deploy** / **Checkout** ile ilk çekimi yapın.

---

## 3. .env dosyasını oluştur

- Repoda `.env` yok (güvenlik); **bir kez sizin oluşturmanız gerekir** ve Plesk’te Pull yaptığınızda silinmez.
- **Dosya:** Repo’nun Plesk’te açıldığı klasörün **kökünde** `.env` adıyla.
- İçeriği: `.env.example` dosyasına bakıp aynı değişkenleri kopyalayın; `REDIS_URL`, `SERP_API_KEY`, `PAGESPEED_API_KEY` vb. kendi değerlerinizle doldurun.
- Plesk **Dosya Yöneticisi** ile bu klasöre gidip yeni dosya oluşturup adını `.env` yapabilir veya SSH/terminal ile `cp .env.example .env` ve `nano .env` kullanabilirsiniz.

---

## 4. Docker ile çalıştırma (önerilen)

- Plesk **SSH Terminal**’i açın (veya kendi SSH ile sunucuya bağlanın).
- Repo’nun clone edildiği klasöre gidin (Plesk Git’te gösterilen path, örn. `cd /var/www/vhosts/siteniz.com/seo-app`).
- Komutları çalıştırın:

```bash
cd /var/www/vhosts/siteniz.com/seo-app   # Plesk’teki gerçek path’i yazın
docker compose up -d --build
```

- Tarayıcıda **http** ile kontrol edin: `http://sunucu-ip:5173` veya `http://ai-seo.emrekara.com.tr:5173`  
  **Önemli:** Port 5173 sadece **HTTP** sunar; **https://...:5173** kullanırsanız `ERR_SSL_PROTOCOL_ERROR` alırsınız. Test için mutlaka **http** yazın.

---

## 5. Subdomain’i uygulamaya bağla (Docker Proxy)

- Plesk → **Dev Tools** → **Docker Proxy Rules** (veya domain/subdomain altında **Docker**)
- **Yeni kural ekle** → Container listesinde sadece plesk-portainer varsa **5b** kullanın.
- **Container:** `ai-seoemrekaracomtr-frontend-1`, **Port:** 5173 (listede varsa).

**5b — Konteyner listede yoksa (Nginx proxy):** Plesk’te `location /` zaten tanımlı olduğu için ekstra `location /` **duplicate** hatası verir; Proxy mode kapalı olsa bile bazı sürümlerde hata devam eder. **5c (alt yol)** her zaman çalışır.

**Önce deneyin:** Proxy mode **kapalı** → Ek Nginx yönergelerine `location / { ... proxy_pass ... }` ekleyin. Hâlâ "duplicate location" alırsanız **5c**’ye geçin.

**5c — Alt yol ile (duplicate devam ederse):** Root yerine `/seo/` alt yolunu kullanın; böylece ikinci bir `location /` eklemeden proxy tanımlanır.

1. Plesk → **Domains** → **ai-seo.emrekara.com.tr** → **Hosting & DNS** → **Apache & Nginx** → **Ek Nginx yönergeleri**. Mevcut `location /` bloğunu **silin**, yerine **sadece** şunu ekleyin:

```nginx
location /seo/ {
    proxy_pass http://127.0.0.1:5173/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

2. **Apply** ile kaydedin.
3. Frontend’i **base path** ile yeniden build edin (aşağıda).
4. Uygulamayı şu adresten açın: **https://ai-seo.emrekara.com.tr/seo/** (sonunda `/` olsun).

**Frontend’i /seo/ için build etmek (Docker):** Proje kökündeki `.env` dosyasına `VITE_BASE_PATH=/seo/` satırını ekleyin. Sonra `docker compose up -d --build` çalıştırın. Frontend image’ı bu base path ile build edilir. (Yerel build: `cd frontend && VITE_BASE_PATH=/seo/ npm run build`.)

---

## 6. Sonraki güncellemeler (Pull sonrası)

- Plesk **Git** bölümünden **Pull** (veya **Update**) yapın.
- Sonra sunucuda (SSH / Plesk Terminal):

```bash
cd /var/www/vhosts/siteniz.com/seo-app   # kendi path’iniz
docker compose up -d --build
```

İsterseniz proje kökündeki `./deploy-docker.sh` script’ini kullanabilirsiniz; script `git pull` + `docker compose up -d --build` yapar. Plesk’ten Pull yaptıysanız sadece `docker compose up -d --build` yeterlidir.

---

## Özet — Sizin yapacaklarınız

| Sıra | Ne yapacaksınız |
|------|------------------|
| 1 | Subdomain oluştur (Domains → Subdomains). |
| 2 | Git repo ekle (Git → Add Repository: URL, branch, hedef klasör) ve ilk Deploy. |
| 3 | Repo klasörü kökünde `.env` oluştur; `.env.example`’a göre doldur. |
| 4 | SSH/Terminal’de repo klasörüne girip `docker compose up -d --build` çalıştır. |
| 5 | Docker Proxy Rules’da subdomain’i `http://127.0.0.1:5173` hedefine yönlendir. |
| 6 | Her güncellemede: Plesk’te Pull → SSH’de aynı klasörde `docker compose up -d --build`. |

Bu adımlar Plesk’te Git ile ekleme ve Pull sonrası çalışmaya devam etmek için yeterlidir.
