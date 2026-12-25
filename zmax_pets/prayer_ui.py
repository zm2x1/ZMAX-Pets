"""Prayer Times UI page, animated notification bubble, and background scheduler."""
from __future__ import annotations

import datetime
import os
import time
from typing import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    Qt,
    QThread,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .config import ConfigManager
from .i18n import Translator
from .prayer_times import (
    CALCULATION_METHODS,
    COMMON_TIMEZONES,
    COUNTRIES_DATA,
    MADHAB_OPTIONS,
    PRAYER_KEYS,
    NextPrayerInfo,
    calculate_prayer_times,
    detect_location_ip,
    format_countdown,
    format_prayer_time,
    get_location_label,
    get_next_prayer,
    safe_zoneinfo,
    sync_prayer_reminders_to_conf,
)
from .theme import COLORS


def play_prayer_sound() -> None:
    """Play a gentle cross-platform notification chime without blocking UI."""
    try:
        if os.name == "nt":
            import winsound
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
            return
    except Exception:
        pass
    try:
        QApplication.beep()
    except Exception:
        pass


class _LocationDetectWorker(QThread):
    finished_result = Signal(bool, object)

    def run(self) -> None:
        ok, payload = detect_location_ip(timeout=6.0)
        self.finished_result.emit(ok, payload)


class PrayerNotificationBubble(QWidget):
    """Animated black & neon-blue floating notification bubble for prayer reminders."""

    def __init__(
        self,
        title: str,
        message: str,
        time_text: str = "",
        logo_path: str = "",
        rtl: bool = True,
        duration_ms: int = 10000,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight)
        self.setFixedWidth(360)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)

        card = QFrame()
        card.setStyleSheet(
            f"""
            QFrame {{
                background-color: #080E1B;
                border: 1.5px solid {COLORS['neon']};
                border-radius: 14px;
            }}
            """
        )
        cl = QHBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(12)

        if logo_path and os.path.exists(logo_path):
            lbl_icon = QLabel()
            lbl_icon.setStyleSheet("border: none; background: transparent;")
            lbl_icon.setPixmap(
                QPixmap(logo_path).scaled(
                    44, 44, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            )
            cl.addWidget(lbl_icon)

        text_box = QVBoxLayout()
        text_box.setSpacing(3)

        hdr = QHBoxLayout()
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(
            f"border: none; background: transparent; color: {COLORS['neon']}; font-size: 12px; font-weight: 700;"
        )
        hdr.addWidget(lbl_title)
        hdr.addStretch(1)

        if time_text:
            lbl_time = QLabel(time_text)
            lbl_time.setStyleSheet(
                "border: none; background: rgba(0,200,255,0.14); color: #EAF2FF; "
                "font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 8px;"
            )
            hdr.addWidget(lbl_time)

        btn_close = QPushButton("×")
        btn_close.setFixedSize(22, 22)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { border: none; background: transparent; color: #8EA3C3; font-size: 16px; font-weight: 700; }"
            "QPushButton:hover { color: #FF4D6D; }"
        )
        btn_close.clicked.connect(self.dismiss)
        hdr.addWidget(btn_close)
        text_box.addLayout(hdr)

        lbl_msg = QLabel(message)
        lbl_msg.setWordWrap(True)
        lbl_msg.setStyleSheet(
            "border: none; background: transparent; color: #FFFFFF; font-size: 14px; font-weight: 700;"
        )
        text_box.addWidget(lbl_msg)
        cl.addLayout(text_box, 1)

        outer.addWidget(card)
        self.adjustSize()

        # Position cleanly above taskbar
        screen = QGuiApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            margin = 20
            if rtl:
                tx = geo.right() - self.width() - margin
            else:
                tx = geo.left() + margin
            ty = geo.bottom() - self.height() - margin
            self._target_pos = QPoint(tx, ty)
            self._start_pos = QPoint(tx, ty + 28)
        else:
            self._target_pos = QPoint(40, 40)
            self._start_pos = QPoint(40, 68)

        self.move(self._start_pos)
        self.setWindowOpacity(0.0)

        self._pos_anim = QPropertyAnimation(self, b"pos", self)
        self._pos_anim.setDuration(320)
        self._pos_anim.setStartValue(self._start_pos)
        self._pos_anim.setEndValue(self._target_pos)
        self._pos_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(280)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)

        self._close_timer = QTimer(self)
        self._close_timer.setSingleShot(True)
        self._close_timer.setInterval(duration_ms)
        self._close_timer.timeout.connect(self.dismiss)

    def show_animated(self) -> None:
        self.show()
        self.raise_()
        self._pos_anim.start()
        self._fade_anim.start()
        self._close_timer.start()

    def dismiss(self) -> None:
        self._close_timer.stop()
        fade = QPropertyAnimation(self, b"windowOpacity", self)
        fade.setDuration(220)
        fade.setStartValue(self.windowOpacity())
        fade.setEndValue(0.0)
        fade.finished.connect(self.close)
        fade.start()
        self._fade_out = fade

    def mousePressEvent(self, event) -> None:
        self.dismiss()


