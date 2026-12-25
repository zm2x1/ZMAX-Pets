"""Safe Add-ons Store backend: catalog, ZIP validator, installer & themes."""
from __future__ import annotations

import json
import re
import shutil
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .theme import ALLOWED_PALETTE_KEYS, COLORS

MAX_ZIP_FILES = 200
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MB safety cap

ALLOWED_EXTENSIONS = {
    ".json", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".txt", ".md",
}

BLOCKED_EXTENSIONS = {
    ".py", ".pyw", ".pyc", ".pyd", ".exe", ".dll", ".bat", ".cmd",
    ".ps1", ".sh", ".bash", ".js", ".vbs", ".jar", ".class", ".com",
    ".msi", ".reg", ".scr", ".hta", ".php", ".so", ".dylib",
}

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9_\-]+$")

BUILTIN_THEMES: list[dict[str, Any]] = [
    {
        "id": "neon_blue_default",
        "type": "theme",
        "name_ar": "الأزرق النيون (الافتراضي)",
        "name_en": "Neon Blue (Default)",
        "description_ar": "الهوية الرسمية لـ ZMAX Pets بالأسود والأبيض والأزرق النيون.",
        "description_en": "Official ZMAX Pets black, white & neon-blue identity.",
        "version": "1.0.0",
        "author": "Eyad Alaa",
        "preview_color": "#00C8FF",
        "palette": dict(COLORS),
        "builtin": True,
    },
    {
        "id": "arctic_ice",
        "type": "theme",
        "name_ar": "الجليد القطبي",
        "name_en": "Arctic Ice",
        "description_ar": "تدرّجات داكنة هادئة مع أزرق ثلجي ناعم وإضاءة مريحة للعين.",
        "description_en": "Calm dark slate paired with crisp icy-blue accents.",
        "version": "1.0.0",
        "author": "Eyad Alaa",
        "preview_color": "#64D2FF",
        "palette": {
            **COLORS,
            "bg_root": "#070D14",
            "bg_sidebar": "#0B141E",
            "bg_card": "#101C2B",
            "bg_card_hover": "#16263A",
            "border": "#1E334B",
            "border_neon": "#64D2FF",
            "neon": "#64D2FF",
            "neon_hover": "#91E0FF",
            "neon_dim": "#3399C2",
        },
        "builtin": True,
    },
    {
        "id": "midnight_sapphire",
        "type": "theme",
        "name_ar": "الياقوت الليلي",
        "name_en": "Midnight Sapphire",
        "description_ar": "لون أزرق ملكي عميق وتباين أنيق للعمل الليلي الطويل.",
        "description_en": "Deep royal sapphire contrast tuned for night sessions.",
        "version": "1.0.0",
        "author": "Eyad Alaa",
        "preview_color": "#4F8CFF",
        "palette": {
            **COLORS,
            "bg_root": "#050711",
            "bg_sidebar": "#090D1C",
            "bg_card": "#0D1328",
            "bg_card_hover": "#131C3A",
            "border": "#1E2C54",
            "border_neon": "#4F8CFF",
            "neon": "#4F8CFF",
            "neon_hover": "#79A8FF",
            "neon_dim": "#2D5EC0",
        },
        "builtin": True,
    },
    {
        "id": "emerald_cyber",
        "type": "theme",
        "name_ar": "الزمرد الرقمي",
        "name_en": "Emerald Cyber",
        "description_ar": "لمسة خضراء زمردية حديثة مع خلفية سوداء فاخرة.",
        "description_en": "Clean emerald accent over a deep obsidian dark theme.",
        "version": "1.0.0",
        "author": "Eyad Alaa",
        "preview_color": "#00E6A0",
        "palette": {
            **COLORS,
            "bg_root": "#050C0B",
            "bg_sidebar": "#091412",
            "bg_card": "#0D1D1A",
            "bg_card_hover": "#132925",
            "border": "#1A3B35",
            "border_neon": "#00E6A0",
            "neon": "#00E6A0",
            "neon_hover": "#33F0B6",
            "neon_dim": "#009E6E",
        },
        "builtin": True,
    },
]


@dataclass
class AddonItem:
    id: str
    type: str  # "theme" | "character"
    name_ar: str
    name_en: str
    description_ar: str
    description_en: str
    version: str
    author: str = "Community"
    preview_color: str = "#00C8FF"
    preview_url: str = ""
    download_url: str = ""
    palette: dict[str, str] = field(default_factory=dict)
    builtin: bool = False
    installed: bool = False
    local_path: Path | None = None


def get_addons_dir(app_root: Path) -> Path:
    d = app_root / "addons"
    (d / "themes").mkdir(parents=True, exist_ok=True)
    return d


