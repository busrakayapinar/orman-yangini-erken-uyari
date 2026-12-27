# Faz 10 — Uçtan Uca Entegrasyon Testleri, Docker ve Mobil (PWA/APK) Hazırlığı(3.hafta)
- **Git Branch:** `feat/faz-10-e2e-mobile-release`
- **Tahmini Kapsam:** Tam sistem doğrulaması, Docker Compose yapılandırması ve Android APK / PWA paketleme rehberi.

## 🎯 Hedefler
1. İhbar gönderimi -> CNN/YOLO doğrulama -> Risk & Yayılım güncelleme -> XAI açıklama -> Ekip konuşlanma onayı zincirini test eden uçtan uca entegrasyon testini (`test_e2e_workflow.py`) yazmak.
2. `docker-compose.yml` ile backend ve frontend servislerinin tek komutla ayağa kalkmasını doğrulamak.
3. Mobil uygulama için PWA manifest/service-worker ve Capacitor Android APK derleme adımlarını `frontend/mobile/README_MOBILE.md` içinde belgelemek.

## 📁 Oluşturulacak Dosyalar
- `backend/tests/test_e2e_workflow.py`
- `docker-compose.yml`
- `frontend/mobile/README_MOBILE.md`

## ✅ Kabul Kriterleri
- Tüm backend test paketi (`pytest`) %100 yeşil geçer.
- Proje canlı demo ve akademik/kurumsal sunuma hazır hale gelir.
