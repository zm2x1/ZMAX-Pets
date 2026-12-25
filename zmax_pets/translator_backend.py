"""Instant Screen OCR & Translation backend for ZMAX Pets.

Uses native Windows 10/11 WinRT OCR (no extra binaries or Electron required)
with automatic Tesseract fallback on Linux/Kali, plus non-blocking HTTP
translation via MyMemory (or user-configured LibreTranslate endpoint).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

LANG_OPTIONS: list[tuple[str, str, str]] = [
    # (code, Arabic label, English label)
    ("auto", "تلقائي (كشف اللغة)", "Auto-Detect"),
    ("ar", "العربية", "Arabic"),
    ("en", "الإنجليزية", "English"),
    ("fr", "الفرنسية", "French"),
    ("de", "الألمانية", "German"),
    ("es", "الإسبانية", "Spanish"),
    ("tr", "التركية", "Turkish"),
    ("ja", "اليابانية", "Japanese"),
    ("ru", "الروسية", "Russian"),
]

DEFAULT_TRANSLATOR_SETTINGS: dict[str, Any] = {
    "source_lang": "auto",
    "target_lang": "ar",
    "shortcut": "Ctrl+Shift+T",
    "hide_window_on_capture": True,
    "api_endpoint": "",
    "history": [],
}

_WINRT_OCR_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$imgPath = $env:ZMAX_OCR_IMAGE
$langHint = $env:ZMAX_OCR_LANG

Add-Type -AssemblyName System.Runtime.WindowsRuntime | Out-Null
[Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null
[Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime] | Out-Null

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await-Op($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}

$file = Await-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($imgPath)) ([Windows.Storage.StorageFile])
$stream = Await-Op ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await-Op ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])

$engine = $null
if ($langHint -and $langHint -ne 'auto') {
    $avail = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages
    $match = $avail | Where-Object { $_.LanguageTag -like "$langHint*" } | Select-Object -First 1
    if ($match) {
        $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($match)
    }
}
if (-not $engine) {
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
}
if (-not $engine) {
    throw 'No OCR engine language available on this Windows system.'
}

$result = Await-Op ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
[Console]::Out.Write($result.Text)
"""


def get_available_ocr_languages() -> list[str]:
    """Return installed OCR language tags (WinRT on Windows, Tesseract on Linux)."""
    if os.name == "nt":
        try:
            cmd = (
                "[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null; "
                "[Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | "
                "Select-Object -ExpandProperty LanguageTag"
            )
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", cmd],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=8,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            return [line.strip() for line in out.splitlines() if line.strip()]
        except Exception:
            return []
    # Linux / Kali Tesseract
    if shutil.which("tesseract"):
        try:
            out = subprocess.check_output(
                ["tesseract", "--list-langs"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=5,
            )
            langs = [l.strip() for l in out.splitlines()[1:] if l.strip()]
            return langs
        except Exception:
            return []
    return []


def extract_text_from_image(image_path: str | Path, lang_hint: str = "auto") -> tuple[bool, str]:
    """Extract text from an image file using native OS OCR."""
    path = Path(image_path).resolve()
    if not path.exists():
        return False, "Image file not found"

    if os.name == "nt":
        env = os.environ.copy()
        env["ZMAX_OCR_IMAGE"] = str(path)
        env["ZMAX_OCR_LANG"] = lang_hint or "auto"
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", _WINRT_OCR_SCRIPT],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=20,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if proc.returncode != 0:
                err = proc.stderr.decode("utf-8", errors="replace").strip()
                return False, err or "Windows OCR failed"
            text = proc.stdout.decode("utf-8", errors="replace").strip()
            return True, text
        except Exception as exc:
            return False, str(exc)

    # Linux / Kali fallback via Tesseract
    if not shutil.which("tesseract"):
        return False, "Tesseract OCR is not installed (sudo apt install tesseract-ocr tesseract-ocr-ara)"
    tess_lang = "ara+eng"
    if lang_hint == "ar":
        tess_lang = "ara"
    elif lang_hint == "en":
        tess_lang = "eng"
    try:
        proc = subprocess.run(
            ["tesseract", str(path), "stdout", "-l", tess_lang],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
        )
        if proc.returncode != 0:
            return False, proc.stderr.decode("utf-8", errors="replace").strip()
        return True, proc.stdout.decode("utf-8", errors="replace").strip()
    except Exception as exc:
        return False, str(exc)


def detect_script_lang(text: str) -> str:
    """Lightweight offline language hint (Arabic vs Latin/English)."""
    arabic_chars = len(re.findall(r"[\u0600-\u06FF]", text))
    latin_chars = len(re.findall(r"[A-Za-z]", text))
    if arabic_chars > latin_chars and arabic_chars > 0:
        return "ar"
    return "en"


def translate_text(
    text: str,
    source_lang: str = "auto",
    target_lang: str = "ar",
    api_endpoint: str = "",
    timeout: float = 10.0,
) -> tuple[bool, str]:
    """Translate text via MyMemory API (default) or user-supplied LibreTranslate endpoint."""
    cleaned = text.strip()
    if not cleaned:
        return False, "No text to translate"

    src = source_lang
    if src == "auto":
        src = detect_script_lang(cleaned)
        if src == target_lang:
            # Flip automatically if source already matches target
            target_lang = "en" if src == "ar" else "ar"

    # Optional user LibreTranslate endpoint
    if api_endpoint.strip():
        try:
            payload = json.dumps({
                "q": cleaned,
                "source": source_lang,
                "target": target_lang,
                "format": "text",
            }).encode("utf-8")
            req = urllib.request.Request(
                api_endpoint.strip(),
                data=payload,
                headers={"Content-Type": "application/json", "User-Agent": "ZMAX-Pets/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            translated = str(data.get("translatedText", "")).strip()
            if translated:
                return True, translated
        except Exception as exc:
            return False, f"Custom API error: {exc}"

    # Default free MyMemory translation API
    try:
        q = urllib.parse.quote(cleaned[:480])
        pair = urllib.parse.quote(f"{src}|{target_lang}")
        url = f"https://api.mymemory.translated.net/get?q={q}&langpair={pair}"
        req = urllib.request.Request(url, headers={"User-Agent": "ZMAX-Pets/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        translated = str(data.get("responseData", {}).get("translatedText", "")).strip()
        if translated:
            return True, translated
        return False, "Empty translation response"
    except Exception as exc:
        return False, str(exc)
