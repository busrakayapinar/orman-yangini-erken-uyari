<div align="center">

# 🔥 Orman Yangını Erken Uyarı, Risk Haritalama ve Saha Müdahale Karar Destek Sistemi
### İklim Değişikliği ve Orman Yangınlarıyla Mücadele Platformu (OGM & Çevre STK Operasyon Ağı)

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18%2B%20%2F%20TypeScript-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![GeoJSON / GIS](https://img.shields.io/badge/GIS-GeoJSON%20%2F%20Leaflet%20%2F%20MapLibre-2E7D32?style=for-the-badge)]()
[![AI / XAI](https://img.shields.io/badge/AI%20%26%20XAI-CNN%2FYOLO%20%2B%20SHAP-FF6F00?style=for-the-badge)]()
[![Antigravity IDE](https://img.shields.io/badge/Workflow-Antigravity%20IDE%20Phased-6A1B9A?style=for-the-badge)]()

**Meteorolojik veriler, bitki örtüsü kuruluk indeksleri (NDVI/NDWI) ve uydu termal anomalilerini birleştirerek yangın riskini önceden skorlayan; rüzgar-eğim yayılım vektörleri, "altın dakika" su/orman yolu erişim analizi, ekip konuşlanma optimizasyonu, CNN/YOLO fotoğraflı ihbar ön doğrulama ve SHAP tabanlı Açıklanabilir Yapay Zeka (XAI) sunan uçtan uca karar destek platformu.**

</div>

---

## 📋 İçindekiler
1. [Proje Vizyonu ve Operasyonel Amaç](#-proje-vizyonu-ve-operasyonel-amaç)
2. [Temel Yetenekler ve Modüller](#-temel-yetenekler-ve-modüller)
3. [Sistem Mimarisi ve Klasör Yapısı](#-sistem-mimarisi-ve-klasör-yapısı)
4. [Güvenlik, Performans ve UI/UX Standartları](#-güvenlik-performans-ve-uiux-standartları)
5. [Antigravity IDE Geliştirme Yol Haritası (10 Faz)](#-antigravity-ide-geliştirme-yol-haritası-10-faz)
6. [Kurulum ve Çalıştırma](#-kurulum-ve-çalıştırma)

---

## 🎯 Proje Vizyonu ve Operasyonel Amaç
İklim değişikliğine bağlı artan sıcaklık dalgaları, düşük bağıl nem ve şiddetli rüzgar rejimleri; orman yangınlarının başlangıç hızını ve yayılım şiddetini kritik düzeyde artırmaktadır. Bu proje, **Orman Genel Müdürlüğü (OGM)** harekat merkezleri, saha ilk müdahale ekipleri ve **çevre STK'ları / gönüllü gözlem ağları** arasında tek bir gerçek zamanlı operasyonel ortak resim (Common Operational Picture) oluşturmak üzere tasarlanmıştır.

Sistem yalnızca "nerede risk var?" sorusunu değil; **"yangın hangi yöne yayılacak, en yakın su kaynağı ve orman yolu kaç dakika uzaklıkta, ekipler nereye konuşlanmalı, gönüllü ihbarı gerçek mi ve yapay zeka bu risk puanını hangi gerekçeyle üretti?"** sorularını tek ekranda yanıtlar.

---

## 🚀 Temel Yetenekler ve Modüller

| Modül | Operasyonel İşlev | Teknik Yaklaşım |
| :--- | :--- | :--- |
| **1. Çok Katmanlı Risk Motoru** | Sıcaklık, bağıl nem, rüzgar hızı, kuraklık/NDVI ve uydu termal verilerinden `0–100` arası dinamik yangın risk skoru ve risk sınıfı (`Düşük`, `Orta`, `Yüksek`, `Kritik`) üretimi. | NumPy vektörleştirilmiş ağırlıklı risk modeli + Grid/Bölge TTL Cache |
| **2. Yayılım Vektör Analizi** | Rüzgar yönü/hızı ile arazi eğimi ve bakı (aspect/slope) verisini birleştirerek olası yangın ilerleme yönü ve yayılım hızı (`m/dk`) tahmini. | Vektör bileşke hesabı + GeoJSON `LineString` / ok katmanı |
| **3. "Altın Dakika" ve İkmal Erişimi** | Yangın/risk noktasına en yakın yangın havuzu, gölet, hidrant ve orman yolu mesafesi ile arazöz ulaşım süresinin (`dk`) hesaplanması. | Haversine / ağ mesafe matrisi + kritik eşik (`<= 15 dk`) uyarısı |
| **4. Ekip Konuşlanma Optimizasyonu** | Kritik riskli sektörler, yayılım hızı ve ikmal mesafelerine göre arazöz, ilk müdahale ekibi ve hava aracı bekleme noktalarının önceliklendirilmesi. | Kısıt tabanlı skor optimizasyonu (`team_optimizer.py`) |
| **5. CNN/YOLO İhbar Ön Doğrulama** | Çevre STK'ları ve gönüllülerden gelen GPS konumlu fotoğraflı duman/ateş ihbarlarının otomatik ön taramadan geçirilerek yanlış/panik ihbarların elenmesi. | Görsel güvenlik doğrulama + CNN/YOLO çıkarım hattı + düşük-güven kuyruğu |
| **6. Açıklanabilir Yapay Zeka (XAI)** | Karar vericilere risk puanının arkasındaki temel tetikleyicileri (`Sıcaklık +28%`, `Nem +24%`, `Rüzgar +22%`, `NDVI Kuruluk +16%`) anlaşılır kartlarla sunma. | SHAP / özellik katkı ayrıştırması (`xai_explainer.py`) |
| **7. Web & Mobil Saha İstemcisi** | Komuta merkezi masaüstü arayüzü ile sahadaki gönüllü/personel için 375px mobil uyumlu web/PWA/Capacitor istemcisi. | React + TypeScript + Tailwind + Leaflet/MapLibre |

---

## 🏗️ Sistem Mimarisi ve Klasör Yapısı

```text
wildfire-early-warning/
├── .antigravityrules                  # Antigravity IDE zorunlu mimari, güvenlik ve faz kuralları
├── .antigravity/
│   └── workflow-checklist.md          # Faz geçiş ve doğrulama kontrol listesi
├── .env.example                       # Ortam değişkenleri şablonu
├── docker-compose.yml                 # Backend, Frontend ve Cache servis orkestrasyonu
├── README.md                          # Kurumsal proje dokümantasyonu
├── ANTIGRAVITY_MASTER_PROMPT.md       # Antigravity IDE başlangıç master prompt'u
├── phases/                            # Token dostu 10 fazlık uygulama planı
│   ├── faz-01-iskelet-ve-guvenlik.md
│   ├── ...
│   └── faz-10-paketleme-ve-sunum.md
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI giriş noktası, middleware ve yaşam döngüsü
│   │   ├── core/
│   │   │   ├── config.py              # Pydantic Settings konfigürasyon yönetimi
│   │   │   ├── security.py            # RBAC (OGM_OPERATOR, NGO_VOLUNTEER, ADMIN), JWT/API Key
│   │   │   ├── rate_limit.py          # İstek hız sınırlama koruması
│   │   │   └── audit.py               # Kritik işlem denetim kaydı (Audit Log)
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       └── endpoints/
│   │   │           ├── health.py      # Sistem sağlık ve modül durum kontrolü
│   │   │           ├── risk.py        # Risk skorlama ve GeoJSON katman uçları
│   │   │           ├── spread.py      # Rüzgar/eğim yayılım vektörü & altın dakika erişimi
│   │   │           ├── dispatch.py    # Müdahale ekibi konuşlanma önerileri
│   │   │           ├── reports.py     # Gönüllü GPS + fotoğraf ihbar ve CNN/YOLO doğrulama
│   │   │           └── xai.py         # SHAP / özellik önemi gerekçe uçları
│   │   ├── schemas/                   # Katı Pydantic v2 istek/yanıt veri sözleşmeleri
│   │   ├── services/                  # İzole iş mantığı ve AI/GIS motorları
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
    │   │   ├── XaiBreakdownCard.tsx   # SHAP / özellik katkı grafiği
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
- **Rol Tabanlı Yetkilendirme (RBAC):** `OGM_OPERATOR`, `NGO_VOLUNTEER` ve `ADMIN` rolleri arasında net yetki ayrımı; gönüllüler yalnızca ihbar gönderebilir ve kendi ihbar durumunu görürken, ekip konuşlanma ve kritik alarm onayları yalnızca `OGM_OPERATOR` / `ADMIN` yetkisindedir.
- **Coğrafi ve Görsel Doğrulama:** İhbar koordinatları Türkiye coğrafi sınırları (`35.8°–42.2° K`, `25.6°–44.9° D`) içinde doğrulanır; yüklenen fotoğraflarda MIME-type (`image/jpeg`, `image/png`, `image/webp`), maksimum dosya boyutu (`5 MB`) ve EXIF metadata temizliği uygulanır.
- **Sır Yönetimi ve Denetim İzleri:** Tüm anahtarlar `.env` üzerinden yönetilir; konuşlanma kararları ve ihbar doğrulama statüleri zaman damgası ile denetim günlüğüne işlenir.

### ⚡ Performans ve Token Tasarrufu
- **Vektörleştirilmiş Hesaplama & TTL Cache:** Bölge risk matrisleri NumPy ile hesaplanır ve aynı parametre/bölge sorguları TTL önbellekten milisaniyeler içinde servis edilir.
- **Tembel Yükleme (Lazy Loading):** CNN/YOLO ve SHAP hesaplama modülleri yalnızca ilgili uç çağrıldığında belleğe yüklenir; hafif çalışma modunda (`VISION_MODEL_MODE=lightweight`) düşük donanımlı ortamlarda dahi kesintisiz çalışır.
- **Faz Bazlı Antigravity Disiplini:** Her geliştirmede yalnızca tek bir faz ele alınır, ayrı Git branch açılır ve gereksiz büyük dosya yeniden yazımlarından kaçınılır.

### 🎨 UI / Kullanıcı Deneyimi (Web + Mobil)
- **Komuta Merkezi Harita Akışı:** Harita ekranın merkezindedir; katmanlar (Risk Isı/Bölge, Yayılım Vektörleri, Su & Orman Yolu Erişimi, Ekipler, Doğrulanmış İhbarlar) tek tıkla yönetilir.
- **Mobil Saha Önceliği:** `375px` mobil genişlikte yatay taşma olmadan tek elle GPS alma, kamera/galeri fotoğraf yükleme ve anlık AI ön doğrulama sonucu görüntüleme sağlanır.

---

## 🧭 Antigravity IDE Geliştirme Yol Haritası (10 Faz)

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

### 2. Backend (FastAPI) Başlatma
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scriptsctivate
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
