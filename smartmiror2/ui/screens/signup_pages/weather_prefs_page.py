# ui/screens/signup_pages/weather_prefs_page.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QCheckBox, QSpacerItem, QSizePolicy, QComboBox)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt, pyqtSignal
from config import DEFAULT_CITY  # برای نمایش شهر پیش‌فرض


class WeatherPrefsPage(QWidget):
    """
    صفحه‌ای برای تنظیمات مربوط به نمایش اطلاعات هواشناسی در فرآیند ثبت نام.
    """

    # سیگنالی برای اعلام تنظیمات تایید شده (اختیاری، چون get_data هم داریم)
    # weather_prefs_changed_signal = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_receive_weather_pref = False  # پیش‌فرض: عدم تمایل
        self.current_selected_city = DEFAULT_CITY
        self._init_ui()

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(20)
        self.setStyleSheet("background-color: transparent;")

        title_label = QLabel("مرحله ۳: تنظیمات آب و هوا", self)
        title_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: white; padding-bottom: 10px;")
        self.main_layout.addWidget(title_label)

        instruction_label = QLabel(
            "آیا مایل به مشاهده اطلاعات آب و هوای شهر خود در صفحه اصلی هستید؟",
            self
        )
        instruction_label.setFont(QFont("Arial", 12))
        instruction_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        instruction_label.setStyleSheet("color: #e0e0e0; padding-bottom: 5px; line-height:150%;")
        instruction_label.setWordWrap(True)
        self.main_layout.addWidget(instruction_label)

        self.chk_show_weather = QCheckBox("بله، اطلاعات آب و هوا نمایش داده شود.", self)
        self.chk_show_weather.setFont(QFont("Arial", 13, QFont.Weight.Bold))  # فونت خواناتر
        self.chk_show_weather.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.chk_show_weather.setStyleSheet("""
            QCheckBox {
                color: white;
                spacing: 10px; /* فاصله بین چک باکس و متن */
                padding: 5px;
            }
            QCheckBox::indicator {
                width: 22px; /* اندازه بزرگتر برای لمس */
                height: 22px;
            }
            /* می‌توان از تصاویر سفارشی برای indicator استفاده کرد اگر لازم باشد */
        """)
        self.chk_show_weather.toggled.connect(self._on_show_weather_toggled)
        self.main_layout.addWidget(self.chk_show_weather, alignment=Qt.AlignmentFlag.AlignRight)

        self.city_info_label = QLabel(f"اطلاعات برای شهر <b>{DEFAULT_CITY}</b> نمایش داده خواهد شد.", self)
        self.city_info_label.setFont(QFont("Arial", 11))
        self.city_info_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.city_info_label.setStyleSheet("color: #cccccc; margin-top: 8px; margin-right: 25px;")  # کمی تورفتگی
        self.city_info_label.setVisible(False)  # در ابتدا مخفی
        self.main_layout.addWidget(self.city_info_label, alignment=Qt.AlignmentFlag.AlignRight)

        # بخش انتخاب شهر
        # self.city_selection_label = QLabel("انتخاب شهر (اختیاری):", self)
        # self.city_combobox = QComboBox(self)
        # self.city_combobox.addItems([DEFAULT_CITY, "Tehran,IR", "Shiraz,IR", "Isfahan,IR", "Tabriz,IR"])
        # self.city_combobox.setCurrentText(DEFAULT_CITY)
        # self.city_combobox.setFont(QFont("Arial", 12))
        # self.city_combobox.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        # for widget in [self.city_selection_label, self.city_combobox]:
        #     widget.setVisible(False) # در ابتدا مخفی
        #     self.main_layout.addWidget(widget, alignment=Qt.AlignmentFlag.AlignRight)

        self.main_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

    def _on_show_weather_toggled(self, checked):
        self.current_receive_weather_pref = checked
        self.city_info_label.setVisible(checked)
        # if self.city_combobox: self.city_combobox.setVisible(checked)
        # if self.city_selection_label: self.city_selection_label.setVisible(checked)

        if checked:
            print(f"WeatherPrefsPage: نمایش اطلاعات هواشناسی برای شهر {self.current_selected_city} فعال شد.")
        else:
            print("WeatherPrefsPage: نمایش اطلاعات هواشناسی غیرفعال شد.")
        # self.weather_prefs_changed_signal.emit(self.get_data())

    def activate_page(self, existing_data=None):
        """ فراخوانی می‌شود وقتی این صفحه در SignupFlowWidget فعال می‌شود. """
        print("WeatherPrefsPage: صفحه فعال شد.")
        if existing_data:
            self.current_receive_weather_pref = existing_data.get("receive_weather", False)
            # شهر فعلا از DEFAULT_CITY خوانده می‌شود و قابل تغییر توسط کاربر نیست
            self.current_selected_city = existing_data.get("weather_city", DEFAULT_CITY)
            if not self.current_selected_city:  # اگر None بود، پیش‌فرض را بگذار
                self.current_selected_city = DEFAULT_CITY
        else:
            self.current_receive_weather_pref = False  # پیش‌فرض اولیه
            self.current_selected_city = DEFAULT_CITY

        self.chk_show_weather.setChecked(self.current_receive_weather_pref)
        self.city_info_label.setText(f"اطلاعات برای شهر <b>{self.current_selected_city}</b> نمایش داده خواهد شد.")
        # نمایش یا عدم نمایش city_info_label و combobox بر اساس وضعیت چک‌باکس
        self._on_show_weather_toggled(self.current_receive_weather_pref)

    def get_data(self):
        """ داده‌های این صفحه را برمی‌گرداند. """
        # if self.city_combobox and self.current_receive_weather_pref:
        #     self.current_selected_city = self.city_combobox.currentText()

        return {
            "receive_weather": self.current_receive_weather_pref,
            "weather_city": self.current_selected_city if self.current_receive_weather_pref else None
        }

    def is_page_complete(self):
        """ این صفحه همیشه کامل در نظر گرفته می‌شود چون انتخاب اختیاری است. """
        return True

    def stop_page_activities(self):
        print("WeatherPrefsPage: فعالیت‌های صفحه تنظیمات هواشناسی متوقف شد.")

    # get_interactive_buttons_for_gestures فعلا لازم نیست
