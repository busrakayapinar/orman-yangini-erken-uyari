# Antigravity IDE Faz Geçiş Kontrol Listesi

Her faz tamamlandığında aşağıdaki maddeler doğrulanmadan bir sonraki faza geçilmez:

- [ ] Yalnızca aktif fazın kapsamındaki dosyalar oluşturuldu/güncellendi.
- [ ] Yeni eklenen tüm uçlar için Pydantic v2 şemaları tanımlandı.
- [ ] Gizli anahtar veya sabit URL koda gömülmedi (`.env` / `config.py` kullanıldı).
- [ ] En az bir birim veya entegrasyon testi eklendi ve `pytest` yeşil geçti.
- [ ] Türkçe kullanıcı/operatör mesajları net ve anlaşılır yazıldı.
