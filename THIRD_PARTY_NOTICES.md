# Third-Party Notices

ZMAX Pets incorporates and depends on the following open-source projects:

## 1. Shimeji
- Copyright (c) 2009-2011 Yuki Yamada
- See the repository root `LICENSE` file for full license text.

## 2. AdhanPy (https://github.com/alphahm/adhanpy)
- Version: 1.0.5
- License: MIT License

```
MIT License

Copyright (c) 2022 alphahm

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 3. Feature Architecture References
- **Instant Screen Translation** — Conceptually inspired by `https://github.com/Nevaraay/ScreenTL`. Implemented natively in Python/PySide6 using Windows 10/11 built-in WinRT OCR (`Windows.Media.Ocr.OcrEngine`) and Tesseract fallback on Linux (no Electron or copied repository code).
- **Add-ons Store** — Conceptually inspired by `https://github.com/renzhenghui0814-pixel/desktop-pet`. Implemented natively in Python/PySide6 with strict ZIP package validation and JSON-only dynamic theming (no unauthorized code execution or copied repository code).
