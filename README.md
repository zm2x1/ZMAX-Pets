# ZMAX Pets 🐾

<div align="center">

**Interactive Desktop Companions for Windows**  
**Developed by Eyad Alaa**

Modern black & neon-blue desktop mascot manager with full Arabic (RTL) and English (LTR) support, built on the open-source Shimeji engine.

</div>

---

## ✨ Features | المميزات

- **Modern Black & Neon-Blue UI** — Clean PySide6 interface with a custom **ZMAX Pets** logo, splash screen, and subtle anime artwork.
- **Full Arabic (RTL) & English (LTR)** — Instant language switcher inside the sidebar and settings.
- **Character Library (400+ Characters)** — Filter by **All / Anime / Cats / Custom / Enabled**, live search, animated sprite preview, and per-character ON/OFF toggle.
- **Custom Character Import** — Easily add your own PNG character folders directly from the UI.
- **Engine Controls** — Adjust instance count, size (scale), speed, self-cloning, window offsets (`window.conf`), target windows (`titles.conf`), and reminders/dialogues (`reminders.properties`, `dialogues.conf`).
- **Auto-Save & System Tray** — Automatic settings persistence, optional Windows auto-start, minimize to system tray, and one-click reset to defaults.
- **Windows-Only Build** — Streamlined Windows engine (`ZMAX.jar`) and standalone executable (`ZMAX_Pets.exe`) with a custom setup wizard (`ZMAX_Pets_Setup.exe`).

---

## 🚀 Running from Source | التشغيل من الكود المصدري

### Requirements
- **Windows 10/11**
- **Java 8 or newer** (JRE/JDK)
- **Python 3.10+** with `PySide6` and `Pillow`

### Launch
```powershell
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

## 📦 Releases | حزمة التثبيت

The standalone Windows executable (`ZMAX_Pets.exe`) and setup package (`ZMAX_Pets_Setup.exe` + `ZMAX_Pets_Data.zip`) are excluded from the Git repository due to file size limits. Download or attach them under **GitHub Releases**.

---

## © Credits & License | الحقوق والترخيص

- **Developed by Eyad Alaa**
- **Built on [Shimeji](LICENSE)** — Original copyright notice:  
  `Copyright (c) 2009-2011 Yuki Yamada`

The original `LICENSE` file and copyright notices are preserved in full in this repository.
