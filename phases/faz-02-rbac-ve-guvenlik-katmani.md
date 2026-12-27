# Faz 02 — RBAC Yetkilendirme, Hız Sınırlama ve Denetim İzleri (Audit Log)(1.hafta)
- **Git Branch:** `feat/faz-02-security-rbac`
- **Tahmini Kapsam:** Kurumsal rol yönetimi (`OGM_OPERATOR`, `NGO_VOLUNTEER`, `ADMIN`), coğrafi sınır doğrulayıcı ve denetim kaydı altyapısı.

## 🎯 Hedefler
1. JWT / Bearer veya API rol başlığı üzerinden `OGM_OPERATOR`, `NGO_VOLUNTEER` ve `ADMIN` rol ayrımını kurmak.
2. Türkiye coğrafi sınır doğrulama yardımcı fonksiyonunu (`validate_turkey_coordinates`) merkezileştirmek.
3. Kritik işlemler için yapılandırılmış denetim günlüğü (`audit.py`) ve istek hız sınırlama (`rate_limit.py`) eklemek.

## 📁 Oluşturulacak Dosyalar
- `backend/app/core/security.py`
- `backend/app/core/rate_limit.py`
- `backend/app/core/audit.py`
- `backend/app/schemas/auth.py`
- `backend/tests/test_security.py`

## ✅ Kabul Kriterleri
- Yetkisiz roller ekip konuşlanma veya ihbar onay uçlarına eriştiğinde `403 Forbidden` döner.
- Türkiye sınırları dışındaki koordinatlar `422 Unprocessable Entity` ile reddedilir.
