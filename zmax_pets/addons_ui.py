"""ZMAX Add-ons Store UI page for themes and validated ZIP character packages."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .addons_backend import (
    AddonItem,
    install_addon_zip,
    load_catalog_items,
    uninstall_addon,
)
from .config import ConfigManager
from .i18n import Translator
from .theme import COLORS


class AddonsStorePage(QScrollArea):
    """Dedicated Add-ons Store page styled in ZMAX Pets black, white & neon-blue theme."""

    def __init__(
        self,
        config: ConfigManager,
        tr: Translator,
        on_theme_applied: Callable[[str], None],
        on_characters_updated: Callable[[], None],
        parent=None,
    ):
        super().__init__(parent)
        self.config = config
        self.tr = tr
        self.on_theme_applied = on_theme_applied
        self.on_characters_updated = on_characters_updated
        self._items: list[AddonItem] = []
        self._filter = "all"

        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        container.setObjectName("AddonsPageContent")
        container.setStyleSheet("QWidget#AddonsPageContent { background: transparent; }")
        self.root = QVBoxLayout(container)
        self.root.setContentsMargins(28, 24, 28, 24)
        self.root.setSpacing(16)
        self.setWidget(container)

        self._build_ui()
        self.retranslate(render=False)
        self.reload_store()

    def _build_ui(self) -> None:
        hdr = QHBoxLayout()
        ht = QVBoxLayout()
        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("PageTitle")
        self.lbl_sub = QLabel()
        self.lbl_sub.setObjectName("PageSubtitle")
        ht.addWidget(self.lbl_title)
        ht.addWidget(self.lbl_sub)
        hdr.addLayout(ht, 1)

        self.btn_import_zip = QPushButton()
        self.btn_import_zip.setObjectName("PrimaryBtn")
        self.btn_import_zip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_import_zip.clicked.connect(self._import_zip_dialog)
        hdr.addWidget(self.btn_import_zip)
        self.root.addLayout(hdr)

        # Catalog URL bar + filters
        cat_bar = QHBoxLayout()
        cat_bar.setSpacing(8)
        self.inp_catalog_url = QLineEdit()
        self.inp_catalog_url.setText(str(self.config.data.get("addons_catalog_url", "")))
        self.inp_catalog_url.textChanged.connect(self._on_url_changed)
        cat_bar.addWidget(self.inp_catalog_url, 1)

        self.btn_refresh = QPushButton()
        self.btn_refresh.setObjectName("SecondaryBtn")
        self.btn_refresh.clicked.connect(self.reload_store)
        cat_bar.addWidget(self.btn_refresh)
        self.root.addLayout(cat_bar)

        filt_row = QHBoxLayout()
        filt_row.setSpacing(8)
        self.filter_group = QButtonGroup(self)
        self.filter_group.setExclusive(True)
        self.filter_buttons: dict[str, QPushButton] = {}
        for key in ("all", "theme", "character", "installed"):
            b = QPushButton()
            b.setObjectName("FilterBtn")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda checked, k=key: self._set_filter(k))
            self.filter_group.addButton(b)
            self.filter_buttons[key] = b
            filt_row.addWidget(b)
        self.filter_buttons["all"].setChecked(True)
        filt_row.addStretch(1)
        self.root.addLayout(filt_row)

        self.lbl_notice = QLabel("")
        self.lbl_notice.setObjectName("MutedLabel")
        self.root.addWidget(self.lbl_notice)

        self.grid = QGridLayout()
        self.grid.setSpacing(14)
        self.root.addLayout(self.grid)
        self.root.addStretch(1)

    def _on_url_changed(self, text: str) -> None:
        self.config.data["addons_catalog_url"] = text.strip()
        self.config.save()

    def _set_filter(self, key: str) -> None:
        self._filter = key
        self._render_grid()

    def reload_store(self) -> None:
        url = str(self.config.data.get("addons_catalog_url", ""))
        self._items, warn = load_catalog_items(self.config.app_root, remote_url=url)
        if warn:
            self.lbl_notice.setText(self.tr.t("store_catalog_warn", error=warn))
        else:
            self.lbl_notice.setText(self.tr.t("store_safe_hint"))
        self._render_grid()

    def retranslate(self, render: bool = True) -> None:
        self.lbl_title.setText(self.tr.t("store_title"))
        self.lbl_sub.setText(self.tr.t("store_subtitle"))
        self.btn_import_zip.setText(f"+  {self.tr.t('store_import_zip')}")
        self.inp_catalog_url.setPlaceholderText(self.tr.t("store_catalog_url_ph"))
        self.btn_refresh.setText(self.tr.t("btn_refresh"))
        self.filter_buttons["all"].setText(self.tr.t("cat_all"))
        self.filter_buttons["theme"].setText(self.tr.t("store_cat_themes"))
        self.filter_buttons["character"].setText(self.tr.t("store_cat_chars"))
        self.filter_buttons["installed"].setText(self.tr.t("store_cat_installed"))
        self.lbl_notice.setText(self.tr.t("store_safe_hint"))
        if render:
            self._render_grid()

    def _render_grid(self) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

        active_theme = str(self.config.data.get("active_theme", "neon_blue_default"))
        shown: list[AddonItem] = []
        for it in self._items:
            if self._filter == "installed" and not it.installed:
                continue
            if self._filter in ("theme", "character") and it.type != self._filter:
                continue
            shown.append(it)

        cols = 2
        for idx, it in enumerate(shown):
            is_applied_theme = it.type == "theme" and it.id == active_theme
            card = QFrame()
            card.setObjectName("CharCard")
            card.setProperty("active", "true" if is_applied_theme else "false")

            cl = QVBoxLayout(card)
            cl.setContentsMargins(18, 16, 18, 16)
            cl.setSpacing(10)

            top = QHBoxLayout()
            swatch = QLabel()
            swatch.setFixedSize(48, 48)
            if it.type == "character" and it.local_path and (it.local_path / "shime1.png").exists():
                pm = QPixmap(str(it.local_path / "shime1.png")).scaled(
                    44, 44, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                swatch.setPixmap(pm)
                swatch.setAlignment(Qt.AlignmentFlag.AlignCenter)
                swatch.setStyleSheet("background: #070B14; border: 1px solid #1E2E4A; border-radius: 10px;")
            else:
                swatch.setStyleSheet(
                    f"background-color: {it.preview_color}; border: 2px solid #FFFFFF33; border-radius: 10px;"
                )
            top.addWidget(swatch)

            meta = QVBoxLayout()
            meta.setSpacing(2)
            name = QLabel(it.name_ar if self.tr.is_rtl else it.name_en)
            name.setStyleSheet("font-size: 15px; font-weight: 700; border: none; background: transparent;")
            badge_row = QHBoxLayout()
            type_lbl = QLabel(
                self.tr.t("store_cat_themes") if it.type == "theme" else self.tr.t("store_cat_chars")
            )
            type_lbl.setObjectName("HeroBadge")
            ver_lbl = QLabel(f"v{it.version}  •  {it.author}")
            ver_lbl.setObjectName("MutedLabel")
            ver_lbl.setStyleSheet("border: none; background: transparent; font-size: 11px;")
            badge_row.addWidget(type_lbl)
            badge_row.addWidget(ver_lbl)
            badge_row.addStretch(1)
            meta.addWidget(name)
            meta.addLayout(badge_row)
            top.addLayout(meta, 1)
            cl.addLayout(top)

            desc = QLabel(it.description_ar if self.tr.is_rtl else it.description_en)
            desc.setWordWrap(True)
            desc.setObjectName("MutedLabel")
            desc.setStyleSheet("border: none; background: transparent; font-size: 12px;")
            cl.addWidget(desc)

            btns = QHBoxLayout()
            if it.installed:
                btn_apply = QPushButton(
                    self.tr.t("store_applied") if is_applied_theme else self.tr.t("store_apply")
                )
                btn_apply.setObjectName("PrimaryBtn" if not is_applied_theme else "SecondaryBtn")
                btn_apply.setEnabled(not is_applied_theme)
                btn_apply.clicked.connect(lambda checked, item=it: self._apply_item(item))
                btns.addWidget(btn_apply)

                if not it.builtin:
                    btn_un = QPushButton(self.tr.t("store_uninstall"))
                    btn_un.setObjectName("DangerBtn")
                    btn_un.clicked.connect(lambda checked, item=it: self._uninstall_item(item))
                    btns.addWidget(btn_un)
            else:
                btn_inst = QPushButton(self.tr.t("store_install"))
                btn_inst.setObjectName("PrimaryBtn")
                btn_inst.clicked.connect(lambda checked, item=it: self._download_notice(item))
                btns.addWidget(btn_inst)

            btns.addStretch(1)
            cl.addLayout(btns)
            self.grid.addWidget(card, idx // cols, idx % cols)

    def _apply_item(self, item: AddonItem) -> None:
        if item.type == "theme":
            self.config.data["active_theme"] = item.id
            self.config.save()
            self.on_theme_applied(item.id)
            self._render_grid()
        else:
            enabled = list(self.config.data.get("enabled_characters", []))
            if item.id not in enabled:
                enabled.append(item.id)
                self.config.data["enabled_characters"] = enabled
                self.config.save()
            self.on_characters_updated()
            QMessageBox.information(
                self,
                self.tr.t("success"),
                self.tr.t("store_char_applied", name=(item.name_ar if self.tr.is_rtl else item.name_en)),
            )

    def _uninstall_item(self, item: AddonItem) -> None:
        ok, err = uninstall_addon(self.config.app_root, item)
        if not ok:
            QMessageBox.warning(self, self.tr.t("warning"), err)
            return
        if item.type == "theme" and self.config.data.get("active_theme") == item.id:
            self.config.data["active_theme"] = "neon_blue_default"
            self.config.save()
            self.on_theme_applied("neon_blue_default")
        if item.type == "character":
            self.config.data["custom_characters"] = [
                c for c in self.config.data.get("custom_characters", []) if c != item.id
            ]
            self.config.data["enabled_characters"] = [
                c for c in self.config.data.get("enabled_characters", []) if c != item.id
            ]
            self.config.save()
            self.on_characters_updated()
        self.reload_store()

    def _download_notice(self, item: AddonItem) -> None:
        QMessageBox.information(
            self,
            self.tr.t("store_title"),
            self.tr.t("store_import_hint_msg", url=(item.download_url or "ZIP")),
        )

    def _import_zip_dialog(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            self.tr.t("store_import_zip"),
            "",
            "ZIP Packages (*.zip)",
        )
        if not file_path:
            return
        ok, res = install_addon_zip(self.config.app_root, Path(file_path))
        if not ok:
            QMessageBox.warning(
                self,
                self.tr.t("warning"),
                self.tr.t("store_import_failed", error=str(res)),
            )
            return
        item: AddonItem = res  # type: ignore[assignment]
        if item.type == "character":
            cl = list(self.config.data.get("custom_characters", []))
            if item.id not in cl:
                cl.append(item.id)
                self.config.data["custom_characters"] = cl
                self.config.save()
            self.on_characters_updated()
        self.reload_store()
        QMessageBox.information(
            self,
            self.tr.t("success"),
            self.tr.t("store_import_ok", name=(item.name_ar if self.tr.is_rtl else item.name_en)),
        )
