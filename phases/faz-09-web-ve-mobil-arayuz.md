# Faz 09 — Web Komuta Merkezi ve Mobil Uyumlu Saha İhbar Arayüzü(3.hafta)
- **Git Branch:** `feat/faz-09-frontend-command-ui`
- **Tahmini Kapsam:** React + TypeScript + Tailwind + Leaflet/MapLibre tabanlı modern, responsive arayüz.

## 🎯 Hedefler
1. **Harita Merkezli Komuta Ekranı (`DashboardPage.tsx`):** Risk bölgeleri, yayılım ok vektörleri, su kaynakları/orman yolları, ekipler ve doğrulanmış ihbarları tek tıkla açılıp kapanan katmanlarla göstermek.
2. **Sağ/Alt Detay Çekmecesi:** Seçilen bölge için Risk Skoru, XAI Gerekçe Çubukları (`XaiBreakdownCard.tsx`), "Altın Dakika" su/yol mesafesi (`RiskSidePanel.tsx`) ve Ekip Konuşlanma Onayı (`DispatchPanel.tsx`).
3. **Mobil Gönüllü İhbar Ekranı (`FieldReportPage.tsx`):** `375px` genişlikte tek elle kullanılabilen GPS konum alma, fotoğraf yükleme ve anlık CNN/YOLO ön doğrulama sonucu ekranı.

## 📁 Oluşturulacak Dosyalar
- `frontend/package.json`
- `frontend/src/types/api.ts`
- `frontend/src/services/apiClient.ts`
- `frontend/src/components/MapCanvas.tsx`
- `frontend/src/components/LayerControlBar.tsx`
- `frontend/src/components/RiskSidePanel.tsx`
- `frontend/src/components/XaiBreakdownCard.tsx`
- `frontend/src/components/DispatchPanel.tsx`
- `frontend/src/components/ReportModal.tsx`
- `frontend/src/pages/DashboardPage.tsx`
- `frontend/src/pages/FieldReportPage.tsx`

## ✅ Kabul Kriterleri
- `npm run build` hatasız tamamlanır.
- Hem `1440px` masaüstü hem `375px` mobil görünümde yatay taşma olmadan tüm akışlar çalışır.
