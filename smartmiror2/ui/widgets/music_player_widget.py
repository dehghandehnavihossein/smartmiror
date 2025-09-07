# ui/widgets/music_player_widget.py
from PyQt6.QtWidgets import (QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
                             QSizePolicy, QSlider, QFrame)
from PyQt6.QtGui import QPixmap, QFont, QColor, QPalette
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from config import DEFAULT_COVER_IMAGE, UI_OPACITY


class MusicPlayerWidget(QWidget):
    """ ویجتی برای نمایش و کنترل پخش موسیقی. """
    play_pause_clicked = pyqtSignal()
    next_clicked = pyqtSignal()
    previous_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(12, 12, 12, 12)
        self.main_layout.setSpacing(8)

        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(50, 50, 60, int(UI_OPACITY * 200)))
        self.setPalette(palette)
        self.setStyleSheet("border-radius: 18px;")

        info_layout = QHBoxLayout()
        info_layout.setSpacing(10)

        self.cover_label = QLabel(self)
        self.cover_label.setFixedSize(70, 70)
        default_pixmap = QPixmap(DEFAULT_COVER_IMAGE)
        self.cover_label.setPixmap(default_pixmap.scaled(
            self.cover_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.cover_label.setStyleSheet("border-radius: 8px; background-color: transparent;")
        info_layout.addWidget(self.cover_label)

        song_details_layout = QVBoxLayout()
        song_details_layout.setSpacing(1)
        self.title_label = QLabel("بدون آهنگ", self)
        self.title_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        self.title_label.setStyleSheet("color: white; background-color: transparent;")

        self.artist_label = QLabel("هنرمند ناشناس", self)
        self.artist_label.setFont(QFont("Arial", 9))
        self.artist_label.setStyleSheet("color: lightgray; background-color: transparent;")

        song_details_layout.addWidget(self.title_label)
        song_details_layout.addWidget(self.artist_label)
        song_details_layout.addStretch()
        info_layout.addLayout(song_details_layout)
        info_layout.addStretch()

        self.main_layout.addLayout(info_layout)

        self.progress_slider = QSlider(Qt.Orientation.Horizontal, self)
        self.progress_slider.setRange(0, 1000)
        self.progress_slider.setValue(0)
        self.progress_slider.setStyleSheet("""
            QSlider::groove:horizontal { border: 1px solid #5A5A5A; height: 4px; background: #3A3A3A; margin: 1px 0; border-radius: 2px; }
            QSlider::handle:horizontal { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #C1C1C1, stop:1 #A1A1A1); border: 1px solid #5c5c5c; width: 10px; height: 10px; margin: -3px 0; border-radius: 5px; }
            QSlider::sub-page:horizontal { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #5DADE2, stop:1 #2E86C1); border: 1px solid #5A5A5A; height: 4px; border-radius: 2px; }
        """)
        self.progress_slider.setVisible(False)
        self.main_layout.addWidget(self.progress_slider)

        time_layout = QHBoxLayout()
        self.current_time_label = QLabel("00:00", self)
        self.total_time_label = QLabel("00:00", self)
        self.current_time_label.setStyleSheet("color: lightgray; font-size: 8px; background-color: transparent;")
        self.total_time_label.setStyleSheet("color: lightgray; font-size: 8px; background-color: transparent;")
        time_layout.addWidget(self.current_time_label)
        time_layout.addStretch()
        time_layout.addWidget(self.total_time_label)
        for w in [self.current_time_label, self.total_time_label]: w.setVisible(False)

        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(12)

        self.btn_previous = QPushButton("⏮", self)
        self.btn_play_pause = QPushButton("▶️", self)
        self.btn_next = QPushButton("⏭", self)

        button_control_style = f"""
            QPushButton {{
                background-color: rgba(220, 220, 240, {UI_OPACITY * 0.2 * 255}); 
                color: white;
                font-size: 20px; 
                border: none;
                border-radius: 18px; 
                padding: 6px; 
                min-width: 40px; 
                max-width: 40px;
                min-height: 40px;
                max-height: 40px;
            }}
            QPushButton:hover {{ background-color: rgba(220, 220, 240, {UI_OPACITY * 0.35 * 255}); }}
            QPushButton:pressed {{ background-color: rgba(200, 200, 220, {UI_OPACITY * 0.15 * 255}); }}
        """
        for btn in [self.btn_previous, self.btn_play_pause, self.btn_next]:
            btn.setStyleSheet(button_control_style)

        controls_layout.addStretch(1)
        controls_layout.addWidget(self.btn_previous)
        controls_layout.addWidget(self.btn_play_pause)
        controls_layout.addWidget(self.btn_next)
        controls_layout.addStretch(1)
        self.main_layout.addLayout(controls_layout)

        self.btn_play_pause.clicked.connect(self.play_pause_clicked.emit)
        self.btn_next.clicked.connect(self.next_clicked.emit)
        self.btn_previous.clicked.connect(self.previous_clicked.emit)

        self.interactive_buttons = {  # برای استفاده احتمالی با ژست در آینده
            "music_prev": self.btn_previous,
            "music_play_pause": self.btn_play_pause,
            "music_next": self.btn_next
        }

    def update_song_info(self, title, artist, cover_pixmap=None):
        self.title_label.setText(title if title else "عنوان نامشخص")
        self.artist_label.setText(artist if artist else "هنرمند ناشناس")
        if cover_pixmap and not cover_pixmap.isNull():
            self.cover_label.setPixmap(cover_pixmap.scaled(
                self.cover_label.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        else:
            default_pixmap = QPixmap(DEFAULT_COVER_IMAGE)
            self.cover_label.setPixmap(default_pixmap.scaled(
                self.cover_label.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))

    def set_playing_state(self, is_playing):
        self.btn_play_pause.setText("⏸" if is_playing else "▶️")

    def update_progress(self, current_time_ms, total_time_ms):
        pass  # فعلا غیرفعال

    def reset_player_ui(self):
        self.update_song_info("بدون آهنگ", " ", QPixmap(DEFAULT_COVER_IMAGE))
        self.set_playing_state(False)