class PrayerScheduler:
    """Non-blocking scheduler with duplicate prevention, date rollover, and sleep/resume handling."""

    def __init__(
        self,
        config: ConfigManager,
        tr: Translator,
        on_countdown_update: Callable[[NextPrayerInfo | None, dict[str, datetime.datetime]], None],
        on_notify: Callable[[str, str, str], None],
    ):
        self.config = config
        self.tr = tr
        self.on_countdown_update = on_countdown_update
        self.on_notify = on_notify

        self._today_date: datetime.date | None = None
        self._today_times: dict[str, datetime.datetime] = {}
        self._last_wall_ts: float = time.time()
        self._last_notified: set[str] = set(
            self.config.data.get("prayer", {}).get("last_notified_keys", [])
        )

        self._timer = QTimer()
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        self.recalculate(force_sync=True)
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    @property
    def today_times(self) -> dict[str, datetime.datetime]:
        return self._today_times

    def recalculate(self, force_sync: bool = False) -> None:
        settings = self.config.data.get("prayer", {})
        tz = safe_zoneinfo(str(settings.get("timezone", "Africa/Cairo")))
        today = datetime.datetime.now(tz).date()
        self._today_date = today
        try:
            self._today_times = calculate_prayer_times(settings, today)
        except Exception:
            self._today_times = {}

        if force_sync and self._today_times:
            sync_prayer_reminders_to_conf(
                self.config.reminders_conf,
                settings,
                self._today_times,
                lambda k: self.tr.t(f"prayer_{k}"),
                lambda k: self.tr.t("prayer_notify_now_msg", name=self.tr.t(f"prayer_{k}")),
            )
        self._emit_countdown()

    def _emit_countdown(self) -> None:
        settings = self.config.data.get("prayer", {})
        try:
            nxt = get_next_prayer(settings)
        except Exception:
            nxt = None
        self.on_countdown_update(nxt, self._today_times)

    def _mark_notified(self, key: str) -> None:
        self._last_notified.add(key)
        # Keep only the latest 40 keys to keep config tiny
        trimmed = sorted(self._last_notified)[-40:]
        self._last_notified = set(trimmed)
        self.config.data["prayer"]["last_notified_keys"] = trimmed
        self.config.save()

    def _tick(self) -> None:
        settings = self.config.data.get("prayer", {})
        tz = safe_zoneinfo(str(settings.get("timezone", "Africa/Cairo")))
        now_dt = datetime.datetime.now(tz)
        now_wall = time.time()

        # Detect Windows sleep/resume or system clock jump (> 15s gap)
        resumed_from_sleep = (now_wall - self._last_wall_ts) > 15.0
        self._last_wall_ts = now_wall

        # Recalculate on date rollover or sleep resume
        if self._today_date != now_dt.date() or resumed_from_sleep or not self._today_times:
            self.recalculate(force_sync=True)

        self._emit_countdown()

        if not settings.get("enabled", False) or not self._today_times:
            return

        enabled_map = settings.get("enabled_prayers", {})
        adv_enabled = bool(settings.get("advance_enabled", False))
        adv_mins = max(1, min(60, int(settings.get("advance_minutes", 10))))
        date_iso = now_dt.date().isoformat()
        # Catch-up grace window (wider slightly after sleep resume, max 5 min)
        grace_seconds = 300 if resumed_from_sleep else 65

        for key in PRAYER_KEYS:
            if not enabled_map.get(key, key != "sunrise"):
                continue
            p_dt = self._today_times.get(key)
            if not p_dt:
                continue
            delta = (now_dt - p_dt).total_seconds()
            p_name = self.tr.t(f"prayer_{key}")

            # Exact prayer time trigger
            exact_key = f"{date_iso}:{key}:exact"
            if 0 <= delta <= grace_seconds and exact_key not in self._last_notified:
                self._mark_notified(exact_key)
                msg = self.tr.t("prayer_notify_now_msg", name=p_name)
                self.on_notify(self.tr.t("prayer_bubble_title"), msg, format_prayer_time(p_dt))

            # Advance reminder trigger
            if adv_enabled:
                adv_dt = p_dt - datetime.timedelta(minutes=adv_mins)
                adv_delta = (now_dt - adv_dt).total_seconds()
                adv_key = f"{date_iso}:{key}:adv{adv_mins}"
                if 0 <= adv_delta <= 65 and adv_key not in self._last_notified:
                    self._mark_notified(adv_key)
                    msg = self.tr.t("prayer_notify_adv_msg", mins=adv_mins, name=p_name)
                    self.on_notify(self.tr.t("prayer_bubble_title"), msg, format_prayer_time(p_dt))


