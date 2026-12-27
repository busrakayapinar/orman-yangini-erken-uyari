# Faz 06 — Müdahale Ekibi Konuşlanma Optimizasyonu ve Operatör Onayı(2.hafta)
- **Git Branch:** `feat/faz-06-team-dispatch`
- **Tahmini Kapsam:** Arazöz, ilk müdahale ekibi ve hava aracı konuşlanma noktası optimizasyonu.

## 🎯 Hedefler
1. Bölge risk skoru, yayılım hızı ve su/yol erişim süresini birleştirerek mevcut ekiplerin en kritik sektörlere atanmasını optimize eden `team_optimizer.py` servisini yazmak.
2. `POST /api/v1/dispatch/optimize` ile öneri üretmek ve `POST /api/v1/dispatch/{plan_id}/approve` ile yalnızca `OGM_OPERATOR` / `ADMIN` rolünün onaylayabileceği denetim kayıtlı akışı kurmak.

## 📁 Oluşturulacak Dosyalar
- `backend/app/schemas/dispatch.py`
- `backend/app/services/team_optimizer.py`
- `backend/app/api/v1/endpoints/dispatch.py`
- `backend/tests/test_dispatch.py`

## ✅ Kabul Kriterleri
- Kritik riskli ve su ikmaline yakın stratejik sektörler en yüksek öncelik puanıyla ekip ataması alır.
- Onay işlemi denetim günlüğüne (`audit.py`) kaydedilir.
