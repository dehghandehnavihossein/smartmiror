# ui/screens/signup_pages/music_prefs_page.py
import os
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QListWidget, QListWidgetItem, QCheckBox,
                             QSpacerItem, QSizePolicy, QScrollArea)
from PyQt6.QtGui import QFont, QPixmap  # QPixmap برای آیکون احتمالی
from PyQt6.QtCore import Qt, pyqtSignal
from config import USER_MUSIC_LIBRARY_FOLDER, DEFAULT_COVER_IMAGE  # مسیر پوشه موسیقی کاربر و کاور پیش‌فرض
from core.music_manager import MusicManager  # برای خواندن متادیتا اگر لازم باشد (فعلا فقط نام فایل)


class MusicPrefsPage(QWidget):
    """
    صفحه‌ای برای انتخاب آهنگ‌های مورد علاقه کاربر در فرآیند ثبت نام.
    """

    # music_prefs_changed_signal = pyqtSignal(dict) # اختیاری

    def __init__(self, parent=None):
        super().__init__(parent)
        # self.music_manager_instance = MusicManager() # یک نمونه برای خواندن متادیتا اگر لازم باشد
        # فعلا فقط نام فایل‌ها را می‌خوانیم
        self.current_ask_music_pref = True  # پیش‌فرض: کاربر مایل به شنیدن موسیقی است
        self.current_selected_song_filepaths = []  # لیست مسیر کامل فایل آهنگ‌های انتخاب شده
        self._init_ui()
        # بارگذاری آهنگ‌ها در activate_page انجام می‌شود تا همیشه به‌روز باشد

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(15)
        self.setStyleSheet("background-color: transparent;")

        title_label = QLabel("مرحله ۴: انتخاب موسیقی دلخواه", self)
        title_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: white; padding-bottom: 10px;")
        self.main_layout.addWidget(title_label)

        self.chk_listen_to_music = QCheckBox("آیا مایل به شنیدن موسیقی در صفحه شخصی خود هستید؟", self)
        self.chk_listen_to_music.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        self.chk_listen_to_music.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.chk_listen_to_music.setStyleSheet("""
            QCheckBox { color: white; spacing: 10px; padding: 5px; }
            QCheckBox::indicator { width: 22px; height: 22px; }
        """)
        self.chk_listen_to_music.setChecked(self.current_ask_music_pref)  # مقدار اولیه
        self.chk_listen_to_music.toggled.connect(self._on_listen_music_toggled)
        self.main_layout.addWidget(self.chk_listen_to_music, alignment=Qt.AlignmentFlag.AlignRight)

        self.instruction_music_label = QLabel(
            "آهنگ‌های مورد علاقه خود را از لیست زیر انتخاب کنید (می‌توانید چند مورد را انتخاب کنید):", self
        )
        self.instruction_music_label.setFont(QFont("Arial", 11))
        self.instruction_music_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.instruction_music_label.setStyleSheet("color: #e0e0e0; padding-bottom: 5px;")
        self.instruction_music_label.setWordWrap(True)
        self.main_layout.addWidget(self.instruction_music_label)

        self.song_list_widget = QListWidget(self)
        self.song_list_widget.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.song_list_widget.setStyleSheet("""
            QListWidget {
                background-color: rgba(255, 255, 255, 0.15); /* پس‌زمینه کمی روشن‌تر */
                color: white;
                border: 1px solid rgba(200, 200, 200, 0.4);
                border-radius: 8px;
                font-size: 13px;
                padding: 8px; /* پدینگ داخلی بیشتر */
            }
            QListWidget::item {
                padding: 6px 2px; /* پدینگ برای هر آیتم */
                border-bottom: 1px solid rgba(255,255,255,0.05); /* جداکننده ظریف */
            }
            QListWidget::item:last-child {
                border-bottom: none; /* حذف جداکننده برای آیتم آخر */
            }
            QListWidget::item:selected {
                background-color: rgba(52, 152, 219, 0.8); /* آبی روشن‌تر برای انتخاب */
                color: white;
                border-radius: 4px; /* گردی برای آیتم انتخاب شده */
            }
        """)
        self.song_list_widget.itemSelectionChanged.connect(self._on_song_selection_changed)
        self.main_layout.addWidget(self.song_list_widget)

        # نمایش یا عدم نمایش بخش انتخاب آهنگ بر اساس چک‌باکس
        self.instruction_music_label.setVisible(self.current_ask_music_pref)
        self.song_list_widget.setVisible(self.current_ask_music_pref)

        self.main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

    def _on_listen_music_toggled(self, checked):
        self.current_ask_music_pref = checked
        self.instruction_music_label.setVisible(checked)
        self.song_list_widget.setVisible(checked)
        if not checked:
            self.current_selected_song_filepaths = []
            self.song_list_widget.clearSelection()
            print("MusicPrefsPage: کاربر تمایلی به انتخاب موسیقی ندارد.")
        else:
            print("MusicPrefsPage: کاربر می‌تواند موسیقی انتخاب کند.")
        # self.music_prefs_changed_signal.emit(self.get_data())

    def _load_available_songs_to_listwidget(self):
        self.song_list_widget.clear()
        self.current_selected_song_filepaths = []  # با بارگذاری مجدد، انتخاب‌ها ریست شوند

        if not os.path.exists(USER_MUSIC_LIBRARY_FOLDER) or not os.path.isdir(USER_MUSIC_LIBRARY_FOLDER):
            self.instruction_music_label.setText(
                f"خطا: پوشه کتابخانه موسیقی کاربر یافت نشد:\n{USER_MUSIC_LIBRARY_FOLDER}")
            self.song_list_widget.setVisible(False)
            self.chk_listen_to_music.setChecked(False)
            self.chk_listen_to_music.setEnabled(False)
            return

        supported_formats = ('.mp3', '.wav', '.ogg', '.flac', '.m4a')
        found_songs = False
        for filename in os.listdir(USER_MUSIC_LIBRARY_FOLDER):
            if filename.lower().endswith(supported_formats):
                filepath = os.path.join(USER_MUSIC_LIBRARY_FOLDER, filename)
                # نمایش نام فایل بدون پسوند به عنوان آیتم لیست
                display_name = os.path.splitext(filename)[0]

                list_item = QListWidgetItem(display_name, self.song_list_widget)
                list_item.setData(Qt.ItemDataRole.UserRole, filepath)  # مسیر کامل فایل را در داده آیتم ذخیره کن
                self.song_list_widget.addItem(list_item)
                found_songs = True

        if not found_songs:
            self.instruction_music_label.setText(
                f"هیچ فایل موسیقی در پوشه زیر یافت نشد:\n{USER_MUSIC_LIBRARY_FOLDER}\nمی‌توانید فایل‌های خود را در این مسیر قرار دهید.")
            self.song_list_widget.setVisible(False)
            # self.chk_listen_to_music.setChecked(False) # اگر آهنگی نیست، شاید بهتر باشد انتخاب را به کاربر واگذار کنیم
            # self.chk_listen_to_music.setEnabled(False) # اگر آهنگی نیست، این چک‌باکس را غیرفعال نکنیم
        else:
            self.chk_listen_to_music.setEnabled(True)

    def _on_song_selection_changed(self):
        self.current_selected_song_filepaths = []
        for item in self.song_list_widget.selectedItems():
            filepath = item.data(Qt.ItemDataRole.UserRole)
            if filepath:
                self.current_selected_song_filepaths.append(filepath)
        print(f"MusicPrefsPage: تعداد آهنگ‌های انتخاب شده: {len(self.current_selected_song_filepaths)}")
        # self.music_prefs_changed_signal.emit(self.get_data())

    def activate_page(self, existing_data=None):
        """ فراخوانی می‌شود وقتی این صفحه در SignupFlowWidget فعال می‌شود. """
        print("MusicPrefsPage: صفحه فعال شد.")
        self._load_available_songs_to_listwidget()  # بارگذاری/بازخوانی لیست آهنگ‌ها

        # بازیابی انتخاب‌های قبلی کاربر اگر وجود دارد
        if existing_data:
            self.current_ask_music_pref = existing_data.get("ask_music_preference", True)
            saved_paths = existing_data.get("music_preferences", [])
        else:
            self.current_ask_music_pref = True  # پیش‌فرض
            saved_paths = []

        self.chk_listen_to_music.setChecked(self.current_ask_music_pref)
        self._on_listen_music_toggled(self.current_ask_music_pref)  # برای بروزرسانی visibility

        # اگر کاربر قبلا آهنگ‌هایی انتخاب کرده بود، آن‌ها را در لیست انتخاب کن
        if self.current_ask_music_pref:
            self.song_list_widget.clearSelection()
            self.current_selected_song_filepaths = []  # ریست کردن قبل از بازیابی
            for i in range(self.song_list_widget.count()):
                item = self.song_list_widget.item(i)
                filepath_in_list = item.data(Qt.ItemDataRole.UserRole)
                if filepath_in_list in saved_paths:
                    item.setSelected(True)
                    # self.current_selected_song_filepaths.append(filepath_in_list) # در _on_song_selection_changed انجام می‌شود

    def get_data(self):
        """ داده‌های این صفحه را برمی‌گرداند. """
        return {
            "ask_music_preference": self.current_ask_music_pref,
            "music_preferences": self.current_selected_song_filepaths if self.current_ask_music_pref else []
        }

    def is_page_complete(self):
        """
        این صفحه همیشه کامل در نظر گرفته می‌شود.
        اگر کاربر مایل به موسیقی باشد، انتخاب آهنگ اختیاری است.
        """
        # اگر بخواهیم در صورت تمایل به موسیقی، حداقل یک انتخاب را اجباری کنیم:
        # if self.current_ask_music_pref and not self.current_selected_song_filepaths:
        #     QMessageBox.warning(self, "انتخاب ناقص", "لطفاً حداقل یک آهنگ را انتخاب کنید یا گزینه 'عدم تمایل به موسیقی' را بزنید.")
        #     return False
        return True

    def stop_page_activities(self):
        print("MusicPrefsPage: فعالیت‌های صفحه انتخاب موسیقی متوقف شد.")

    # get_interactive_buttons_for_gestures فعلا لازم نیست