class PrayerTimesPage(QScrollArea):
    """Dedicated Prayer Times management page styled in ZMAX Pets black & neon-blue theme."""

    def __init__(
        self,
        config: ConfigManager,
        tr: Translator,
        on_settings_changed: Callable[[], None],
        on_test_notify: Callable[[str, str, str], None],
        parent=None,
    ):
        super().__init__(parent)
        self.config = config
        self.tr = tr
        self.on_settings_changed = on_settings_changed
        self.on_test_notify = on_test_notify
        self._loading = False
        self._detect_worker: _LocationDetectWorker | None = None

        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        container.setObjectName("PrayerPageContent")
        container.setStyleSheet("QWidget#PrayerPageContent { background: transparent; }")
        self.root_layout = QVBoxLayout(container)
        self.root_layout.setContentsMargins(28, 24, 28, 24)
        self.root_layout.setSpacing(18)
        self.setWidget(container)

        self._build_ui()
        self.load_from_config()
        self.retranslate()

    def _build_ui(self) -> None:
        # Page Header
        hdr = QHBoxLayout()
        htext = QVBoxLayout()
        htext.setSpacing(2)
        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("PageTitle")
        self.lbl_sub = QLabel()
        self.lbl_sub.setObjectName("PageSubtitle")
        htext.addWidget(self.lbl_title)
        htext.addWidget(self.lbl_sub)
        hdr.addLayout(htext, 1)

        self.lbl_offline = QLabel()
        self.lbl_offline.setObjectName("HeroBadge")
        hdr.addWidget(self.lbl_offline)
        self.root_layout.addLayout(hdr)

        # First-time setup banner
        self.setup_banner = QFrame()
        self.setup_banner.setStyleSheet(
            "background-color: rgba(0, 200, 255, 0.10); border: 1px solid rgba(0, 200, 255, 0.45); border-radius: 12px;"
        )
        sb = QHBoxLayout(self.setup_banner)
        sb.setContentsMargins(16, 12, 16, 12)
        self.lbl_setup_banner = QLabel()
        self.lbl_setup_banner.setWordWrap(True)
        self.lbl_setup_banner.setStyleSheet("border: none; background: transparent; color: #EAF2FF; font-size: 13px;")
        sb.addWidget(self.lbl_setup_banner)
        self.root_layout.addWidget(self.setup_banner)

        # Next Prayer Hero Card
        hero = QFrame()
        hero.setObjectName("HeroCard")
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(24, 20, 24, 20)
        hl.setSpacing(20)

        left_info = QVBoxLayout()
        left_info.setSpacing(4)
        self.lbl_next_title = QLabel()
        self.lbl_next_title.setObjectName("MutedLabel")
        self.lbl_next_name = QLabel("—")
        self.lbl_next_name.setStyleSheet(f"font-size: 28px; font-weight: 800; color: {COLORS['neon']};")
        self.lbl_next_time = QLabel("")
        self.lbl_next_time.setStyleSheet("font-size: 14px; color: #C2D4EE; font-weight: 600;")
        self.lbl_loc_summary = QLabel("")
        self.lbl_loc_summary.setObjectName("MutedLabel")
        left_info.addWidget(self.lbl_next_title)
        left_info.addWidget(self.lbl_next_name)
        left_info.addWidget(self.lbl_next_time)
        left_info.addWidget(self.lbl_loc_summary)
        hl.addLayout(left_info, 1)

        right_cd = QVBoxLayout()
        right_cd.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_rem_title = QLabel()
        self.lbl_rem_title.setObjectName("MutedLabel")
        self.lbl_rem_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_countdown = QLabel("00:00:00")
        self.lbl_countdown.setStyleSheet(
            "font-size: 34px; font-weight: 800; color: #FFFFFF; font-family: Consolas, 'Segoe UI', monospace;"
        )
        self.lbl_countdown.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_cd.addWidget(self.lbl_rem_title)
        right_cd.addWidget(self.lbl_countdown)
        hl.addLayout(right_cd)
        self.root_layout.addWidget(hero)

        # Today's Prayer Times Grid
        times_card = QFrame()
        times_card.setObjectName("Card")
        tl = QVBoxLayout(times_card)
        tl.setContentsMargins(20, 16, 20, 16)
        tl.setSpacing(12)
        self.lbl_today_title = QLabel()
        self.lbl_today_title.setObjectName("SectionTitle")
        tl.addWidget(self.lbl_today_title)

        grid = QHBoxLayout()
        grid.setSpacing(10)
        self.prayer_cards: dict[str, tuple[QFrame, QLabel, QLabel]] = {}
        for key in PRAYER_KEYS:
            pc = QFrame()
            pc.setObjectName("StatCard")
            pcl = QVBoxLayout(pc)
            pcl.setContentsMargins(10, 12, 10, 12)
            pcl.setSpacing(4)
            nm = QLabel()
            nm.setAlignment(Qt.AlignmentFlag.AlignCenter)
            nm.setStyleSheet("font-size: 13px; font-weight: 700; color: #C2D4EE; border: none; background: transparent;")
            tm = QLabel("--:--")
            tm.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tm.setStyleSheet(f"font-size: 16px; font-weight: 800; color: {COLORS['neon']}; border: none; background: transparent;")
            pcl.addWidget(nm)
            pcl.addWidget(tm)
            grid.addWidget(pc, 1)
            self.prayer_cards[key] = (pc, nm, tm)
        tl.addLayout(grid)
        self.root_layout.addWidget(times_card)

        # Enable + Location Card
        loc_card = QFrame()
        loc_card.setObjectName("Card")
        ll = QVBoxLayout(loc_card)
        ll.setContentsMargins(20, 18, 20, 18)
        ll.setSpacing(12)

        top_row = QHBoxLayout()
        self.chk_enabled = QCheckBox()
        self.chk_enabled.setStyleSheet("font-size: 14px; font-weight: 700;")
        self.chk_enabled.toggled.connect(self._on_changed)
        top_row.addWidget(self.chk_enabled)
        top_row.addStretch(1)
        self.btn_detect = QPushButton()
        self.btn_detect.setObjectName("SecondaryBtn")
        self.btn_detect.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_detect.clicked.connect(self._on_detect_clicked)
        top_row.addWidget(self.btn_detect)
        ll.addLayout(top_row)

        self.lbl_loc_section = QLabel()
        self.lbl_loc_section.setObjectName("SectionTitle")
        ll.addWidget(self.lbl_loc_section)

        lgrid = QGridLayout()
        lgrid.setSpacing(10)

        self.lbl_country = QLabel()
        self.combo_country = QComboBox()
        self.combo_country.currentIndexChanged.connect(self._on_country_changed)

        self.lbl_city = QLabel()
        self.combo_city = QComboBox()
        self.combo_city.currentIndexChanged.connect(self._on_city_changed)

        self.lbl_method = QLabel()
        self.combo_method = QComboBox()
        self.combo_method.currentIndexChanged.connect(self._on_changed)

        self.lbl_madhab = QLabel()
        self.combo_madhab = QComboBox()
        self.combo_madhab.currentIndexChanged.connect(self._on_changed)

        self.lbl_tz = QLabel()
        self.combo_tz = QComboBox()
        self.combo_tz.setEditable(True)
        for tz in COMMON_TIMEZONES:
            self.combo_tz.addItem(tz, tz)
        self.combo_tz.currentTextChanged.connect(self._on_changed)

        lgrid.addWidget(self.lbl_country, 0, 0)
        lgrid.addWidget(self.combo_country, 0, 1)
        lgrid.addWidget(self.lbl_city, 0, 2)
        lgrid.addWidget(self.combo_city, 0, 3)

        lgrid.addWidget(self.lbl_method, 1, 0)
        lgrid.addWidget(self.combo_method, 1, 1)
        lgrid.addWidget(self.lbl_madhab, 1, 2)
        lgrid.addWidget(self.combo_madhab, 1, 3)

        lgrid.addWidget(self.lbl_tz, 2, 0)
        lgrid.addWidget(self.combo_tz, 2, 1, 1, 3)
        ll.addLayout(lgrid)

        self.chk_manual = QCheckBox()
        self.chk_manual.toggled.connect(self._on_manual_toggled)
        ll.addWidget(self.chk_manual)

        coord_row = QHBoxLayout()
        coord_row.setSpacing(10)
        self.lbl_lat = QLabel()
        self.spin_lat = QDoubleSpinBox()
        self.spin_lat.setRange(-90.0, 90.0)
        self.spin_lat.setDecimals(4)
        self.spin_lat.setSingleStep(0.01)
        self.spin_lat.valueChanged.connect(self._on_changed)

        self.lbl_lon = QLabel()
        self.spin_lon = QDoubleSpinBox()
        self.spin_lon.setRange(-180.0, 180.0)
        self.spin_lon.setDecimals(4)
        self.spin_lon.setSingleStep(0.01)
        self.spin_lon.valueChanged.connect(self._on_changed)

        coord_row.addWidget(self.lbl_lat)
        coord_row.addWidget(self.spin_lat, 1)
        coord_row.addWidget(self.lbl_lon)
        coord_row.addWidget(self.spin_lon, 1)
        ll.addLayout(coord_row)
        self.root_layout.addWidget(loc_card)

        # Notification Preferences Card
        notif_card = QFrame()
        notif_card.setObjectName("Card")
        nl = QVBoxLayout(notif_card)
        nl.setContentsMargins(20, 18, 20, 18)
        nl.setSpacing(10)

        nhdr = QHBoxLayout()
        self.lbl_prefs_title = QLabel()
        self.lbl_prefs_title.setObjectName("SectionTitle")
        nhdr.addWidget(self.lbl_prefs_title)
        nhdr.addStretch(1)
        self.btn_test = QPushButton()
        self.btn_test.setObjectName("PrimaryBtn")
        self.btn_test.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_test.clicked.connect(self._test_notification)
        nhdr.addWidget(self.btn_test)
        nl.addLayout(nhdr)

        self.chk_bubble = QCheckBox()
        self.chk_bubble.toggled.connect(self._on_changed)
        nl.addWidget(self.chk_bubble)

        self.chk_sound = QCheckBox()
        self.chk_sound.toggled.connect(self._on_changed)
        nl.addWidget(self.chk_sound)

        self.chk_tray = QCheckBox()
        self.chk_tray.toggled.connect(self._on_changed)
        nl.addWidget(self.chk_tray)

        adv_row = QHBoxLayout()
        self.chk_adv = QCheckBox()
        self.chk_adv.toggled.connect(self._on_changed)
        self.spin_adv = QSpinBox()
        self.spin_adv.setRange(1, 60)
        self.spin_adv.setMaximumWidth(80)
        self.spin_adv.valueChanged.connect(self._on_changed)
        adv_row.addWidget(self.chk_adv)
        adv_row.addWidget(self.spin_adv)
        adv_row.addStretch(1)
        nl.addLayout(adv_row)
        self.root_layout.addWidget(notif_card)

        # Per-prayer enable & manual minute adjustments
        cust_card = QFrame()
        cust_card.setObjectName("Card")
        ccl = QVBoxLayout(cust_card)
        ccl.setContentsMargins(20, 18, 20, 18)
        ccl.setSpacing(10)

        self.lbl_cust_title = QLabel()
        self.lbl_cust_title.setObjectName("SectionTitle")
        self.lbl_cust_hint = QLabel()
        self.lbl_cust_hint.setObjectName("MutedLabel")
        ccl.addWidget(self.lbl_cust_title)
        ccl.addWidget(self.lbl_cust_hint)

        cgrid = QGridLayout()
        cgrid.setSpacing(10)
        self.prayer_checks: dict[str, QCheckBox] = {}
        self.prayer_adjs: dict[str, QSpinBox] = {}
        for idx, key in enumerate(PRAYER_KEYS):
            chk = QCheckBox()
            chk.toggled.connect(self._on_changed)
            spin = QSpinBox()
            spin.setRange(-60, 60)
            spin.setMaximumWidth(90)
            spin.valueChanged.connect(self._on_changed)
            row = idx // 2
            col = (idx % 2) * 2
            cgrid.addWidget(chk, row, col)
            cgrid.addWidget(spin, row, col + 1)
            self.prayer_checks[key] = chk
            self.prayer_adjs[key] = spin
        ccl.addLayout(cgrid)
        self.root_layout.addWidget(cust_card)

        self.root_layout.addStretch(1)

    def _populate_countries(self) -> None:
        cur = self.config.data.get("prayer", {}).get("country", "EG")
        self.combo_country.clear()
        for code, (ar_n, en_n, _, _) in COUNTRIES_DATA.items():
            self.combo_country.addItem(ar_n if self.tr.is_rtl else en_n, code)
        idx = self.combo_country.findData(cur)
        self.combo_country.setCurrentIndex(max(0, idx))

    def _populate_cities(self, country_code: str, selected_city: str | None = None) -> None:
        self.combo_city.clear()
        entry = COUNTRIES_DATA.get(country_code)
        if not entry:
            return
        for cid, ar_c, en_c, _, _, _ in entry[3]:
            self.combo_city.addItem(ar_c if self.tr.is_rtl else en_c, cid)
        if selected_city:
            idx = self.combo_city.findData(selected_city)
            if idx >= 0:
                self.combo_city.setCurrentIndex(idx)

    def _populate_methods_and_madhab(self) -> None:
        p = self.config.data.get("prayer", {})
        self.combo_method.clear()
        for key, ar_m, en_m in CALCULATION_METHODS:
            self.combo_method.addItem(ar_m if self.tr.is_rtl else en_m, key)
        idx = self.combo_method.findData(p.get("method", "EGYPTIAN"))
        self.combo_method.setCurrentIndex(max(0, idx))

        self.combo_madhab.clear()
        for key, ar_m, en_m in MADHAB_OPTIONS:
            self.combo_madhab.addItem(ar_m if self.tr.is_rtl else en_m, key)
        midx = self.combo_madhab.findData(p.get("madhab", "SHAFI"))
        self.combo_madhab.setCurrentIndex(max(0, midx))

    def load_from_config(self) -> None:
        self._loading = True
        p = self.config.data.get("prayer", {})
        self._populate_countries()
        self._populate_cities(p.get("country", "EG"), p.get("city", "cairo"))
        self._populate_methods_and_madhab()

        self.chk_enabled.setChecked(bool(p.get("enabled", False)))
        self.chk_manual.setChecked(bool(p.get("use_manual_coords", False)))
        self.spin_lat.setValue(float(p.get("latitude", 30.0444)))
        self.spin_lon.setValue(float(p.get("longitude", 31.2357)))
        self.combo_tz.setCurrentText(str(p.get("timezone", "Africa/Cairo")))
        self.spin_lat.setEnabled(self.chk_manual.isChecked())
        self.spin_lon.setEnabled(self.chk_manual.isChecked())
        self.combo_country.setEnabled(not self.chk_manual.isChecked())
        self.combo_city.setEnabled(not self.chk_manual.isChecked())

        self.chk_bubble.setChecked(bool(p.get("notify_bubble", True)))
        self.chk_sound.setChecked(bool(p.get("notify_sound", True)))
        self.chk_tray.setChecked(bool(p.get("notify_tray", True)))
        self.chk_adv.setChecked(bool(p.get("advance_enabled", False)))
        self.spin_adv.setValue(int(p.get("advance_minutes", 10)))

        ep = p.get("enabled_prayers", {})
        adj = p.get("adjustments", {})
        for key in PRAYER_KEYS:
            self.prayer_checks[key].setChecked(bool(ep.get(key, key != "sunrise")))
            self.prayer_adjs[key].setValue(int(adj.get(key, 0)))

        self.setup_banner.setVisible(not bool(p.get("setup_completed", False)))
        self._loading = False

    def retranslate(self) -> None:
        self._loading = True
        self.lbl_title.setText(self.tr.t("prayer_title"))
        self.lbl_sub.setText(self.tr.t("prayer_subtitle"))
        self.lbl_offline.setText(self.tr.t("prayer_offline_badge"))
        self.lbl_setup_banner.setText(self.tr.t("prayer_setup_banner"))
        self.lbl_next_title.setText(self.tr.t("prayer_next_label"))
        self.lbl_rem_title.setText(self.tr.t("prayer_remaining_label"))
        self.lbl_today_title.setText(self.tr.t("prayer_today_times"))
        self.chk_enabled.setText(self.tr.t("prayer_enable"))
        self.lbl_loc_section.setText(self.tr.t("prayer_location_section"))
        self.lbl_country.setText(self.tr.t("prayer_country"))
        self.lbl_city.setText(self.tr.t("prayer_city"))
        self.lbl_method.setText(self.tr.t("prayer_method"))
        self.lbl_madhab.setText(self.tr.t("prayer_madhab"))
        self.lbl_tz.setText(self.tr.t("prayer_tz"))
        self.btn_detect.setText(self.tr.t("prayer_detect_btn"))
        self.chk_manual.setText(self.tr.t("prayer_manual_coords"))
        self.lbl_lat.setText(self.tr.t("prayer_lat"))
        self.lbl_lon.setText(self.tr.t("prayer_lon"))
        self.lbl_prefs_title.setText(self.tr.t("prayer_prefs_section"))
        self.chk_bubble.setText(self.tr.t("prayer_notify_bubble"))
        self.chk_sound.setText(self.tr.t("prayer_notify_sound"))
        self.chk_tray.setText(self.tr.t("prayer_notify_tray"))
        self.chk_adv.setText(self.tr.t("prayer_advance_enable"))
        self.btn_test.setText(self.tr.t("prayer_test_btn"))
        self.lbl_cust_title.setText(self.tr.t("prayer_customize_section"))
        self.lbl_cust_hint.setText(self.tr.t("prayer_adjust_hint"))

        p = self.config.data.get("prayer", {})
        self._populate_countries()
        self._populate_cities(p.get("country", "EG"), p.get("city", "cairo"))
        self._populate_methods_and_madhab()

        suffix = f" {self.tr.t('prayer_min_suffix')}"
        for key in PRAYER_KEYS:
            pname = self.tr.t(f"prayer_{key}")
            self.prayer_cards[key][1].setText(pname)
            self.prayer_checks[key].setText(pname)
            self.prayer_adjs[key].setSuffix(suffix)

        self.lbl_loc_summary.setText(
            f"{get_location_label(p, self.tr.lang)}  •  {p.get('timezone', 'Africa/Cairo')}"
        )
        self._loading = False

    def _on_country_changed(self) -> None:
        if self._loading:
            return
        code = self.combo_country.currentData()
        entry = COUNTRIES_DATA.get(code)
        if not entry:
            return
        self._loading = True
        self._populate_cities(code)
        # Apply country's recommended method and first city's coords/tz
        midx = self.combo_method.findData(entry[2])
        if midx >= 0:
            self.combo_method.setCurrentIndex(midx)
        if entry[3]:
            _, _, _, lat, lon, tz = entry[3][0]
            self.spin_lat.setValue(lat)
            self.spin_lon.setValue(lon)
            self.combo_tz.setCurrentText(tz)
        self._loading = False
        self._on_changed()

    def _on_city_changed(self) -> None:
        if self._loading:
            return
        code = self.combo_country.currentData()
        city_id = self.combo_city.currentData()
        entry = COUNTRIES_DATA.get(code)
        if entry:
            for cid, _, _, lat, lon, tz in entry[3]:
                if cid == city_id:
                    self._loading = True
                    self.spin_lat.setValue(lat)
                    self.spin_lon.setValue(lon)
                    self.combo_tz.setCurrentText(tz)
                    self._loading = False
                    break
        self._on_changed()

    def _on_manual_toggled(self, checked: bool) -> None:
        self.spin_lat.setEnabled(checked)
        self.spin_lon.setEnabled(checked)
        self.combo_country.setEnabled(not checked)
        self.combo_city.setEnabled(not checked)
        if not self._loading:
            self._on_changed()

    def _on_changed(self) -> None:
        if self._loading:
            return
        p = self.config.data["prayer"]
        p["enabled"] = bool(self.chk_enabled.isChecked())
        p["setup_completed"] = True
        p["country"] = self.combo_country.currentData() or p.get("country", "EG")
        p["city"] = self.combo_city.currentData() or p.get("city", "cairo")
        p["use_manual_coords"] = bool(self.chk_manual.isChecked())
        p["latitude"] = round(float(self.spin_lat.value()), 4)
        p["longitude"] = round(float(self.spin_lon.value()), 4)
        p["timezone"] = self.combo_tz.currentText().strip() or "UTC"
        p["method"] = self.combo_method.currentData() or "EGYPTIAN"
        p["madhab"] = self.combo_madhab.currentData() or "SHAFI"
        p["notify_bubble"] = bool(self.chk_bubble.isChecked())
        p["notify_sound"] = bool(self.chk_sound.isChecked())
        p["notify_tray"] = bool(self.chk_tray.isChecked())
        p["advance_enabled"] = bool(self.chk_adv.isChecked())
        p["advance_minutes"] = int(self.spin_adv.value())
        for key in PRAYER_KEYS:
            p["enabled_prayers"][key] = bool(self.prayer_checks[key].isChecked())
            p["adjustments"][key] = int(self.prayer_adjs[key].value())

        self.setup_banner.setVisible(False)
        self.lbl_loc_summary.setText(
            f"{get_location_label(p, self.tr.lang)}  •  {p['timezone']}"
        )
        self.config.save()
        self.on_settings_changed()

    def _on_detect_clicked(self) -> None:
        reply = QMessageBox.question(
            self,
            self.tr.t("prayer_detect_perm_title"),
            self.tr.t("prayer_detect_perm_msg"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.btn_detect.setEnabled(False)
        self._detect_worker = _LocationDetectWorker(self)
        self._detect_worker.finished_result.connect(self._on_detect_done)
        self._detect_worker.start()

    def _on_detect_done(self, ok: bool, payload) -> None:
        self.btn_detect.setEnabled(True)
        if not ok:
            QMessageBox.warning(
                self,
                self.tr.t("warning"),
                self.tr.t("prayer_detect_fail", error=str(payload)),
            )
            return
        self._loading = True
        self.chk_manual.setChecked(True)
        self.spin_lat.setEnabled(True)
        self.spin_lon.setEnabled(True)
        self.combo_country.setEnabled(False)
        self.combo_city.setEnabled(False)
        self.spin_lat.setValue(float(payload["latitude"]))
        self.spin_lon.setValue(float(payload["longitude"]))
        self.combo_tz.setCurrentText(str(payload["timezone"]))
        self._loading = False
        self._on_changed()
        QMessageBox.information(self, self.tr.t("success"), self.tr.t("prayer_detect_ok"))

    def _test_notification(self) -> None:
        msg = self.tr.t("prayer_notify_now_msg", name=self.tr.t("prayer_maghrib"))
        now_txt = datetime.datetime.now().strftime("%I:%M %p").lstrip("0")
        self.on_test_notify(self.tr.t("prayer_bubble_title"), msg, now_txt)

    def update_times_display(
        self,
        nxt: NextPrayerInfo | None,
        today_times: dict[str, datetime.datetime],
    ) -> None:
        for key, (card, _, tm_lbl) in self.prayer_cards.items():
            dt = today_times.get(key)
            tm_lbl.setText(format_prayer_time(dt) if dt else "--:--")
            is_next = nxt is not None and nxt.key == key and not nxt.is_tomorrow
            if is_next:
                card.setStyleSheet(
                    f"QFrame#StatCard {{ background-color: #0E1C33; border: 1.5px solid {COLORS['neon']}; border-radius: 12px; }}"
                )
            else:
                card.setStyleSheet("")

        if nxt is not None:
            pname = self.tr.t(f"prayer_{nxt.key}")
            if nxt.is_tomorrow:
                pname = f"{pname} ({self.tr.t('prayer_tomorrow')})"
            self.lbl_next_name.setText(pname)
            self.lbl_next_time.setText(format_prayer_time(nxt.dt))
            self.lbl_countdown.setText(format_countdown(nxt.seconds_remaining))
        else:
            self.lbl_next_name.setText("—")
            self.lbl_next_time.setText("")
            self.lbl_countdown.setText("00:00:00")
