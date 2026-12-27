# Faz 05 — Su Kaynakları ve Orman Yollarına "Altın Dakika" Erişim Analizi(2.hafta)
- **Git Branch:** `feat/faz-05-golden-minute-access`
- **Tahmini Kapsam:** En yakın su ikmal noktası ve orman yolu mesafesi ile müdahale süresi hesabı.

## 🎯 Hedefler
1. Örnek yangın havuzu, gölet, hidrant ve orman yolu koordinat veri setini (`mock_infrastructure.geojson`) oluşturmak.
2. Verilen risk/yangın koordinatına en yakın su kaynağını ve orman yolu bağlantı noktasını Haversine + arazi katsayısıyla hesaplayan `access_routing.py` servisini yazmak.
3. `<= 15 dakika` "Altın Dakika" hedefi içinde kalıp kalmadığını bayraklayan (`is_within_golden_minute`) API ucunu eklemek.

## 📁 Oluşturulacak Dosyalar
- `backend/app/data/mock_infrastructure.geojson`
- `backend/app/schemas/access.py`
- `backend/app/services/access_routing.py`
- `backend/app/api/v1/endpoints/access.py`
- `backend/tests/test_access.py`

## ✅ Kabul Kriterleri
- Yanıt içinde en yakın su kaynağı adı, tipi, mesafesi (`km`), orman yolu mesafesi (`km`) ve tahmini ulaşım süresi (`dk`) döner.
