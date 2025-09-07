# ui/screens/guest_screen.py
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QSpacerItem, QSizePolicy
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont
from config import UI_OPACITY, GUEST_MUSIC_FOLDER, WINDOW_HEIGHT, UI_SIDE_PANEL_WIDTH
from core.music_manager import MusicManager
from ui.widgets.music_player_widget import MusicPlayerWidget


class GuestScreen(QWidget):
    """ صفحه حالت مهمان با قابلیت پخش موسیقی. """
    back_to_main_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.music_manager = MusicManager()
        self._init_ui()

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.setStyleSheet("background-color: transparent;")

        self.content_panel = QWidget(self)
        panel_width = int(UI_SIDE_PANEL_WIDTH * 1.3)
        panel_height = int(WINDOW_HEIGHT * 0.7)
        panel_x = 40
        panel_y = (WINDOW_HEIGHT - panel_height) // 2
        self.content_panel.setGeometry(panel_x, panel_y, panel_width, panel_height)
        self.content_panel.setStyleSheet(
            f"background-color: rgba(30, 30, 40, {UI_OPACITY * 0.8 * 255});"
            "border-radius: 20px;"
        )

        panel_layout = QVBoxLayout(self.content_panel)
        panel_layout.setContentsMargins(20, 20, 20, 20)
        panel_layout.setSpacing(15)
        panel_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title_label = QLabel("حالت مهمان - موسیقی", self.content_panel)
        title_font = QFont("Arial", 18, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet(f"color: white; background-color: transparent; padding-bottom: 10px;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        panel_layout.addWidget(title_label)

        self.music_player_widget = MusicPlayerWidget(self.content_panel)
        panel_layout.addWidget(self.music_player_widget)

        self.music_player_widget.play_pause_clicked.connect(self._toggle_play_pause)
        self.music_player_widget.next_clicked.connect(self._play_next_song)
        self.music_player_widget.previous_clicked.connect(self._play_previous_song)

        panel_layout.addStretch(1)

        self.btn_back = QPushButton("بازگشت به صفحه اصلی", self.content_panel)
        btn_back_font = QFont("Arial", 13, QFont.Weight.Bold)
        self.btn_back.setFont(btn_back_font)
        self.btn_back.setMinimumHeight(45)
        self.btn_back.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba(100, 100, 120, {UI_OPACITY * 200}); 
                color: white; border-radius: 10px;
            }}
            QPushButton:hover {{ background-color: rgba(120, 120, 140, {UI_OPACITY * 220}); }}
        """)
        self.btn_back.clicked.connect(self._emit_back_request)
        panel_layout.addWidget(self.btn_back)

    def _emit_back_request(self):
        self.music_manager.stop_playback()
        self.back_to_main_requested.emit()

    def load_and_prepare_music(self):
        if self.music_manager.load_music_from_folder(GUEST_MUSIC_FOLDER):
            if self.music_manager.music_files:
                self.music_manager.current_song_index = 0
                self._update_player_ui_for_current_song()
            else:
                self.music_player_widget.update_song_info("آهنگی یافت نشد", "پوشه مهمان")
        else:
            self.music_player_widget.update_song_info("خطا در بارگذاری", "موسیقی مهمان")

    def _update_player_ui_for_current_song(self):
        title, artist, cover = self.music_manager.get_current_song_metadata_tuple()
        self.music_player_widget.update_song_info(title, artist, cover)
        self.music_player_widget.set_playing_state(self.music_manager.is_playing)

    def _toggle_play_pause(self):
        if not self.music_manager.music_files: return
        self.music_manager.toggle_play_pause()
        self._update_player_ui_for_current_song()

    def _play_next_song(self):
        if self.music_manager.play_next():
            self._update_player_ui_for_current_song()

    def _play_previous_song(self):
        if self.music_manager.play_previous():
            self._update_player_ui_for_current_song()

    def set_active(self, active):
        if active:
            self.load_and_prepare_music()
            self.setVisible(True)
        else:
            # فقط اگر music_manager مقداردهی اولیه شده باشد
            if hasattr(self, 'music_manager') and self.music_manager:
                self.music_manager.stop_playback()
            if hasattr(self, 'music_player_widget'):
                self.music_player_widget.reset_player_ui()
            self.setVisible(False)
