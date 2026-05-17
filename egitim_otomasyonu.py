import time
import re
import os
import json
import sqlite3
import importlib.util
import requests
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Yapılandırmayı config.py'den al
DEEPSEEK_API_KEY = None
config_path = os.path.join(os.path.dirname(__file__), "config.py")
if os.path.exists(config_path):
    spec = importlib.util.spec_from_file_location("config", config_path)
    if spec and spec.loader:
        config = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config)
        DEEPSEEK_API_KEY = getattr(config, "DEEPSEEK_API_KEY", None)
    else:
        print("UYARI: config.py yüklenemedi, spec veya loader bulunamadı.")

if not DEEPSEEK_API_KEY:
    DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")

if not DEEPSEEK_API_KEY:
    print("UYARI: config.py bulunamadı veya DEEPSEEK_API_KEY eksik. Lütfen setup.py ile yapılandırma yapın.")
    DEEPSEEK_API_KEY = input("DeepSeek API key'inizi girin: ").strip()

DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DB_FILE = "soru_cevap.db"
EGITIM_LISTE_URL = "http://10.48.120.25:2024/WebUzaktanEgitim/default.aspx"
LOGIN_URL = "http://10.48.120.25:2024/WebLogin/Login.aspx?returnUrl=http://10.48.120.25:2024/WebUzaktanEgitim/Default.aspx"

BEKLEME_SURESI = 15
SLAYT_ARALIK = 5
EXPORT_PATH = "export"

# ========== VERİTABANI ==========
def veritabani_baglantisi():
    return sqlite3.connect(DB_FILE)

def veritabani_olustur():
    conn = veritabani_baglantisi()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS sorular
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  soru_metni TEXT UNIQUE,
                  secenekler TEXT,
                  dogru_cevap TEXT,
                  tarih TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

def soru_veritabaninda_var_mi(soru_metni):
    conn = veritabani_baglantisi()
    c = conn.cursor()
    c.execute("SELECT dogru_cevap, secenekler FROM sorular WHERE soru_metni = ?", (soru_metni,))
    sonuc = c.fetchone()
    conn.close()
    if sonuc:
        return sonuc[0], json.loads(sonuc[1]) if sonuc[1] else []
    return None, None

def soruyu_kaydet(soru_metni, secenekler, dogru_cevap):
    try:
        conn = veritabani_baglantisi()
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO sorular (soru_metni, secenekler, dogru_cevap) VALUES (?, ?, ?)",
                  (soru_metni, json.dumps(secenekler, ensure_ascii=False), dogru_cevap))
        conn.commit()
        conn.close()
        print(f"💾 Kaydedildi: {soru_metni[:50]}...")
    except Exception as e:
        print(f"Kayıt hatası: {e}")

# ========== DEEPSEEK API ==========
def deepseek_cevap_bul(soru_metni, secenekler):
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    secenek_metni = "\n".join([f"{chr(65+i)}) {sec}" for i, sec in enumerate(secenekler)])
    prompt = f"Soru: {soru_metni}\nSeçenekler:\n{secenek_metni}\nSadece doğru cevabın harfini yaz (A, B, C, D). Başka bir şey yazma."
    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 5
    }
    try:
        response = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            cevap = response.json()["choices"][0]["message"]["content"].strip()
            print(f"🤖 DeepSeek: {cevap}")
            return cevap
        else:
            print(f"API hatası {response.status_code}: {response.text}")
            return None
    except Exception as e:
        print(f"DeepSeek istek hatası: {e}")
        return None

# ========== SORU OKUMA VE CEVAPLAMA ==========
def soruyu_ve_secenekleri_al(driver):
    try:
        soru_element = driver.find_element(By.XPATH, "//div[contains(@class, 'soru')] | //p[contains(@class, 'question')] | //td[contains(text(), ')')]")
        soru_metni = soru_element.text.strip()
        secenekler = []
        labels = driver.find_elements(By.XPATH, "//input[@type='radio']/following-sibling::label | //label[contains(@for, 'rb')]")
        for lbl in labels:
            txt = lbl.text.strip()
            if txt:
                secenekler.append(txt)
        if not secenekler:
            spans = driver.find_elements(By.XPATH, "//input[@type='radio']/following-sibling::span")
            secenekler = [s.text.strip() for s in spans if s.text.strip()]
        return soru_metni, secenekler
    except Exception as e:
        print(f"Soru okuma hatası: {e}")
        return "", []

def cevabi_isaretle(driver, cevap_metni, secenekler):
    try:
        index = -1
        if len(cevap_metni) == 1 and cevap_metni.upper() in "ABCDEFGH":
            index = ord(cevap_metni.upper()) - ord('A')
        else:
            for i, sec in enumerate(secenekler):
                if cevap_metni.lower() in sec.lower() or sec.lower() in cevap_metni.lower():
                    index = i
                    break
        if index >= 0:
            radios = driver.find_elements(By.XPATH, "//input[@type='radio']")
            if index < len(radios):
                driver.execute_script("arguments[0].click();", radios[index])
                print(f"✅ İşaretlendi: {cevap_metni} (index {index})")
                return True
        print(f"❌ İşaretlenemedi: {cevap_metni}")
        return False
    except Exception as e:
        print(f"İşaretleme hatası: {e}")
        return False

