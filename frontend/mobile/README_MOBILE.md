# Mobil Paketleme Rehberi (PWA & Capacitor Android APK)

Bu rehber, **OGM & STK Orman Yangını Erken Uyarı Sistemi** ön yüzünün saha ekipleri için **PWA (Progressive Web App)** olarak kurulmasını ve **Capacitor** kullanılarak **Android APK** paketine dönüştürülmesini açıklar.

---

## 1. PWA (Progressive Web App) Yapılandırması

Uygulama, `frontend/public/` altında aşağıdaki PWA bileşenleriyle hazır gelir:
- `manifest.webmanifest`: Uygulama adı, tema rengi (`#020617`), ikon ve `standalone` tam ekran görünüm ayarları.
- `sw.js`: Uygulama kabuğunu (`/` ve statik dosyalar) önbelleğe alan, `/api/` çağrılarını ise her zaman canlı sunucuya yönlendiren Service Worker.
- `icon.svg`: Ana ekran ve bildirim ikonu.

### PWA Testi (Yerel)
```bash
cd frontend
npm run build
npm run preview
```
Tarayıcıda (Chrome/Edge) adres çubuğundaki **"Uygulamayı Yükle"** simgesi veya Android Chrome menüsündeki **"Ana ekrana ekle"** seçeneği ile doğrudan saha cihazına kurulabilir.

---

## 2. Capacitor ile Android APK Derleme Adımları

### Ön Koşullar
- Node.js 20+
- Android Studio & Android SDK (API 34+)
- JDK 17+

### Adım 1: Web Derlemesini Oluşturma
```bash
cd frontend
npm install
VITE_API_BASE_URL=https://<sunucu-adresi>/api/v1 npm run build
```
> Not: Mobil cihaz `localhost` adresini kendi cihazı olarak çözer. Yerel ağda test için bilgisayarın LAN IP'sini (ör. `http://192.168.1.50:8000/api/v1`) kullanın.

### Adım 2: Capacitor Kurulumu ve Android Platformu Ekleme
```bash
npm install @capacitor/core @capacitor/cli @capacitor/android
npx cap init "Orman Erken Uyari" "tr.gov.ogm.wildfire" --web-dir dist
npx cap add android
```

### Adım 3: Saha İzinleri (Kamera ve GPS)
`android/app/src/main/AndroidManifest.xml` dosyasına aşağıdaki izinleri ekleyin:
```xml
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
<uses-permission android:name="android.permission.CAMERA" />
```

### Adım 4: Senkronizasyon ve APK Oluşturma
```bash
npx cap sync android
npx cap open android
```
Android Studio açıldıktan sonra:
- **Debug APK (Test/Demo):** `Build > Build Bundle(s) / APK(s) > Build APK(s)` (çıktı: `android/app/build/outputs/apk/debug/app-debug.apk`).
- **Release APK (Kurumsal Dağıtım):** `Build > Generate Signed Bundle / APK...` adımlarını izleyin.

### Komut Satırından Doğrudan APK Derleme
```bash
cd android
./gradlew assembleDebug
```
