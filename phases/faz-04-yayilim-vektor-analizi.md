# Faz 04 — Rüzgar ve Arazi Eğimi Tabanlı Yangın Yayılım Vektörleri(1.hafta)
- **Git Branch:** `feat/faz-04-spread-vectors`
- **Tahmini Kapsam:** Rüzgar yönü/hızı ile arazi eğimi/bakı etkisini birleştiren yayılım vektörü motoru.

## 🎯 Hedefler
1. Rüzgar azimut açısı (`0–360°`), rüzgar hızı (`km/sa`) ve arazi eğim yüzdesinden (`%`) bileşke yayılım yönü (`bearing`) ve ilerleme hızı (`m/dk`) hesaplayan `spread_vector.py` servisini geliştirmek.
2. Haritada ok/poligon olarak çizilebilecek başlangıç-bitiş koordinatlı GeoJSON `LineString` vektörleri üretmek.
3. `POST /api/v1/spread/predict` ucunu ve birim testlerini oluşturmak.

## 📁 Oluşturulacak Dosyalar
- `backend/app/schemas/spread.py`
- `backend/app/services/spread_vector.py`
- `backend/app/api/v1/endpoints/spread.py`
- `backend/tests/test_spread.py`

## ✅ Kabul Kriterleri
- Yokuş yukarı ve rüzgarla aynı yöndeki senaryoda yayılım hızı düz araziye göre anlamlı biçimde yüksek hesaplanır.
