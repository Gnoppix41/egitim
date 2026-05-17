@echo off
echo Egitim Otomasyonu Kurulumu
echo =========================
echo.
echo Python bagimliliklari yukleniyor...
pip install -r requirements.txt
echo.
echo Klasorler olusturuluyor...
mkdir hata_goruntuleri 2>nul
mkdir export 2>nul
echo.
echo Lutfen DeepSeek API key'inizi girin:
set /p api_key="API Key: "
echo DEEPSEEK_API_KEY = "%api_key%" > config.py
echo.
echo Kurulum tamamlandi. 'python egitim_otomasyonu.py' ile calistirin.
pause