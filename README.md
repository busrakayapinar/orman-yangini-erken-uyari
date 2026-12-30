<div align="center">

# 🔥 Orman Yangını Erken Uyarı, Risk Haritalama ve Saha Müdahale Karar Destek Sistemi
### İklim Değişikliği ve Orman Yangınlarıyla Mücadele Platformu (OGM & Çevre STK Operasyon Ağı)

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18%2B%20%2F%20TypeScript-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![GeoJSON / GIS](https://img.shields.io/badge/GIS-GeoJSON%20%2F%20Leaflet-2E7D32?style=for-the-badge)]()
[![AI / XAI](https://img.shields.io/badge/XAI-%C3%96zellik%20Katk%C4%B1s%C4%B1-FF6F00?style=for-the-badge)]()
[![Antigravity IDE](https://img.shields.io/badge/Workflow-Antigravity%20IDE%20Phased-6A1B9A?style=for-the-badge)]()

**Sıcaklık, nem, rüzgar, bitki örtüsü kuruluğu (NDVI) ve termal anomali girdilerinden yangın riskini skorlayan; rüzgar-eğim yayılım vektörleri, "altın dakika" su/orman yolu erişim analizi, ekip konuşlanma önerisi, fotoğraflı ihbar ön değerlendirmesi ve risk puanının gerekçesini sunan karar destek prototipi.**

### 🌐 [Canlı Demo](https://orman-yangini-erken-uyari.onrender.com) · [API Dokümantasyonu](https://orman-yangini-api.onrender.com/docs)

</div>

> **Bu proje bir prototiptir; resmî bir OGM uygulaması değildir ve gerçek yangın ihbarı için kullanılmamalıdır. Yangın görürseniz 112'yi arayın.**
>
> Haritadaki bölge, su kaynağı ve yol verileri örnektir. Ücretsiz sunucu boşta kalınca uyuduğu için ilk açılış bir dakika kadar sürebilir. Demoya gerçek kimlik bilgisi girmeyin.

---

## 📋 İçindekiler
1. [Proje Vizyonu ve Operasyonel Amaç](#-proje-vizyonu-ve-operasyonel-amaç)
2. [Temel Yetenekler ve Modüller](#-temel-yetenekler-ve-modüller)
3. [Sistem Mimarisi ve Klasör Yapısı](#-sistem-mimarisi-ve-klasör-yapısı)
4. [Güvenlik, Performans ve UI/UX Standartları](#-güvenlik-performans-ve-uiux-standartları)
5. [Antigravity IDE Geliştirme Yol Haritası (10 Faz)](#-antigravity-ide-geliştirme-yol-haritası-10-faz)
6. [Kurulum ve Çalıştırma](#-kurulum-ve-çalıştırma)
7. [Canlıya Alma (Render)](#-canlıya-alma-render)
8. [Bilinen Sınırlamalar](#-bilinen-sınırlamalar)

---

## 🎯 Proje Vizyonu ve Operasyonel Amaç
İklim değişikliğine bağlı artan sıcaklık dalgaları, düşük bağıl nem ve şiddetli rüzgar rejimleri; orman yangınlarının başlangıç hızını ve yayılım şiddetini kritik düzeyde artırmaktadır. Bu proje, **Orman Genel Müdürlüğü (OGM)** harekat merkezleri, saha ilk müdahale ekipleri ve **çevre STK'ları / gönüllü gözlem ağları** arasında tek bir gerçek zamanlı operasyonel ortak resim (Common Operational Picture) oluşturmayı hedefler.

Sistem yalnızca "nerede risk var?" sorusunu değil; **"yangın hangi yöne yayılacak, en yakın su kaynağı ve orman yolu kaç dakika uzaklıkta, ekipler nereye konuşlanmalı, gönüllü ihbarı gerçek mi ve yapay zeka bu risk puanını hangi gerekçeyle üretti?"** sorularını tek ekranda yanıtlar.

---

## 🚀 Temel Yetenekler ve Modüller

| Modül | Operasyonel İşlev | Teknik Yaklaşım |
| :--- | :--- | :--- |
| **1. Çok Katmanlı Risk Motoru** | Sıcaklık, bağıl nem, rüzgar hızı, kuraklık/NDVI ve termal anomali girdilerinden `0–100` arası dinamik yangın risk skoru ve risk sınıfı (`Düşük`, `Orta`, `Yüksek`, `Kritik`) üretimi. | NumPy vektörleştirilmiş ağırlıklı risk modeli + Grid/Bölge TTL Cache |
| **2. Yayılım Vektör Analizi** | Rüzgar yönü/hızı ile arazi eğimi ve bakı (aspect/slope) verisini birleştirerek olası yangın ilerleme yönü ve yayılım hızı (`m/dk`) tahmini. | Vektör bileşke hesabı + GeoJSON `LineString` / ok katmanı |
| **3. "Altın Dakika" ve İkmal Erişimi** | Yangın/risk noktasına en yakın yangın havuzu, gölet, hidrant ve orman yolu mesafesi ile arazöz ulaşım süresinin (`dk`) hesaplanması. | Haversine / ağ mesafe matrisi + kritik eşik (`<= 15 dk`) uyarısı |
| **4. Ekip Konuşlanma Optimizasyonu** | Kritik riskli sektörler, yayılım hızı ve ikmal mesafelerine göre arazöz, ilk müdahale ekibi ve hava aracı bekleme noktalarının önceliklendirilmesi. | Kısıt tabanlı skor optimizasyonu (`team_optimizer.py`) |
| **5. Fotoğraflı İhbar Ön Değerlendirmesi** | Çevre STK'ları ve gönüllülerden gelen GPS konumlu fotoğraflı duman/ateş ihbarlarının otomatik ön taramadan geçirilerek yanlış/panik ihbarların elenmesi. | Görsel güvenlik doğrulama + renk/doku kurallarına dayalı hafif mod + düşük-güven kuyruğu. CNN/YOLO için bağlantı noktası hazır, eğitilmiş model dahil değil |
| **6. Açıklanabilir Yapay Zeka (XAI)** | Karar vericilere risk puanının arkasındaki temel tetikleyicileri (`Sıcaklık +28%`, `Nem +24%`, `Rüzgar +22%`, `NDVI Kuruluk +16%`) anlaşılır kartlarla sunma. | Ağırlıklı modelin özellik katkı ayrıştırması (`xai_explainer.py`); `shap` paketi kurulu değil |
| **7. Web & Mobil Saha İstemcisi** | Komuta merkezi masaüstü arayüzü ile sahadaki gönüllü/personel için 375px mobil uyumlu web/PWA istemcisi (Capacitor APK için kılavuz). | React + TypeScript + Tailwind + Leaflet |
| **8. Üyelik ve İhbar Güvenliği** | TC Kimlik No, telefon ve şifreyle üyelik; OGM operatörü kaydı için davet kodu; ihbarda hesapla eşleşen TC zorunluluğu. | JWT + RBAC, TC kontrol basamağı denetimi, TC'nin anahtarlı özetle saklanması |

---

## 🏗️ Sistem Mimarisi ve Klasör Yapısı

```text
wildfire-early-warning/
├── .antigravityrules                  # Antigravity IDE zorunlu mimari, güvenlik ve faz kuralları
├── .antigravity/
│   └── workflow-checklist.md          # Faz geçiş ve doğrulama kontrol listesi
├── .env.example                       # Ortam değişkenleri şablonu
├── render.yaml                        # Render (backend) dağıtım tanımı
├── docker-compose.yml                 # Backend ve Frontend servis orkestrasyonu
├── README.md                          # Kurumsal proje dokümantasyonu
├── ANTIGRAVITY_MASTER_PROMPT.md       # Antigravity IDE başlangıç master prompt'u
├── phases/                            # Token dostu 10 fazlık uygulama planı
│   ├── faz-01-iskelet-ve-guvenlik.md
│   ├── ...
│   └── faz-10-entegrasyon-docker-ve-mobil-paket.md
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI giriş noktası, middleware ve yaşam döngüsü
│   │   ├── core/
│   │   │   ├── config.py              # Pydantic Settings konfigürasyon yönetimi
│   │   │   ├── security.py            # RBAC (OGM_OPERATOR, NGO_VOLUNTEER, ADMIN), JWT
│   │   │   ├── tc_identity.py         # TC Kimlik No denetimi ve maskeleme
│   │   │   ├── rate_limit.py          # İstek hız sınırlama koruması
│   │   │   └── audit.py               # Kritik işlem denetim kaydı (Audit Log)
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       └── endpoints/
│   │   │           ├── health.py      # Sistem sağlık ve modül durum kontrolü
│   │   │           ├── auth.py        # Üyelik, giriş, şifre yenileme ve denetim kaydı
│   │   │           ├── risk.py        # Risk skorlama ve GeoJSON katman uçları
│   │   │           ├── spread.py      # Rüzgar/eğim yayılım vektörü
│   │   │           ├── access.py      # "Altın dakika" su ve yol erişim analizi
│   │   │           ├── dispatch.py    # Müdahale ekibi konuşlanma önerileri
│   │   │           ├── reports.py     # TC doğrulamalı GPS + fotoğraf ihbarı ve ön değerlendirme
│   │   │           └── xai.py         # Özellik katkısı gerekçe uçları
│   │   ├── schemas/                   # Katı Pydantic v2 istek/yanıt veri sözleşmeleri
│   │   ├── services/                  # İş mantığı motorları, hesap deposu ve e-posta gönderimi
│   │   └── data/                      # Örnek bölge, su kaynağı ve orman yolu GeoJSON setleri
│   ├── tests/                         # Pytest birim ve entegrasyon testleri
│   └── requirements.txt
└── frontend/
    ├── package.json
    ├── src/
    │   ├── types/                     # API ve GeoJSON tip tanımları
    │   ├── services/                  # Merkezi HTTP istemcisi ve hata yakalayıcılar
    │   ├── components/
    │   │   ├── MapCanvas.tsx          # Çok katmanlı etkileşimli GIS haritası
    │   │   ├── LayerControlBar.tsx    # Katman aç/kapa ve filtre çubuğu
    │   │   ├── RiskSidePanel.tsx      # Bölge özeti ve "Altın Dakika" erişim kartı
    │   │   ├── XaiBreakdownCard.tsx   # Özellik katkı grafiği
    │   │   ├── DispatchPanel.tsx      # Ekip konuşlanma öneri ve onay paneli
    │   │   └── ReportModal.tsx        # Gönüllü GPS + fotoğraf ihbar akışı
    │   └── pages/
    │       ├── DashboardPage.tsx      # OGM Komuta Merkezi görünümü
    │       └── FieldReportPage.tsx    # Mobil uyumlu saha ihbar ekranı
    └── mobile/
        └── README_MOBILE.md           # PWA & Android APK (Capacitor) paketleme kılavuzu
```

---

## 🛡️ Güvenlik, Performans ve UI/UX Standartları

### 🔐 Güvenlik Mimarisi
- **Rol Tabanlı Yetkilendirme (RBAC):** `OGM_OPERATOR`, `NGO_VOLUNTEER` ve `ADMIN` rolleri arasında net yetki ayrımı; gönüllüler ihbar gönderip ihbar listesini görebilirken, ekip konuşlanma onayı ve ihbar durumunu değiştirme yalnızca `OGM_OPERATOR` / `ADMIN` yetkisindedir.
- **Coğrafi ve Görsel Doğrulama:** İhbar koordinatları Türkiye coğrafi sınırları (`35.8°–42.2° K`, `25.6°–44.9° D`) içinde doğrulanır; yüklenen fotoğraflarda MIME-type (`image/jpeg`, `image/png`, `image/webp`), maksimum dosya boyutu (`5 MB`) ve EXIF metadata temizliği uygulanır.
- **Üyelik Kuralları:** `ADMIN` rolüyle kayıt olunamaz; `OGM_OPERATOR` kaydı `OPERATOR_INVITE_CODE` ister, kod tanımlı değilse kapalıdır.
- **TC Kimlik No:** İhbarda zorunludur ve giriş yapılan hesapla eşleşmelidir. Hesapta açık halde değil anahtarlı özet olarak, ihbarda maskeli tutulur; diğer gönüllülere gösterilmez.
- **Sır Yönetimi ve Denetim İzleri:** Tüm anahtarlar ortam değişkenleriyle yönetilir; konuşlanma kararları ve ihbar doğrulama statüleri zaman damgası ile denetim günlüğüne işlenir.

### ⚡ Performans ve Token Tasarrufu
- **Vektörleştirilmiş Hesaplama & TTL Cache:** Bölge risk matrisleri NumPy ile hesaplanır ve aynı parametre/bölge sorguları TTL önbellekten milisaniyeler içinde servis edilir.
- **Tembel Yükleme (Lazy Loading):** Varsayılan hafif mod (`VISION_MODEL_MODE=lightweight`) düşük donanımda çalışır. İsteğe bağlı CNN/YOLO modeli yalnızca `cnn_yolo` modu seçildiğinde ve model eklendiğinde yüklenir.
- **Faz Bazlı Antigravity Disiplini:** Her geliştirmede yalnızca tek bir faz ele alınır, ayrı Git branch açılır ve gereksiz büyük dosya yeniden yazımlarından kaçınılır.

### 🎨 UI / Kullanıcı Deneyimi (Web + Mobil)
- **Komuta Merkezi Harita Akışı:** Harita ekranın merkezindedir; katmanlar (Risk Isı/Bölge, Yayılım Vektörleri, Su & Orman Yolu Erişimi, Ekipler, Doğrulanmış İhbarlar) tek tıkla yönetilir.
- **Mobil Saha Önceliği:** `375px` mobil genişlikte yatay taşma olmadan tek elle GPS alma, kamera/galeri fotoğraf yükleme ve anlık ön değerlendirme sonucu görüntüleme sağlanır.

---

## 🧭 Antigravity IDE Geliştirme Yol Haritası (10 Faz)

> Bu bölüm başlangıçtaki planı gösterir; bugünkü durum için [Bilinen Sınırlamalar](#-bilinen-sınırlamalar) bölümüne bakın.

1. **Faz 01 (1.hafta) (`feat/faz-01-skeleton`):** Proje iskeleti, `.antigravityrules`, Pydantic ayarları, `/health` ucu ve temel test altyapısı.
2. **Faz 02 (1.hafta) (`feat/faz-02-security-rbac`):** Rol tabanlı erişim (`OGM_OPERATOR`, `NGO_VOLUNTEER`, `ADMIN`), hız sınırlama, Türkiye GPS sınır doğrulama ve audit log altyapısı.
3. **Faz 03 (1.hafta) (`feat/faz-03-risk-engine`):** Meteorolojik + NDVI + uydu termal verileriyle vektörleştirilmiş yangın risk skorlama motoru, TTL cache ve GeoJSON bölge katmanı.
4. **Faz 04 (1.hafta) (`feat/faz-04-spread-vectors`):** Rüzgar hızı/yönü ve arazi eğimi/bakı verisiyle yangın yayılım vektörü hesaplama servisi ve GeoJSON ok katmanı.
5. **Faz 05 (2.hafta) (`feat/faz-05-golden-minute-access`):** Su kaynakları (gölet, hidrant, depo) ve orman yollarına mesafe ile "altın dakika" müdahale süresi hesaplama servisi.
6. **Faz 06 (2.hafta) (`feat/faz-06-team-dispatch`):** Yüksek riskli sektörler ve erişim sürelerine göre arazöz / ilk müdahale ekibi konuşlanma optimizasyonu ve operatör onay ucu.
7. **Faz 07 (2.hafta) (`feat/faz-07-vision-reports`):** Gönüllü/STK GPS + fotoğraf ihbar yükleme güvenliği (MIME, boyut, EXIF temizleme) ve CNN/YOLO duman/ateş ön doğrulama hattı.
8. **Faz 08 (3.hafta) (`feat/faz-08-xai-explainer`):** SHAP / özellik katkı ayrıştırmasıyla risk puanını karar vericiye gerekçelendiren Açıklanabilir Yapay Zeka (XAI) servisi.
9. **Faz 09 (3.hafta) (`feat/faz-09-frontend-command-ui`):** Web komuta merkezi haritası, katman kontrol çubuğu, XAI gerekçe kartı, altın dakika paneli ve mobil uyumlu saha ihbar ekranı.
10. **Faz 10 (3.hafta) (`feat/faz-10-e2e-mobile-release`):** Uçtan uca entegrasyon testleri, Docker Compose paketi ve PWA / Android APK (Capacitor) derleme hazırlığı.

---

## ⚙️ Kurulum ve Çalıştırma

### 1. Ortam Değişkenlerini Hazırlama
```bash
cp .env.example .env
```

| Değişken | Ne işe yarar | Boş bırakılırsa |
| :--- | :--- | :--- |
| `SECRET_KEY` | JWT imzası ve TC özeti | Canlıda mutlaka güçlü bir değer verin |
| `OPERATOR_INVITE_CODE` | OGM operatörü kaydı için davet kodu | Operatör kaydı kapalı kalır |
| `DATABASE_URL` | Hesapların tutulduğu PostgreSQL adresi | Hesaplar bellekte tutulur, yeniden başlatınca silinir |
| `BREVO_API_KEY`, `MAIL_FROM` | Kayıt ve şifre yenileme kodunu e-postayla gönderir | Canlıda kayıt kodsuz tamamlanır, şifre yenileme kapalı kalır |

### 2. Backend (FastAPI) Başlatma
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Testleri Çalıştırma
```bash
cd backend
pytest -v
```

### 4. Frontend (Web & Mobil Uyumlu Arayüz) Başlatma
```bash
cd frontend
npm install
npm run dev
```

Arayüz `http://localhost:5173`, API dokümantasyonu `http://localhost:8000/docs` adresinde açılır. İkisini birlikte Docker ile başlatmak için depo kökünde `docker compose up --build` çalıştırın.

---

## 🚢 Canlıya Alma (Render)

Canlı sürüm Render'ın ücretsiz planında iki servisten oluşur:

| Servis | Tür | Ayar |
| :--- | :--- | :--- |
| `orman-yangini-api` | Docker web servisi | `render.yaml` ile kurulur; `SECRET_KEY` ve `OPERATOR_INVITE_CODE` Render tarafından üretilir |
| `orman-yangini-erken-uyari` | Statik site | Derleme: `cd frontend && npm ci && npm run build` · Yayın klasörü: `frontend/dist` · Ortam değişkeni: `VITE_API_BASE_URL=https://<api-adresi>/api/v1` |

Yeni kod `main` dalına gönderildikten sonra her iki serviste **Manual Deploy → Deploy latest commit** seçilir.

---

## ⚠️ Bilinen Sınırlamalar

- **Örnek veri:** Canlı meteoroloji, uydu veya OGM verisi bağlı değildir; harita `backend/app/data/` altındaki örnek dosyaları kullanır.
- **Eğitilmiş yapay zekâ modeli yok:** Fotoğraf değerlendirmesi renk/doku kurallarına, risk puanı ağırlıklı bir formüle dayanır. Sonuçlar gerçek yangın verisiyle doğrulanmamıştır.
- **Kalıcı olmayan kayıtlar:** İhbarlar ve denetim kayıtları bellekte tutulur. Canlı demoda veritabanı bağlı olmadığı için hesaplar da sunucu yeniden başlayınca silinir.
- **Kimlik doğrulaması sınırlı:** TC Kimlik No yalnızca biçim ve kontrol basamağı açısından denetlenir; ad soyadla eşleştiği doğrulanmaz. Telefon numarası da doğrulanmaz.
- **E-posta kodu kapalı:** Kod hazırdır, ancak canlı demoda e-posta servisi ayarlı olmadığı için kayıt kodsuzdur ve şifre yenileme çalışmaz.
