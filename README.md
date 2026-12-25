<div align="center">

<img src="assets/zmax_logo.png" alt="ZMAX Pets logo" width="180">

# ZMAX Pets 🐾

**Interactive Desktop Companions for Windows & Linux (Kali Linux)**  
**Developed by Eyad Alaa**

Modern black & neon-blue desktop mascot manager with full Arabic (RTL) and English (LTR) support, built on the open-source Shimeji engine.

![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-Kali%20%7C%20Desktop-00A8FF?style=for-the-badge&logo=linux&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-0078D4?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/UI-PySide6-00A8FF?style=for-the-badge&logo=qt&logoColor=white)
![Languages](https://img.shields.io/badge/Language-Arabic%20%7C%20English-0078D4?style=for-the-badge)

</div>

---

## 🎨 Project artwork | صور المشروع

<div align="center">
  <img src="assets/hero_banner_ltr.png" alt="ZMAX Pets English artwork" width="85%">
  <br><br>
  <img src="assets/hero_banner_rtl.png" alt="ZMAX Pets Arabic artwork" width="85%">
</div>

> These images are the project's artwork, not screenshots of the running interface.  
> الصور دي من الهوية البصرية للمشروع، وليست لقطات شاشة للواجهة.

---

## ✨ Features | المميزات

- **Cross-Platform: Windows & Linux (Kali Linux)** — Full support for Windows 10/11 and Linux/Kali Linux desktops (XFCE, GNOME, KDE).
- **Modern Black & Neon-Blue UI** — Clean PySide6 interface with a custom **ZMAX Pets** logo, splash screen, and subtle anime artwork.
- **Full Arabic (RTL) & English (LTR)** — Instant language switcher inside the sidebar and settings, plus fully localized **Arabic RTL right-click menus**, system tray menu, speech bubbles, reminders, and dialogues.
- **Character Library** — Filter by **All / Anime / Cats / Custom / Enabled**, live search, animated sprite preview, and per-character ON/OFF toggle.
- **Custom Character Import** — Easily add your own PNG character folders directly from the UI.
- **Engine Controls** — Adjust instance count, size (scale), speed, self-cloning, window offsets (`window.conf`), target windows (`titles.conf`), and reminders/dialogues (`reminders.properties`, `dialogues.conf`).
- **Auto-Save & System Tray** — Automatic settings persistence, optional auto-start on login (Windows Registry & Linux XDG `.desktop`), minimize to system tray, and one-click reset to defaults.
- **Dual-Backend Engine (`ZMAX.jar`)** — Includes both the native Windows backend and the improved translucent Linux/Generic backend.
- **🕌 Prayer Times & Reminders (AdhanPy)** — Offline calculation for Fajr, Sunrise, Dhuhr, Asr, Maghrib, and Isha with full timezone & DST support, country/city catalog, optional IP auto-detection (with permission), manual coordinates & minute adjustments, 11 calculation methods, live next-prayer countdown, optional sound & advance reminders, sleep/resume & duplicate prevention, and animated notification bubbles.
- **🌐 Instant Screen Translation (OCR)** — Drag-to-select screen region with configurable shortcut (`Ctrl+Shift+T`), **Esc** / right-click cancel, automatic window hiding during capture, native **Windows 10/11 WinRT OCR** (plus **Tesseract** fallback on Linux), Arabic/English & multi-language translation (MyMemory or custom LibreTranslate endpoint), floating bubble with copy button, and saved translation history.
- **🧩 ZMAX Add-ons Store** — Dedicated store page for themes and validated local ZIP character/theme packages, built-in themes (**Neon Blue**, **Arctic Ice**, **Midnight Sapphire**, **Emerald Cyber**), live dynamic theme switching, configurable catalog (`addons_catalog.json` or custom JSON URL), and strict security validation blocking path traversal and executable/script files.

---

> **Repository note | ملاحظة:** Character packs and some engine runtime files are not currently present in the repository. The library contents and engine operation depend on supplying the missing files.  
> حزم الشخصيات وبعض ملفات تشغيل المحرك غير موجودة حاليًا في المستودع؛ يجب توفيرها حتى تظهر الشخصيات ويعمل المحرك.

## 🪟 Running on Windows | التشغيل على Windows

### Requirements
- **Windows 10/11**
- **Java 8 or newer** (JRE/JDK)
- **Python 3.10+** with `PySide6`, `Pillow`, `adhanpy`, and `tzdata` *(only if running from source — see `requirements.txt`)*

### Launch
```powershell
# Standalone executable (recommended)
.\ZMAX_Pets.exe

# Or from source
pip install -r requirements.txt
python zmax_pets_app.py
```

### Rebuild Java Engine (`ZMAX.jar`)

> **Warning:** Do not run this until the Java source directories and dependencies have been restored. The script deletes the existing `ZMAX.jar` before compilation.  
> **تحذير:** لا تشغّل أمر البناء قبل توفير ملفات المصدر والاعتماديات؛ السكربت يحذف `ZMAX.jar` الحالي قبل البناء.

```bat
build.bat
```

### Build Windows Installer
```powershell
powershell -ExecutionPolicy Bypass -File installer\build_installer.ps1
```

---

## 🐧 Running on Linux & Kali Linux | التشغيل على Linux و Kali Linux

### Requirements
- **Kali Linux / Debian / Ubuntu** (or any modern Linux distro with X11/XWayland)
- **Java 8 or newer** (`default-jre`)
- **Python 3** with `PySide6`, `Pillow`, `adhanpy`, and `tzdata`
- **Optional (for OCR translation on Linux):** `tesseract-ocr` and `tesseract-ocr-ara`

### Quick Setup & Launch | التثبيت والتشغيل السريع
```bash
chmod +x install_kali.sh launch_linux.sh build_linux.sh
./install_kali.sh
./launch_linux.sh
```

> `install_kali.sh` automatically installs required system packages (`default-jre`, `python3`, `python3-pip`, Qt/X11 libraries, `libnotify-bin`, and Arabic fonts), installs `PySide6` & `Pillow`, and adds **ZMAX Pets** to your Applications menu.

### Manual Launch | التشغيل اليدوي
```bash
# Optional: prefer X11 backend for transparent desktop overlays on Wayland
export QT_QPA_PLATFORM=xcb
python3 zmax_pets_app.py
```

### Rebuild Java Engine on Linux | إعادة بناء المحرك على Linux

> **Warning:** This script also deletes the existing `ZMAX.jar` before building. Restore the Java sources and dependencies first.  
> **تحذير:** السكربت يحذف `ZMAX.jar` قبل البناء؛ وفّر ملفات المصدر والاعتماديات أولًا.

```bash
./build_linux.sh
```

---

## 📦 Releases | حزمة التثبيت

The standalone Windows executable (`ZMAX_Pets.exe`) and setup package (`ZMAX_Pets_Setup.exe` + `ZMAX_Pets_Data.zip`) are excluded from the Git repository due to file size limits. Download or attach them under **GitHub Releases**.

---

## © Credits & License | الحقوق والترخيص

- **Developed by Eyad Alaa**
- **Built on [Shimeji](LICENSE)** — Original copyright notice:  
  `Copyright (c) 2009-2011 Yuki Yamada`
- **Prayer Times powered by [AdhanPy](THIRD_PARTY_NOTICES.md)** — MIT License (`Copyright (c) 2022 alphahm`).

The original `LICENSE` file, third-party notices (`THIRD_PARTY_NOTICES.md`), and copyright notices are preserved in full in this repository.