def ensure_default_catalog(app_root: Path) -> Path:
    catalog_path = app_root / "addons_catalog.json"
    if not catalog_path.exists():
        catalog_data = {
            "catalog_version": "1.0.0",
            "items": BUILTIN_THEMES,
        }
        catalog_path.write_text(
            json.dumps(catalog_data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return catalog_path


def validate_palette(raw: Any) -> tuple[bool, dict[str, str] | str]:
    if not isinstance(raw, dict):
        return False, "Theme palette must be a JSON object"
    clean: dict[str, str] = {}
    for k, v in raw.items():
        if k not in ALLOWED_PALETTE_KEYS:
            continue
        if not isinstance(v, str) or not HEX_COLOR_RE.match(v.strip()):
            return False, f"Invalid hex color for '{k}': {v}"
        clean[k] = v.strip()
    if not clean:
        return False, "Theme palette has no recognized color keys"
    return True, clean


def validate_addon_zip(zip_path: Path) -> tuple[bool, dict[str, Any] | str]:
    """Strictly validate a local or downloaded ZIP add-on package.

    Blocks path traversal, oversized archives, and ALL executable/script files.
    """
    if not zip_path.exists() or not zipfile.is_zipfile(zip_path):
        return False, "File is not a valid ZIP archive"

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = zf.infolist()
            if len(infos) == 0:
                return False, "ZIP archive is empty"
            if len(infos) > MAX_ZIP_FILES:
                return False, f"Too many files in package (max {MAX_ZIP_FILES})"

            total_size = 0
            manifest_entry: str | None = None
            has_png = False

            for info in infos:
                name = info.filename.replace("\\", "/")
                if name.startswith("/") or ":" in name or ".." in name.split("/"):
                    return False, f"Unsafe path detected: {name}"
                total_size += info.file_size
                if total_size > MAX_UNCOMPRESSED_BYTES:
                    return False, "Package exceeds 50 MB uncompressed safety limit"
                if info.is_dir():
                    continue
                ext = Path(name).suffix.lower()
                if ext in BLOCKED_EXTENSIONS:
                    return False, f"Blocked executable/script file detected: {name}"
                if ext not in ALLOWED_EXTENSIONS:
                    return False, f"Disallowed file type in package: {name}"
                if Path(name).name.lower() == "manifest.json":
                    manifest_entry = info.filename
                if ext == ".png":
                    has_png = True

            if not manifest_entry:
                return False, "Missing required manifest.json"

            raw_manifest = zf.read(manifest_entry).decode("utf-8", errors="replace")
            manifest = json.loads(raw_manifest)
            if not isinstance(manifest, dict):
                return False, "manifest.json must be a JSON object"

            addon_id = str(manifest.get("id", "")).strip()
            addon_type = str(manifest.get("type", "")).strip().lower()
            if not SAFE_ID_RE.match(addon_id):
                return False, "manifest.json 'id' must contain only letters, numbers, '-' or '_'"
            if addon_type not in ("theme", "character"):
                return False, "manifest.json 'type' must be 'theme' or 'character'"
            if not manifest.get("name") and not manifest.get("name_en") and not manifest.get("name_ar"):
                return False, "manifest.json must specify a name"

            if addon_type == "theme":
                palette = manifest.get("palette")
                if palette is None:
                    # Try theme.json inside zip
                    theme_entry = next((i.filename for i in infos if Path(i.filename).name.lower() == "theme.json"), None)
                    if not theme_entry:
                        return False, "Theme package must define 'palette' in manifest.json or include theme.json"
                    palette = json.loads(zf.read(theme_entry).decode("utf-8", errors="replace"))
                ok_pal, pal_res = validate_palette(palette)
                if not ok_pal:
                    return False, str(pal_res)
                manifest["palette"] = pal_res

            if addon_type == "character" and not has_png:
                return False, "Character package must contain at least one PNG frame"

            return True, manifest
    except json.JSONDecodeError as exc:
        return False, f"Invalid JSON inside package: {exc}"
    except Exception as exc:
        return False, f"Validation failed: {exc}"


def install_addon_zip(app_root: Path, zip_path: Path) -> tuple[bool, AddonItem | str]:
    """Validate and safely extract a theme or character ZIP package."""
    ok, res = validate_addon_zip(zip_path)
    if not ok:
        return False, str(res)
    manifest: dict[str, Any] = res  # type: ignore[assignment]
    addon_id = str(manifest["id"]).strip()
    addon_type = str(manifest["type"]).strip().lower()

    if addon_type == "theme":
        dest = get_addons_dir(app_root) / "themes" / addon_id
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True, _manifest_to_item(manifest, installed=True, local_path=dest)

    # Character package
    dest = app_root / "characters" / addon_id
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        pngs = [i for i in zf.infolist() if not i.is_dir() and Path(i.filename).suffix.lower() == ".png"]
        for i in pngs:
            fname = Path(i.filename).name
            (dest / fname).write_bytes(zf.read(i.filename))
        # Ensure shime1.png exists
        if not (dest / "shime1.png").exists() and pngs:
            first = dest / Path(pngs[0].filename).name
            shutil.copy2(first, dest / "shime1.png")
    (dest / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return True, _manifest_to_item(manifest, installed=True, local_path=dest)


def uninstall_addon(app_root: Path, item: AddonItem) -> tuple[bool, str]:
    if item.builtin:
        return False, "Built-in themes cannot be uninstalled"
    if item.type == "theme":
        target = get_addons_dir(app_root) / "themes" / item.id
    else:
        target = app_root / "characters" / item.id
    if target.exists() and target.is_dir():
        try:
            shutil.rmtree(target)
            return True, ""
        except Exception as exc:
            return False, str(exc)
    return True, ""


def _manifest_to_item(
    raw: dict[str, Any],
    installed: bool = False,
    local_path: Path | None = None,
) -> AddonItem:
    name_fallback = str(raw.get("name", raw.get("id", "Addon")))
    desc_fallback = str(raw.get("description", ""))
    palette = raw.get("palette", {})
    if not isinstance(palette, dict):
        palette = {}
    return AddonItem(
        id=str(raw.get("id", "")),
        type=str(raw.get("type", "theme")).lower(),
        name_ar=str(raw.get("name_ar", name_fallback)),
        name_en=str(raw.get("name_en", name_fallback)),
        description_ar=str(raw.get("description_ar", desc_fallback)),
        description_en=str(raw.get("description_en", desc_fallback)),
        version=str(raw.get("version", "1.0.0")),
        author=str(raw.get("author", "Community")),
        preview_color=str(raw.get("preview_color", palette.get("neon", "#00C8FF"))),
        preview_url=str(raw.get("preview_url", "")),
        download_url=str(raw.get("download_url", "")),
        palette=palette,
        builtin=bool(raw.get("builtin", False)),
        installed=installed,
        local_path=local_path,
    )


def load_catalog_items(app_root: Path, remote_url: str = "") -> tuple[list[AddonItem], str]:
    """Load built-in + local catalog + installed add-ons + optional remote JSON catalog."""
    ensure_default_catalog(app_root)
    by_id: dict[str, AddonItem] = {}
    warning = ""

    # 1. Built-in themes
    for raw in BUILTIN_THEMES:
        it = _manifest_to_item(raw, installed=True)
        by_id[it.id] = it

    # 2. Local configurable catalog file
    catalog_path = app_root / "addons_catalog.json"
    try:
        local_cat = json.loads(catalog_path.read_text(encoding="utf-8"))
        for raw in local_cat.get("items", []):
            if isinstance(raw, dict) and raw.get("id"):
                it = _manifest_to_item(raw, installed=(raw["id"] in by_id and by_id[raw["id"]].builtin))
                if it.id not in by_id:
                    by_id[it.id] = it
    except Exception:
        pass

    # 3. Optional user-configured remote catalog URL
    if remote_url.strip():
        try:
            req = urllib.request.Request(remote_url.strip(), headers={"User-Agent": "ZMAX-Pets/1.0"})
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                remote_cat = json.loads(resp.read().decode("utf-8"))
            for raw in remote_cat.get("items", []):
                if isinstance(raw, dict) and SAFE_ID_RE.match(str(raw.get("id", ""))):
                    it = _manifest_to_item(raw, installed=False)
                    if it.id not in by_id:
                        by_id[it.id] = it
        except Exception as exc:
            warning = str(exc)

    # 4. Scan installed custom themes
    themes_dir = get_addons_dir(app_root) / "themes"
    if themes_dir.is_dir():
        for entry in themes_dir.iterdir():
            mf = entry / "manifest.json"
            if entry.is_dir() and mf.exists():
                try:
                    raw = json.loads(mf.read_text(encoding="utf-8"))
                    by_id[str(raw["id"])] = _manifest_to_item(raw, installed=True, local_path=entry)
                except Exception:
                    pass

    # 5. Scan installed character add-ons (folders containing manifest.json)
    chars_dir = app_root / "characters"
    if chars_dir.is_dir():
        for entry in chars_dir.iterdir():
            mf = entry / "manifest.json"
            if entry.is_dir() and mf.exists():
                try:
                    raw = json.loads(mf.read_text(encoding="utf-8"))
                    by_id[str(raw["id"])] = _manifest_to_item(raw, installed=True, local_path=entry)
                except Exception:
                    pass

    return list(by_id.values()), warning


def get_theme_palette_by_id(app_root: Path, theme_id: str) -> dict[str, str]:
    items, _ = load_catalog_items(app_root)
    for it in items:
        if it.type == "theme" and it.id == theme_id and it.palette:
            return it.palette
    return dict(COLORS)
