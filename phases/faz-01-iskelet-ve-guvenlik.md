# Faz 01 — Proje İskeleti, Konfigürasyon ve Sağlık Kontrolü(1.hafta)
- **Git Branch:** `feat/faz-01-skeleton`
- **Tahmini Kapsam:** Temel klasör yapısı, ortam konfigürasyonu, FastAPI çekirdeği ve sağlık kontrolü testi.

## 🎯 Hedefler
1. Backend ve Frontend için ölçeklenebilir, modüler klasör yapısını kurmak.
2. `pydantic-settings` tabanlı tip güvenli ayar yönetimini (`config.py`) oluşturmak.
3. `/api/v1/health` ucunu servis adı, sürüm, aktif AI modu ve zaman damgasıyla yayınlamak.
4. `pytest` ile çalışan ilk doğrulama testini yazmak.

## 📁 Oluşturulacak Dosyalar
- `backend/requirements.txt`
- `backend/app/__init__.py`
- `backend/app/core/config.py`
- `backend/app/api/v1/endpoints/health.py`
- `backend/app/api/v1/router.py`
- `backend/app/main.py`
- `backend/tests/test_health.py`

## ✅ Kabul Kriterleri
- `uvicorn app.main:app --reload` hatasız ayağa kalkar.
- `GET /api/v1/health` HTTP `200` ve `{"status": "ok", ...}` döner.
- `pytest backend/tests/test_health.py` başarılı geçer.
