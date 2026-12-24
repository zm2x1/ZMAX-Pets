# ZMAX Pets 🐾

<div align="center">

**Interactive Desktop Companions for Windows & Linux (Kali Linux)**  
**Developed by Eyad Alaa**

Modern black & neon-blue desktop mascot manager with full Arabic (RTL) and English (LTR) support, built on the open-source Shimeji engine.

</div>

---

## ✨ Features | المميزات

- **Cross-Platform: Windows & Linux (Kali Linux)** — Full support for Windows 10/11 and Linux/Kali Linux desktops (XFCE, GNOME, KDE).
- **Modern Black & Neon-Blue UI** — Clean PySide6 interface with a custom **ZMAX Pets** logo, splash screen, and subtle anime artwork.
- **Full Arabic (RTL) & English (LTR)** — Instant language switcher inside the sidebar and settings, plus fully localized **Arabic RTL right-click menus**, system tray menu, speech bubbles, reminders, and dialogues.
- **Character Library (400+ Characters)** — Filter by **All / Anime / Cats / Custom / Enabled**, live search, animated sprite preview, and per-character ON/OFF toggle.
- **Custom Character Import** — Easily add your own PNG character folders directly from the UI.
- **Engine Controls** — Adjust instance count, size (scale), speed, self-cloning, window offsets (`window.conf`), target windows (`titles.conf`), and reminders/dialogues (`reminders.properties`, `dialogues.conf`).
- **Auto-Save & System Tray** — Automatic settings persistence, optional auto-start on login (Windows Registry & Linux XDG `.desktop`), minimize to system tray, and one-click reset to defaults.
- **Dual-Backend Engine (`ZMAX.jar`)** — Includes both the native Windows backend and the improved translucent Linux/Generic backend.

---

## 🪟 Running on Windows | التشغيل على Windows

### Requirements
- **Windows 10/11**
- **Java 8 or newer** (JRE/JDK)
- **Python 3.10+** with `PySide6` and `Pillow` *(only if running from source)*

### Launch
```powershell
# Standalone executable (recommended)
.\ZMAX_Pets.exe

# Or from source
python zmax_pets_app.py
```

### Rebuild Java Engine (`ZMAX.jar`)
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
- **Python 3** with `PySide6` and `Pillow`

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

The original `LICENSE` file and copyright notices are preserved in full in this repository.
