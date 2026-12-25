"""Instant Screen Translation UI: region selector overlay, floating bubble, and page."""
from __future__ import annotations

import datetime
import tempfile
from pathlib import Path
from typing import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRect,
    Qt,
    QThread,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QGuiApplication, QKeySequence, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .config import ConfigManager
from .i18n import Translator
from .theme import COLORS
from .translator_backend import (
    LANG_OPTIONS,
    extract_text_from_image,
    get_available_ocr_languages,
    translate_text,
)


class _OcrTranslateWorker(QThread):
    finished_result = Signal(bool, str, str, str)  # ok, original, translated, error

    def __init__(
        self,
        image_path: Path,
        source_lang: str,
        target_lang: str,
        api_endpoint: str,
    ):
        super().__init__()
        self.image_path = image_path
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.api_endpoint = api_endpoint

    def run(self) -> None:
        ok_ocr, text = extract_text_from_image(self.image_path, self.source_lang)
        try:
            self.image_path.unlink(missing_ok=True)
        except Exception:
            pass
        if not ok_ocr:
            self.finished_result.emit(False, "", "", text)
            return
        if not text.strip():
            self.finished_result.emit(False, "", "", "EMPTY_OCR")
            return
        ok_tr, translated = translate_text(
            text,
            source_lang=self.source_lang,
            target_lang=self.target_lang,
            api_endpoint=self.api_endpoint,
        )
        if not ok_tr:
            self.finished_result.emit(False, text, "", translated)
            return
        self.finished_result.emit(True, text, translated, "")


class ScreenRegionOverlay(QWidget):
    """Full-screen translucent drag-to-select overlay. Esc or right-click cancels."""

    region_selected = Signal(QPixmap)
    cancelled = Signal()

    def __init__(self, screenshot: QPixmap, hint_text: str = "", parent=None):
        super().__init__(parent)
        self._screenshot = screenshot
        self._hint_text = hint_text
        self._origin = QPoint()
        self._current = QPoint()
        self._selecting = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setGeometry(QGuiApplication.primaryScreen().geometry())

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self._screenshot)
        # Subtle dark-blue dim mask
        painter.fillRect(self.rect(), QColor(6, 12, 24, 130))

        if self._selecting:
            rect = QRect(self._origin, self._current).normalized()
            if rect.width() > 2 and rect.height() > 2:
                # Reveal clear region
                src_rect = QRect(
                    int(rect.x() * self._screenshot.devicePixelRatio()),
                    int(rect.y() * self._screenshot.devicePixelRatio()),
                    int(rect.width() * self._screenshot.devicePixelRatio()),
                    int(rect.height() * self._screenshot.devicePixelRatio()),
                )
                painter.drawPixmap(rect, self._screenshot, src_rect)
                painter.setPen(QPen(QColor(COLORS["neon"]), 2))
                painter.drawRect(rect)

                dim_txt = f"{rect.width()} × {rect.height()}"
                painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
                painter.setPen(QColor("#FFFFFF"))
                painter.drawText(rect.left(), max(18, rect.top() - 6), dim_txt)

        if self._hint_text:
            painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            painter.setPen(QColor("#EAF2FF"))
            painter.fillRect(0, 0, self.width(), 38, QColor(6, 10, 20, 200))
            painter.drawText(QRect(0, 0, self.width(), 38), Qt.AlignmentFlag.AlignCenter, self._hint_text)
        painter.end()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.RightButton:
            self.close()
            self.cancelled.emit()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._origin = event.position().toPoint()
            self._current = self._origin
            self._selecting = True
            self.update()

    def mouseMoveEvent(self, event) -> None:
        if self._selecting:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton or not self._selecting:
            return
        self._selecting = False
        rect = QRect(self._origin, self._current).normalized()
        self.close()
        if rect.width() < 12 or rect.height() < 12:
            self.cancelled.emit()
            return
        dpr = self._screenshot.devicePixelRatio()
        crop_rect = QRect(
            int(rect.x() * dpr),
            int(rect.y() * dpr),
            int(rect.width() * dpr),
            int(rect.height() * dpr),
        )
        cropped = self._screenshot.copy(crop_rect)
        self.region_selected.emit(cropped)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            self.cancelled.emit()


