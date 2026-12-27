# Faz 07 — Gönüllü/STK GPS + Fotoğraflı İhbar ve CNN/YOLO Ön Doğrulama(2.hafta)
- **Git Branch:** `feat/faz-07-vision-reports`
- **Tahmini Kapsam:** Fotoğraflı duman/ateş ihbar yükleme güvenliği ve CNN/YOLO ön doğrulama motoru.

## 🎯 Hedefler
1. Gönüllü/STK ihbarlarında MIME-type (`JPEG/PNG/WEBP`), maksimum dosya boyutu (`5 MB`), EXIF temizleme ve Türkiye GPS koordinat doğrulamasını uygulamak.
2. Duman/aleş tespiti yapan modüler `vision_verifier.py` servisini yazmak (gerçek CNN/YOLO ağırlıkları takılabilir arayüz + renk/doku/duman kontrastı tabanlı hızlı `lightweight` fallback).
3. Güven skoruna göre ihbarı `VERIFIED_SMOKE`, `NEEDS_OPERATOR_REVIEW` veya `LOW_CONFIDENCE_FILTERED` olarak sınıflandırmak.

## 📁 Oluşturulacak Dosyalar
- `backend/app/schemas/report.py`
- `backend/app/services/vision_verifier.py`
- `backend/app/api/v1/endpoints/reports.py`
- `backend/tests/test_reports.py`

## ✅ Kabul Kriterleri
- Geçersiz dosya tipi veya 5 MB üstü görsel reddedilir.
- Duman yoğunluklu test görselinde ön doğrulama güven skoru ve durum etiketi döner.