def sinavi_coz(driver):
    while True:
        try:
            sayac = driver.find_element(By.XPATH, "//*[contains(text(), '/') and (contains(text(), 'Soru') or contains(text(), 'soru'))]")
            print(f"📖 {sayac.text}")
            soru_metni, secenekler = soruyu_ve_secenekleri_al(driver)
            if not soru_metni:
                print("⚠️ Soru alınamadı, ileri tıklanıyor")
                ileri = driver.find_element(By.XPATH, "//button[contains(text(), 'İleri')] | //input[@value='İleri']")
                driver.execute_script("arguments[0].click();", ileri)
                time.sleep(2)
                continue
            kayitli_cevap, _ = soru_veritabaninda_var_mi(soru_metni)
            if kayitli_cevap:
                dogru_cevap = kayitli_cevap
                print(f"📚 Veritabanından: {dogru_cevap}")
            else:
                dogru_cevap = deepseek_cevap_bul(soru_metni, secenekler)
                if dogru_cevap:
                    soruyu_kaydet(soru_metni, secenekler, dogru_cevap)
                else:
                    print("⚠️ Cevap bulunamadı, ileri")
                    ileri = driver.find_element(By.XPATH, "//button[contains(text(), 'İleri')] | //input[@value='İleri']")
                    driver.execute_script("arguments[0].click();", ileri)
                    time.sleep(2)
                    continue
            if dogru_cevap:
                cevabi_isaretle(driver, dogru_cevap, secenekler)
            ileri = driver.find_element(By.XPATH, "//button[contains(text(), 'İleri')] | //input[@value='İleri']")
            driver.execute_script("arguments[0].click();", ileri)
            time.sleep(2)
            if driver.find_elements(By.XPATH, "//*[contains(text(), 'Testi Bitir')]"):
                print("🏁 Test bitiriliyor")
                break
        except Exception as e:
            print(f"Sınav hatası: {e}")
            ekran_goruntusu_al(driver, "sinav_hatasi")
            break

def ekran_goruntusu_al(driver, ad):
    klasor = "hata_goruntuleri"
    if not os.path.exists(klasor):
        os.makedirs(klasor)
    dosya = f"{klasor}/{ad}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    driver.save_screenshot(dosya)
    print(f"📸 {dosya}")

def export_veritabani():
    if not os.path.exists(EXPORT_PATH):
        os.makedirs(EXPORT_PATH)
    conn = veritabani_baglantisi()
    c = conn.cursor()
    c.execute("SELECT soru_metni, secenekler, dogru_cevap, tarih FROM sorular")
    rows = c.fetchall()
    conn.close()
    # JSON
    data = [{"soru": r[0], "secenekler": json.loads(r[1]) if r[1] else [], "cevap": r[2], "tarih": r[3]} for r in rows]
    with open(os.path.join(EXPORT_PATH, "soru_cevap.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    # CSV
    import csv
    with open(os.path.join(EXPORT_PATH, "soru_cevap.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["soru", "secenekler", "dogru_cevap", "tarih"])
        writer.writerows([[r[0], r[1], r[2], r[3]] for r in rows])
    print(f"✅ Dışa aktarıldı: {EXPORT_PATH}")

def main():
    veritabani_olustur()
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    # WebDriver Manager ile driver kurulumu
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    try:
        driver.get(LOGIN_URL)
        input("🔐 Giriş yapıp ENTER'a basın...")
        driver.get(EGITIM_LISTE_URL)
        time.sleep(3)
        while True:
            egitimler = driver.find_elements(By.XPATH, "//table//tr[not(contains(@style, 'green'))]//a[contains(@href, 'Egitim')]")
            if not egitimler:
                print("🎉 Tüm eğitimler tamamlandı!")
                break
            egitim = egitimler[0]
            print(f"▶️ {egitim.text}")
            driver.execute_script("arguments[0].click();", egitim)
            time.sleep(3)
            evet = driver.find_elements(By.XPATH, "//*[contains(text(), 'Evet') and (contains(@type, 'button') or contains(@onclick, 'evet'))]")
            if evet:
                print("📝 Sınav var, Evet tıklanıyor")
                evet[0].click()
                time.sleep(2)
                sinavi_coz(driver)
                time.sleep(BEKLEME_SURESI)
            # Slayt döngüsü
            while True:
                try:
                    slayt = driver.find_element(By.XPATH, "//*[contains(text(), '/') and contains(text(), 'Sayfa')]").text
                    print(f"📄 {slayt}")
                    ileri = driver.find_element(By.XPATH, "//button[contains(text(), 'İleri')] | //input[@value='İleri']")
                    driver.execute_script("arguments[0].click();", ileri)
                    time.sleep(SLAYT_ARALIK)
                    if driver.find_elements(By.XPATH, "//button[contains(text(), 'Eğitimi Tamamla')]"):
                        print("✅ Eğitimi Tamamla")
                        driver.find_element(By.XPATH, "//button[contains(text(), 'Eğitimi Tamamla')]").click()
                        time.sleep(3)
                        break
                except Exception:
                    break
            driver.get(EGITIM_LISTE_URL)
            time.sleep(3)
        export_veritabani()
    except Exception as e:
        print(f"Hata: {e}")
        ekran_goruntusu_al(driver, "kritik")
    finally:
        time.sleep(10)
        driver.quit()

if __name__ == "__main__":
    main()