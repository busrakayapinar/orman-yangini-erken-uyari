# Faz 03 — Vektörleştirilmiş Yangın Risk Motoru ve GeoJSON Harita Katmanı(1.hafta)
- **Git Branch:** `feat/faz-03-risk-engine`
- **Tahmini Kapsam:** Meteoroloji + NDVI + uydu termal anomali risk hesaplama motoru, TTL cache ve GeoJSON servisi.

## 🎯 Hedefler
1. Sıcaklık, bağıl nem, rüzgar hızı, NDVI kuruluk indeksi ve uydu termal anomali girdilerinden `0–100` arası risk skoru üreten NumPy tabanlı `risk_engine.py` servisini yazmak.
2. Risk skorlarını operasyonel seviyelere (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`) ayırmak.
3. Örnek orman bölgelerini içeren `mock_regions.geojson` ile `GET /api/v1/risk/regions` ve `POST /api/v1/risk/evaluate` uçlarını oluşturmak.
4. Tekrarlanan bölge sorgularında gecikmeyi düşürmek için TTL önbellekleme eklemek.

## 📁 Oluşturulacak Dosyalar
- `backend/app/schemas/risk.py`
- `backend/app/services/risk_engine.py`
- `backend/app/data/mock_regions.geojson`
- `backend/app/api/v1/endpoints/risk.py`
- `backend/tests/test_risk.py`

## ✅ Kabul Kriterleri
- Yüksek sıcaklık + düşük nem + yüksek rüzgar senaryosunda skor `>= 75 (CRITICAL)` döner.
- GeoJSON çıktısı geçerli `FeatureCollection` formatındadır.
