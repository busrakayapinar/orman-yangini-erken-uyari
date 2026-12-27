# Faz 08 — SHAP / Özellik Önemi Tabanlı Açıklanabilir Yapay Zeka (XAI)(3.hafta)
- **Git Branch:** `feat/faz-08-xai-explainer`
- **Tahmini Kapsam:** Risk skorunun nedenlerini karar vericiye şeffaf biçimde açıklayan XAI servisi.

## 🎯 Hedefler
1. Verilen bir bölgenin risk skoruna her bir özelliğin (Sıcaklık, Bağıl Nem, Rüzgar Hızı, NDVI Kuruluk, Uydu Termal Anomali, Eğim) pozitif/negatif katkısını hesaplayan `xai_explainer.py` servisini geliştirmek.
2. Karar vericiye hem sayısal SHAP/katkı değerlerini hem de insan tarafından okunabilir Türkçe gerekçe özetini ("Risk puanının %54'ü aşırı sıcaklık ve düşük bağıl nemden kaynaklanıyor") döndürmek.
3. `POST /api/v1/xai/explain` ucunu ve testlerini eklemek.

## 📁 Oluşturulacak Dosyalar
- `backend/app/schemas/xai.py`
- `backend/app/services/xai_explainer.py`
- `backend/app/api/v1/endpoints/xai.py`
- `backend/tests/test_xai.py`

## ✅ Kabul Kriterleri
- Özellik katkılarının toplamı baz skor ile nihai risk skoru arasındaki farkla tutarlıdır.