class TranslationBubble(QWidget):
    """Animated floating translation bubble with Copy & Close controls."""

    def __init__(
        self,
        title: str,
        original: str,
        translated: str,
        copy_label: str = "Copy",
        copied_label: str = "Copied!",
        logo_path: str = "",
        rtl: bool = True,
        parent=None,
    ):
        super().__init__(parent)
        self._translated = translated
        self._copied_label = copied_label

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight)
        self.setFixedWidth(400)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)

        card = QFrame()
        card.setStyleSheet(
            f"QFrame {{ background-color: #080E1B; border: 1.5px solid {COLORS['neon']}; border-radius: 14px; }}"
        )
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(8)

        hdr = QHBoxLayout()
        if logo_path and Path(logo_path).exists():
            icon = QLabel()
            icon.setStyleSheet("border: none; background: transparent;")
            icon.setPixmap(
                QPixmap(logo_path).scaled(26, 26, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
            hdr.addWidget(icon)

        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(f"border: none; background: transparent; color: {COLORS['neon']}; font-size: 13px; font-weight: 700;")
        hdr.addWidget(lbl_title)
        hdr.addStretch(1)

        self.btn_copy = QPushButton(copy_label)
        self.btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_copy.setStyleSheet(
            f"QPushButton {{ background: rgba(0,200,255,0.16); color: {COLORS['neon']}; border: 1px solid {COLORS['neon']}; "
            "border-radius: 7px; padding: 3px 10px; font-size: 11px; font-weight: 700; }}"
            "QPushButton:hover { background: rgba(0,200,255,0.28); }"
        )
        self.btn_copy.clicked.connect(self._copy_text)
        hdr.addWidget(self.btn_copy)

        btn_close = QPushButton("×")
        btn_close.setFixedSize(22, 22)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { border: none; background: transparent; color: #8EA3C3; font-size: 16px; font-weight: 700; }"
            "QPushButton:hover { color: #FF4D6D; }"
        )
        btn_close.clicked.connect(self.dismiss)
        hdr.addWidget(btn_close)
        cl.addLayout(hdr)

        lbl_tr = QLabel(translated)
        lbl_tr.setWordWrap(True)
        lbl_tr.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl_tr.setStyleSheet("border: none; background: transparent; color: #FFFFFF; font-size: 14px; font-weight: 600;")
        cl.addWidget(lbl_tr)

        if original:
            lbl_orig = QLabel(original)
            lbl_orig.setWordWrap(True)
            lbl_orig.setStyleSheet("border: none; background: transparent; color: #8EA3C3; font-size: 11px;")
            cl.addWidget(lbl_orig)

        outer.addWidget(card)
        self.adjustSize()

        screen = QGuiApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            tx = (geo.right() - self.width() - 20) if rtl else (geo.left() + 20)
            ty = geo.bottom() - self.height() - 20
        else:
            tx, ty = 60, 60

        self.move(tx, ty + 24)
        self.setWindowOpacity(0.0)
        self._pos_anim = QPropertyAnimation(self, b"pos", self)
        self._pos_anim.setDuration(280)
        self._pos_anim.setStartValue(QPoint(tx, ty + 24))
        self._pos_anim.setEndValue(QPoint(tx, ty))
        self._pos_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(240)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)

        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.setInterval(15000)
        self._auto_timer.timeout.connect(self.dismiss)

    def _copy_text(self) -> None:
        QApplication.clipboard().setText(self._translated)
        self.btn_copy.setText(self._copied_label)

    def show_animated(self) -> None:
        self.show()
        self.raise_()
        self._pos_anim.start()
        self._fade_anim.start()
        self._auto_timer.start()

    def dismiss(self) -> None:
        self._auto_timer.stop()
        fade = QPropertyAnimation(self, b"windowOpacity", self)
        fade.setDuration(200)
        fade.setStartValue(self.windowOpacity())
        fade.setEndValue(0.0)
        fade.finished.connect(self.close)
        fade.start()
        self._fade_out = fade


class TranslatorPage(QScrollArea):
    """Dedicated Screen Translation page matching ZMAX Pets design."""

    def __init__(
        self,
        config: ConfigManager,
        tr: Translator,
        on_start_capture: Callable[[], None],
        on_shortcut_changed: Callable[[str], None],
        parent=None,
    ):
        super().__init__(parent)
        self.config = config
        self.tr = tr
        self.on_start_capture = on_start_capture
        self.on_shortcut_changed = on_shortcut_changed
        self._loading = False
        self._ocr_langs = get_available_ocr_languages()

        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        container.setObjectName("TranslatorPageContent")
        container.setStyleSheet("QWidget#TranslatorPageContent { background: transparent; }")
        self.root = QVBoxLayout(container)
        self.root.setContentsMargins(28, 24, 28, 24)
        self.root.setSpacing(18)
        self.setWidget(container)

        self._build_ui()
        self.load_from_config()
        self.retranslate()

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

        self.btn_capture = QPushButton()
        self.btn_capture.setObjectName("PrimaryBtn")
        self.btn_capture.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_capture.clicked.connect(self.on_start_capture)
        hdr.addWidget(self.btn_capture)
        self.root.addLayout(hdr)

        # Settings Card
        sc = QFrame()
        sc.setObjectName("Card")
        sl = QVBoxLayout(sc)
        sl.setContentsMargins(20, 18, 20, 18)
        sl.setSpacing(12)

        self.lbl_ocr_status = QLabel()
        self.lbl_ocr_status.setObjectName("MutedLabel")
        sl.addWidget(self.lbl_ocr_status)

        grid = QGridLayout()
        grid.setSpacing(10)
        self.lbl_src = QLabel()
        self.combo_src = QComboBox()
        self.combo_src.currentIndexChanged.connect(self._on_changed)

        self.lbl_tgt = QLabel()
        self.combo_tgt = QComboBox()
        self.combo_tgt.currentIndexChanged.connect(self._on_changed)

        self.lbl_shortcut = QLabel()
        self.edit_shortcut = QKeySequenceEdit()
        self.edit_shortcut.keySequenceChanged.connect(self._on_shortcut_edited)

        self.lbl_api = QLabel()
        self.inp_api = QLineEdit()
        self.inp_api.setPlaceholderText("https://libretranslate.com/translate (optional)")
        self.inp_api.textChanged.connect(self._on_changed)

        grid.addWidget(self.lbl_src, 0, 0)
        grid.addWidget(self.combo_src, 0, 1)
        grid.addWidget(self.lbl_tgt, 0, 2)
        grid.addWidget(self.combo_tgt, 0, 3)
        grid.addWidget(self.lbl_shortcut, 1, 0)
        grid.addWidget(self.edit_shortcut, 1, 1)
        grid.addWidget(self.lbl_api, 1, 2)
        grid.addWidget(self.inp_api, 1, 3)
        sl.addLayout(grid)

        self.chk_hide = QCheckBox()
        self.chk_hide.toggled.connect(self._on_changed)
        sl.addWidget(self.chk_hide)
        self.root.addWidget(sc)

        # Status / processing indicator
        self.lbl_status = QLabel("")
        self.lbl_status.setStyleSheet(f"color: {COLORS['neon']}; font-size: 13px; font-weight: 600;")
        self.root.addWidget(self.lbl_status)

        # History Card
        hc = QFrame()
        hc.setObjectName("Card")
        hl = QVBoxLayout(hc)
        hl.setContentsMargins(20, 18, 20, 18)
        hl.setSpacing(12)

        hh = QHBoxLayout()
        self.lbl_hist_title = QLabel()
        self.lbl_hist_title.setObjectName("SectionTitle")
        hh.addWidget(self.lbl_hist_title)
        hh.addStretch(1)
        self.btn_clear_hist = QPushButton()
        self.btn_clear_hist.setObjectName("DangerBtn")
        self.btn_clear_hist.clicked.connect(self._clear_history)
        hh.addWidget(self.btn_clear_hist)
        hl.addLayout(hh)

        self.hist_layout = QVBoxLayout()
        self.hist_layout.setSpacing(8)
        hl.addLayout(self.hist_layout)
        self.root.addWidget(hc)
        self.root.addStretch(1)

    def _populate_combos(self) -> None:
        t = self.config.data.get("translator", {})
        self.combo_src.clear()
        self.combo_tgt.clear()
        for code, ar_n, en_n in LANG_OPTIONS:
            label = ar_n if self.tr.is_rtl else en_n
            self.combo_src.addItem(label, code)
            if code != "auto":
                self.combo_tgt.addItem(label, code)
        self.combo_src.setCurrentIndex(max(0, self.combo_src.findData(t.get("source_lang", "auto"))))
        self.combo_tgt.setCurrentIndex(max(0, self.combo_tgt.findData(t.get("target_lang", "ar"))))

    def load_from_config(self) -> None:
        self._loading = True
        t = self.config.data.get("translator", {})
        self._populate_combos()
        self.edit_shortcut.setKeySequence(QKeySequence(str(t.get("shortcut", "Ctrl+Shift+T"))))
        self.inp_api.setText(str(t.get("api_endpoint", "")))
        self.chk_hide.setChecked(bool(t.get("hide_window_on_capture", True)))
        self._render_history()
        self._loading = False

    def retranslate(self) -> None:
        self._loading = True
        self.lbl_title.setText(self.tr.t("tr_title"))
        self.lbl_sub.setText(self.tr.t("tr_subtitle"))
        self.btn_capture.setText(f"✂  {self.tr.t('tr_capture_btn')}")
        self.lbl_src.setText(self.tr.t("tr_source_lang"))
        self.lbl_tgt.setText(self.tr.t("tr_target_lang"))
        self.lbl_shortcut.setText(self.tr.t("tr_shortcut"))
        self.lbl_api.setText(self.tr.t("tr_api_endpoint"))
        self.chk_hide.setText(self.tr.t("tr_hide_window"))
        self.lbl_hist_title.setText(self.tr.t("tr_history_title"))
        self.btn_clear_hist.setText(self.tr.t("tr_clear_history"))
        langs_str = ", ".join(self._ocr_langs) if self._ocr_langs else self.tr.t("tr_ocr_missing")
        self.lbl_ocr_status.setText(self.tr.t("tr_ocr_status", langs=langs_str))
        self._populate_combos()
        self._render_history()
        self._loading = False

    def set_status(self, text: str) -> None:
        self.lbl_status.setText(text)

    def _on_shortcut_edited(self, seq: QKeySequence) -> None:
        if self._loading:
            return
        text = seq.toString() or "Ctrl+Shift+T"
        self.config.data["translator"]["shortcut"] = text
        self.config.save()
        self.on_shortcut_changed(text)

    def _on_changed(self) -> None:
        if self._loading:
            return
        t = self.config.data["translator"]
        t["source_lang"] = self.combo_src.currentData() or "auto"
        t["target_lang"] = self.combo_tgt.currentData() or "ar"
        t["api_endpoint"] = self.inp_api.text().strip()
        t["hide_window_on_capture"] = bool(self.chk_hide.isChecked())
        self.config.save()

    def add_history(self, original: str, translated: str) -> None:
        hist = list(self.config.data["translator"].get("history", []))
        hist.insert(0, {
            "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "original": original[:300],
            "translated": translated[:500],
        })
        self.config.data["translator"]["history"] = hist[:40]
        self.config.save()
        self._render_history()

    def _clear_history(self) -> None:
        self.config.data["translator"]["history"] = []
        self.config.save()
        self._render_history()

    def _render_history(self) -> None:
        while self.hist_layout.count():
            item = self.hist_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

        hist = self.config.data.get("translator", {}).get("history", [])
        if not hist:
            empty = QLabel(self.tr.t("tr_history_empty"))
            empty.setObjectName("MutedLabel")
            self.hist_layout.addWidget(empty)
            return

        for entry in hist[:20]:
            row = QFrame()
            row.setStyleSheet(
                f"background-color: {COLORS['bg_input']}; border: 1px solid {COLORS['border']}; border-radius: 10px;"
            )
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 10, 12, 10)
            rl.setSpacing(10)

            tb = QVBoxLayout()
            tr_lbl = QLabel(str(entry.get("translated", "")))
            tr_lbl.setWordWrap(True)
            tr_lbl.setStyleSheet("border: none; background: transparent; color: #FFFFFF; font-size: 13px; font-weight: 600;")
            orig_lbl = QLabel(f"{entry.get('ts', '')}  •  {entry.get('original', '')}")
            orig_lbl.setWordWrap(True)
            orig_lbl.setStyleSheet("border: none; background: transparent; color: #8EA3C3; font-size: 11px;")
            tb.addWidget(tr_lbl)
            tb.addWidget(orig_lbl)
            rl.addLayout(tb, 1)

            btn_cp = QPushButton(self.tr.t("tr_copy_btn"))
            btn_cp.setObjectName("SecondaryBtn")
            txt_to_copy = str(entry.get("translated", ""))
            btn_cp.clicked.connect(lambda checked, s=txt_to_copy: QApplication.clipboard().setText(s))
            rl.addWidget(btn_cp)
            self.hist_layout.addWidget(row)
