EĞİTİM OTOMASYONU KURULUM VE KULLANIM KILAVUZU

1. Gereksinimler:
   - Windows 10/11
   - Python 3.7 veya üzeri (python.org'dan indirin)
   - İnternet bağlantısı (DeepSeek API ve ChromeDriver için)

2. Kurulum Adımları:
   a) Bu klasörü hedef bilgisayara kopyalayın.
   b) setup.py dosyasına çift tıklayın veya komut satırında "python setup.py" yazın.
   c) DeepSeek API key'inizi girin (www.deepseek.com adresinden alınır).
   d) Kurulum tamamlanınca "python egitim_otomasyonu.py" ile programı başlatın.

3. Kullanım:
   - Program Chrome tarayıcıyı açar, login sayfasında kullanıcı adı/şifre girip giriş yapın.
   - Konsolda ENTER'a basın, otomasyon başlayacaktır.
   - Tüm eğitimler bitene kadar devam eder.

4. Notlar:
   - Sorular veritabanında (soru_cevap.db) saklanır, aynı soru tekrar sorulursa API kullanılmaz.
   - Eğitim slaytları 5 saniyede bir ilerler.
   - Hata durumunda ekran görüntüleri "hata_goruntuleri" klasörüne kaydedilir.
   - Eğitim sonunda tüm sorular JSON ve CSV olarak "export" klasörüne aktarılır.

5. Sorun Giderme:
   - "chromedriver" hatası alırsanız: webdriver-manager otomatik indirir, internet kontrol edin.
   - "No module named..." hatası: pip install -r requirements.txt komutunu elle çalıştırın.
   - DeepSeek API hatası: config.py içindeki API key'i kontrol edin.

İyi çalışmalar!