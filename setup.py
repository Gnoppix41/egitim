#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Eğitim Otomasyonu Kurulum Betiği
Bu betik, programın çalışması için gerekli tüm bağımlılıkları kurar.
"""

import subprocess
import sys
import os
import shutil

def run_command(cmd):
    """Komut çalıştır ve çıktıyı göster."""
    print(f">>> {cmd}")
    subprocess.run(cmd, shell=True, check=True)

def main():
    print("=" * 60)
    print("Eğitim Otomasyonu Kurulum Betiği")
    print("=" * 60)

    # 1. Python kontrolü
    if sys.version_info < (3, 7):
        print("HATA: Python 3.7 veya üzeri gereklidir.")
        sys.exit(1)
    print(f"✓ Python {sys.version} tespit edildi.")

    # 2. Pip yüklü mü?
    try:
        subprocess.run([sys.executable, "-m", "pip", "--version"], check=True, capture_output=True)
        print("✓ pip mevcut.")
    except Exception as e:
        print(f"HATA: pip bulunamadı. Lütfen pip'i yükleyin. ({e})")
        sys.exit(1)

    # 3. Gerekli kütüphaneleri yükle
    print("\nGerekli Python kütüphaneleri yükleniyor...")
    run_command(f"{sys.executable} -m pip install -r requirements.txt")

    # 4. Klasör yapısını oluştur
    print("\nKlasörler oluşturuluyor...")
    for folder in ["hata_goruntuleri", "export"]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"   ✓ {folder} klasörü oluşturuldu.")
        else:
            print(f"   • {folder} klasörü zaten var.")

    # 5. DeepSeek API key yapılandırması
    print("\nDeepSeek API key yapılandırması:")
    api_key = input("Lütfen DeepSeek API key'inizi girin (boş bırakırsanız sonradan config.py'ye ekleyin): ").strip()
    
    config_content = f'# Yapılandırma dosyası - otomatik oluşturuldu\nDEEPSEEK_API_KEY = "{api_key}"\n'
    with open("config.py", "w", encoding="utf-8") as f:
        f.write(config_content)
    print("✓ config.py dosyası oluşturuldu.")

    # 6. Ana programda config.py import etmek için küçük bir düzenleme (isteğe bağlı)
    # Aslında ana programı da güncelleyeceğiz, burada sadece bilgi veriyoruz.
    print("\nKurulum tamamlandı!")
    print("Artık 'python egitim_otomasyonu.py' komutuyla programı çalıştırabilirsiniz.")
    print("NOT: İlk çalıştırmada Chrome tarayıcı açılacak ve login bilgilerinizi manuel girmeniz istenecek.")
    
    input("\nÇıkmak için Enter tuşuna basın...")

if __name__ == "__main__":
    main()