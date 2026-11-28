#!/usr/bin/env python3
"""
Arslanoğlu Group — Tek Dosya Uygulama Paketleyici (macOS .app / Windows .exe)

Kullanım:
    pip install pyinstaller PyQt6 openpyxl qrcode[pil] pypdf
    python3 build_paket.py
"""
import os
import sys
import platform
import subprocess


def main():
    kok = os.path.dirname(os.path.abspath(__file__))
    sep = ";" if platform.system() == "Windows" else ":"
    komut = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--windowed",
        "--name", "ArslanogluNot",
        "--add-data", f"{os.path.join(kok, 'arslanoglu_logo.png')}{sep}.",
        "--add-data", f"{os.path.join(kok, 'logo-icon.png')}{sep}.",
        "--add-data", f"{os.path.join(kok, 'core')}{sep}core",
        "--add-data", f"{os.path.join(kok, 'ui')}{sep}ui",
        os.path.join(kok, "sınavsistemi.py"),
    ]
    print("Paketleme başlatılıyor:", " ".join(komut))
    subprocess.run(komut, check=True)
    print("\n✅ Paketleme tamamlandı! Çıktı: dist/ArslanogluNot")


if __name__ == "__main__":
    main()
