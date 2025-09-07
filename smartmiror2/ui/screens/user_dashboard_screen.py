# ui/screens/user_dashboard_screen.py
import os
import requests
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                             QSpacerItem, QSizePolicy, QFrame, QGridLayout, QMessageBox)
from PyQt6.QtGui import QFont, QPixmap, QColor, QPalette, QIcon
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QUrl, QPropertyAnimation, QEasingCurve, QRect
import vlc

from config import UI_OPACITY, DEFAULT_CITY, USER_MUSIC_LIBRARY_FOLDER, DEFAULT_COVER_IMAGE, WINDOW_WIDTH, \
    WINDOW_HEIGHT, UI_SIDE_PANEL_WIDTH
from core.weather_service import WeatherService
from core.music_manager import MusicManager
from ui.widgets.music_player_widget import MusicPlayerWidget


class UserDashboardScreen(QWidget):
    logout_requested_signal = pyqtSignal() # این سیگنال برای خروج داخلی (مثلا بعد از حذف) استفاده می‌شود
    explicit_logout_requested_signal = pyqtSignal() # سیگنال جدید برای دکمه خروج
    delete_account_requested_signal = pyqtSignal(str)

    PANEL_COLLAPSED_WIDTH = 40
    PANEL_EXPANDED_WIDTH_FACTOR = 1.4

    def __init__(self, profile_manager_ref, parent=None):
        super().__init__(parent)
        self.profile_manager = profile_manager_ref
        self.current_user_profile_data = None
        self.active_user_on_dashboard = None
        self.weather_service = WeatherService()
        self.dashboard_music_manager = MusicManager()

        self.is_panel_expanded = True
        self.panel_expanded_width = int(UI_SIDE_PANEL_WIDTH * self.PANEL_EXPANDED_WIDTH_FACTOR)

        self._init_ui()
        self.weather_update_timer = QTimer(self)
        self.weather_update_timer.timeout.connect(self._trigger_fetch_weather_data)
        self.music_progress_poll_timer = QTimer(self)
        self.music_progress_poll_timer.timeout.connect(self._poll_dashboard_music_progress)
        self.music_progress_poll_timer.setInterval(500)

    def _init_ui(self):
        self.page_layout = QHBoxLayout(self)
        self.page_layout.setContentsMargins(0, 0, 0, 0)
        self.page_layout.setSpacing(0)
        self.setStyleSheet("background-color: transparent;")

        self.content_panel_container = QWidget(self)
        self.content_panel_container.setFixedWidth(self.panel_expanded_width)

        self.content_panel = QFrame(self.content_panel_container)
        self.content_panel.setObjectName("dashboardContentPanel")
        self.content_panel.setStyleSheet(
            f"""
            #dashboardContentPanel {{
                background-color: rgba(35, 40, 50, {UI_OPACITY * 0.92 * 255}); 
                border-top-right-radius: 20px;
                border-bottom-right-radius: 20px;
            }}
            """
        )
        panel_main_layout = QVBoxLayout(self.content_panel)
        panel_main_layout.setContentsMargins(15, 15, 15, 15)
        panel_main_layout.setSpacing(15)
        panel_main_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.btn_toggle_panel = QPushButton(">", self.content_panel)
        self.btn_toggle_panel.setFixedSize(30, 30)
        self.btn_toggle_panel.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.btn_toggle_panel.setStyleSheet("""
            QPushButton { 
                background-color: rgba(255,255,255,0.1); color: white; 
                border-radius: 15px; border: 1px solid rgba(255,255,255,0.2);
            }
            QPushButton:hover { background-color: rgba(255,255,255,0.2); }
        """)
        self.btn_toggle_panel.clicked.connect(self.toggle_panel_visibility)
        toggle_button_bar_layout = QHBoxLayout()
        toggle_button_bar_layout.addStretch()
        toggle_button_bar_layout.addWidget(self.btn_toggle_panel)
        panel_main_layout.addLayout(toggle_button_bar_layout)

        self.welcome_user_label = QLabel("خوش آمدید!", self.content_panel)
        self.welcome_user_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        self.welcome_user_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.welcome_user_label.setStyleSheet(
            f"color: white; background-color: transparent;"
            "padding: 5px; margin-bottom: 5px;"
        )
        self.welcome_user_label.setVisible(False)
        panel_main_layout.addWidget(self.welcome_user_label)

        self.dashboard_music_player_widget = MusicPlayerWidget(self.content_panel)
        self.dashboard_music_player_widget.play_pause_clicked.connect(self._toggle_dashboard_music)
        self.dashboard_music_player_widget.next_clicked.connect(self._play_next_dashboard_song)
        self.dashboard_music_player_widget.previous_clicked.connect(self._play_previous_dashboard_song)
        self.dashboard_music_player_widget.setVisible(False)
        panel_main_layout.addWidget(self.dashboard_music_player_widget)

        panel_main_layout.addSpacing(10)

        self.weather_display_widget = QFrame(self.content_panel)
        self.weather_display_widget.setMinimumHeight(110)
        weather_palette = self.weather_display_widget.palette()
        weather_palette.setColor(QPalette.ColorRole.Window, QColor(60, 65, 75, int(UI_OPACITY * 180)))
        self.weather_display_widget.setAutoFillBackground(True);
        self.weather_display_widget.setPalette(weather_palette)
        self.weather_display_widget.setStyleSheet("border-radius: 12px; border: 1px solid rgba(100,100,120,0.1);")
        weather_layout = QVBoxLayout(self.weather_display_widget)
        weather_layout.setContentsMargins(10, 8, 10, 8);
        weather_layout.setSpacing(3)
        self.weather_city_label = QLabel("شهر: --", self.weather_display_widget)
        self.weather_city_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.weather_temp_label = QLabel("--°C", self.weather_display_widget)
        self.weather_temp_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        self.weather_desc_label = QLabel("وضعیت: --", self.weather_display_widget)
        self.weather_desc_label.setFont(QFont("Arial", 9))
        self.weather_icon_label = QLabel(self.weather_display_widget)
        self.weather_icon_label.setFixedSize(40, 40);
        self.weather_icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for lbl in [self.weather_city_label, self.weather_temp_label, self.weather_desc_label, self.weather_icon_label]:
            lbl.setStyleSheet("color: white; background-color: transparent; border: none;")
        weather_top_row_layout = QHBoxLayout();
        weather_text_layout = QVBoxLayout()
        weather_text_layout.addWidget(self.weather_city_label);
        weather_text_layout.addWidget(self.weather_temp_label)
        weather_top_row_layout.addLayout(weather_text_layout);
        weather_top_row_layout.addStretch()
        weather_top_row_layout.addWidget(self.weather_icon_label)
        weather_layout.addLayout(weather_top_row_layout);
        weather_layout.addWidget(self.weather_desc_label)
        weather_layout.addStretch();
        self.weather_display_widget.setVisible(False)
        panel_main_layout.addWidget(self.weather_display_widget)

        panel_main_layout.addStretch(1)

        # دکمه خروج از حساب
        self.btn_logout = QPushButton("خروج از حساب", self.content_panel)
        self.btn_logout.setMinimumHeight(45)
        self.btn_logout.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.btn_logout.setStyleSheet(f"""
            QPushButton {{ background-color: rgba(52, 152, 219, {UI_OPACITY * 180}); color: white; border-radius: 10px; border: 1px solid rgba(41, 128, 185, {UI_OPACITY * 100}); }}
            QPushButton:hover {{ background-color: rgba(41, 128, 185, {UI_OPACITY * 210}); }}
        """)
        self.btn_logout.clicked.connect(self.explicit_logout_requested_signal.emit)
        panel_main_layout.addWidget(self.btn_logout)

        # دکمه حذف حساب
        self.btn_delete_account = QPushButton("حذف حساب", self.content_panel)
        self.btn_delete_account.setMinimumHeight(45)
        self.btn_delete_account.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.btn_delete_account.setStyleSheet(f"""
            QPushButton {{ background-color: rgba(192, 57, 43, {UI_OPACITY * 190}); color: white; border-radius: 10px; border: 1px solid rgba(231, 76, 60, {UI_OPACITY * 80}); margin-top: 8px; }}
            QPushButton:hover {{ background-color: rgba(231, 76, 60, {UI_OPACITY * 210}); }}
        """)
        self.btn_delete_account.clicked.connect(self._trigger_delete_account)
        panel_main_layout.addWidget(self.btn_delete_account)

        panel_fill_layout = QVBoxLayout(self.content_panel_container)
        panel_fill_layout.setContentsMargins(0, 0, 0, 0)
        panel_fill_layout.addWidget(self.content_panel)

        self.page_layout.addWidget(self.content_panel_container)
        self.page_layout.addStretch(1)

    def toggle_panel_visibility(self):
        current_width = self.content_panel_container.width()
        self.is_panel_expanded = not self.is_panel_expanded

        self.animation = QPropertyAnimation(self.content_panel_container, b"minimumWidth")
        self.animation.setDuration(300)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)

        if self.is_panel_expanded:
            self.animation.setStartValue(self.PANEL_COLLAPSED_WIDTH)
            self.animation.setEndValue(self.panel_expanded_width)
            self.btn_toggle_panel.setText(">")
            for child in self.content_panel.findChildren(QWidget):
                if child != self.btn_toggle_panel:
                    child.setVisible(True)
            self.welcome_user_label.setVisible(bool(self.active_user_on_dashboard))
            self.dashboard_music_player_widget.setVisible(
                self.dashboard_music_manager.music_files and self.current_user_profile_data.get("ask_music_preference",
                                                                                                False) if self.current_user_profile_data else False)
            self.weather_display_widget.setVisible(self.current_user_profile_data.get("receive_weather",
                                                                                      False) if self.current_user_profile_data else False)
            self.btn_logout.setVisible(True)
            self.btn_delete_account.setVisible(True)
        else:
            self.animation.setStartValue(current_width)
            self.animation.setEndValue(self.PANEL_COLLAPSED_WIDTH)
            self.btn_toggle_panel.setText("<")
            for child in self.content_panel.findChildren(QWidget):
                if child != self.btn_toggle_panel:
                    child.setVisible(False)

        self.animation.finished.connect(self._animation_finished)
        self.animation.start()

    def _animation_finished(self):
        if self.is_panel_expanded:
            self.content_panel_container.setFixedWidth(self.panel_expanded_width)
        else:
            self.content_panel_container.setFixedWidth(self.PANEL_COLLAPSED_WIDTH)

    def load_user_dashboard_data(self, username):
        self.active_user_on_dashboard = username
        self.current_user_profile_data = self.profile_manager.get_user_profile(username)
        if not self.current_user_profile_data:
            self.logout_requested_signal.emit();
            return

        self.welcome_user_label.setText(f"{username}، خوش آمدید!")

        if self.is_panel_expanded:
            self.content_panel_container.setFixedWidth(self.panel_expanded_width)
            self.btn_toggle_panel.setText(">")
            self.welcome_user_label.setVisible(True)
            self.btn_logout.setVisible(True)
            self.btn_delete_account.setVisible(True)
        else:
            self.content_panel_container.setFixedWidth(self.PANEL_COLLAPSED_WIDTH)
            self.btn_toggle_panel.setText("<")
            for w in [self.welcome_user_label, self.dashboard_music_player_widget, self.weather_display_widget, self.btn_logout, self.btn_delete_account]:
                w.setVisible(False)

        if self.current_user_profile_data.get("receive_weather", False):
            city = self.current_user_profile_data.get("weather_city", DEFAULT_CITY)
            if city:
                self._trigger_fetch_weather_data()
                if not self.weather_update_timer.isActive(): self.weather_update_timer.start(30 * 60 * 1000)
            self.weather_display_widget.setVisible(self.is_panel_expanded and bool(city))
        else:
            self.weather_display_widget.setVisible(False)
            if self.weather_update_timer.isActive(): self.weather_update_timer.stop()

        user_wants_music = self.current_user_profile_data.get("ask_music_preference", False)
        user_song_filepaths = self.current_user_profile_data.get("music_preferences", [])
        if user_wants_music and user_song_filepaths:
            self.dashboard_music_manager.music_files = []
            self.dashboard_music_manager.metadata_list = []
            for filepath in user_song_filepaths:
                if os.path.exists(filepath):
                    self.dashboard_music_manager.music_files.append(filepath)
                    filename = os.path.basename(filepath);
                    title = os.path.splitext(filename)[0]
                    artist = "هنرمند ناشناس";
                    cover_pixmap = QPixmap(DEFAULT_COVER_IMAGE)
                    try:
                        from mutagen.id3 import ID3, ID3NoHeaderError
                        if filename.lower().endswith('.mp3'):
                            audio_tags = ID3(filepath)
                            if "TIT2" in audio_tags: title = str(audio_tags["TIT2"].text[0])
                            if "TPE1" in audio_tags: artist = str(audio_tags["TPE1"].text[0])
                            if "APIC:" in audio_tags:
                                apic_data = audio_tags.getall("APIC:")[0].data
                                temp_pixmap = QPixmap();
                                if temp_pixmap.loadFromData(apic_data): cover_pixmap = temp_pixmap
                    except Exception:
                        pass
                    self.dashboard_music_manager.metadata_list.append({
                        "title": title, "artist": artist, "album": "پلی‌لیست شما",
                        "cover_pixmap": cover_pixmap, "filepath": filepath
                    })
            if self.dashboard_music_manager.music_files:
                self.dashboard_music_manager.current_song_index = 0
                self._update_dashboard_music_player_ui()
                self.dashboard_music_player_widget.setVisible(self.is_panel_expanded)
            else:
                self.dashboard_music_player_widget.setVisible(False)
        else:
            self.dashboard_music_player_widget.setVisible(False)
            if self.dashboard_music_manager: self.dashboard_music_manager.stop_playback()

    def _trigger_fetch_weather_data(self):
        if not self.current_user_profile_data or not self.weather_service: return
        city = self.current_user_profile_data.get("weather_city", DEFAULT_CITY)
        if not city: self.weather_display_widget.setVisible(False); return
        weather_data = self.weather_service.get_current_weather(city_name=city)
        if self.is_panel_expanded: self.weather_display_widget.setVisible(True)
        if weather_data:
            self.weather_city_label.setText(f"شهر: {weather_data['city']}")
            self.weather_temp_label.setText(f"{weather_data.get('temperature', '--')}°C")
            self.weather_desc_label.setText(weather_data.get('description', 'نامشخص'))
            icon_code = weather_data.get('icon_code')
            if icon_code:
                self._download_and_set_weather_icon(icon_code)
            else:
                self.weather_icon_label.clear()
        else:
            self.weather_city_label.setText(f"شهر: {city.split(',')[0]}")
            self.weather_temp_label.setText("خطا");
            self.weather_desc_label.setText("عدم دریافت اطلاعات")
            self.weather_icon_label.clear()

    def _download_and_set_weather_icon(self, icon_code):
        icon_url = self.weather_service.get_weather_icon_url(icon_code)
        if not icon_url: self.weather_icon_label.clear(); return
        try:
            response = requests.get(icon_url, stream=True, timeout=5)
            response.raise_for_status();
            image_data = response.content
            pixmap = QPixmap()
            if pixmap.loadFromData(image_data):
                self.weather_icon_label.setPixmap(
                    pixmap.scaled(self.weather_icon_label.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation))
            else:
                self.weather_icon_label.clear()
        except Exception as e:
            print(f"UserDashboard: خطا در دانلود آیکون هواشناسی: {e}"); self.weather_icon_label.clear()

    def _update_dashboard_music_player_ui(self):
        if not self.dashboard_music_manager: return
        title, artist, cover = self.dashboard_music_manager.get_current_song_metadata_tuple()
        self.dashboard_music_player_widget.update_song_info(title, artist, cover)
        self.dashboard_music_player_widget.set_playing_state(self.dashboard_music_manager.is_playing)
        if self.music_progress_poll_timer.isActive() and not self.dashboard_music_manager.is_playing:
            self.music_progress_poll_timer.stop()
        elif not self.music_progress_poll_timer.isActive() and self.dashboard_music_manager.is_playing:
            self.music_progress_poll_timer.start()

    def _poll_dashboard_music_progress(self):
        if not self.dashboard_music_manager or not self.dashboard_music_manager.player:
            if self.music_progress_poll_timer.isActive(): self.music_progress_poll_timer.stop()
            return
        if self.dashboard_music_manager.is_playing:
            player_state = self.dashboard_music_manager.player.get_state()
            if player_state == vlc.State.Ended:
                self.dashboard_music_player_widget.set_playing_state(False)
                self.dashboard_music_manager.is_playing = False
                if self.music_progress_poll_timer.isActive(): self.music_progress_poll_timer.stop()
        elif self.music_progress_poll_timer.isActive():
            self.music_progress_poll_timer.stop()

    def _toggle_dashboard_music(self):
        if not self.dashboard_music_manager or not self.dashboard_music_manager.music_files: return
        self.dashboard_music_manager.toggle_play_pause()
        self._update_dashboard_music_player_ui()

    def _play_next_dashboard_song(self):
        if not self.dashboard_music_manager: return
        if self.dashboard_music_manager.play_next(): self._update_dashboard_music_player_ui()

    def _play_previous_dashboard_song(self):
        if not self.dashboard_music_manager: return
        if self.dashboard_music_manager.play_previous(): self._update_dashboard_music_player_ui()

    def _trigger_delete_account(self):
        username_to_delete = self.active_user_on_dashboard
        if not username_to_delete:
            if self.current_user_profile_data: username_to_delete = self.current_user_profile_data.get("username")
        if not username_to_delete: QMessageBox.warning(self, "خطا", "نام کاربری برای حذف مشخص نیست."); return
        reply = QMessageBox.question(self, "تایید حذف حساب",
                                     f"آیا از حذف حساب کاربری '{username_to_delete}' مطمئن هستید؟ این عمل قابل بازگشت نیست.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.delete_account_requested_signal.emit(username_to_delete)

    def set_active(self, active, username=None):
        self.active_user_on_dashboard = username if active else None
        if active and username:
            self.load_user_dashboard_data(username)
            self.setVisible(True)
            if self.dashboard_music_manager and self.dashboard_music_manager.is_playing and not self.music_progress_poll_timer.isActive():
                self.music_progress_poll_timer.start()
        else:
            self.setVisible(False)
            if self.weather_update_timer.isActive(): self.weather_update_timer.stop()
            if self.music_progress_poll_timer.isActive(): self.music_progress_poll_timer.stop()
            if self.dashboard_music_manager: self.dashboard_music_manager.stop_playback()
            if hasattr(self, 'dashboard_music_player_widget'): self.dashboard_music_player_widget.reset_player_ui()
            self.current_user_profile_data = None
            for w in [self.welcome_user_label, self.weather_display_widget, self.dashboard_music_player_widget, self.btn_logout, self.btn_delete_account]:
                w.setVisible(False)
            if not self.is_panel_expanded:
                self.toggle_panel_visibility()

    def stop_page_activities(self):
        self.set_active(False, None)
        print("UserDashboard: فعالیت‌های داشبورد کاربر متوقف شد.")
