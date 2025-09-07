# ui/screens/signup_flow_widget.py
import cv2
import os
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QStackedWidget, QLabel, QFrame, QMessageBox)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont

from config import (UI_OPACITY, UI_SIDE_PANEL_WIDTH, WINDOW_HEIGHT,
                    FACE_DB_PATH, DEFAULT_CITY, USER_MUSIC_LIBRARY_FOLDER)

from .signup_pages.photo_capture_page import PhotoCapturePage
from .signup_pages.username_page import UsernamePage
from .signup_pages.weather_prefs_page import WeatherPrefsPage
from .signup_pages.music_prefs_page import MusicPrefsPage


class SignupFlowWidget(QWidget):
    signup_completed_signal = pyqtSignal(str)
    signup_cancelled_signal = pyqtSignal()

    PAGE_PHOTO_CAPTURE = 0
    PAGE_USERNAME = 1
    PAGE_WEATHER = 2
    PAGE_MUSIC = 3

    def __init__(self, face_handler_ref, profile_manager_ref, get_current_camera_frame_callback, parent=None):
        super().__init__(parent)
        self.face_handler = face_handler_ref
        self.profile_manager = profile_manager_ref
        self.get_current_camera_frame_callback = get_current_camera_frame_callback
        self.current_signup_data = {}
        self.is_active_flow = False
        self._init_ui()

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.setStyleSheet("background-color: transparent;")

        self.content_panel = QFrame(self)
        panel_target_width = int(UI_SIDE_PANEL_WIDTH * 1.7)
        panel_target_height = int(WINDOW_HEIGHT * 0.9)
        self.content_panel.setStyleSheet(f"""
            QFrame {{ background-color: rgba(40, 45, 60, {UI_OPACITY * 0.92 * 255}); border-radius: 25px; border: 1px solid rgba(100, 110, 130, {UI_OPACITY * 0.5 * 255}); }}
        """)
        panel_layout = QVBoxLayout(self.content_panel)
        panel_layout.setContentsMargins(25, 25, 25, 25);
        panel_layout.setSpacing(18)
        title_label = QLabel("ثبت نام کاربر جدید", self.content_panel)
        title_label.setFont(QFont("Arial", 18, QFont.Weight.Bold));
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet(
            "color: white; background-color: transparent; padding-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,0.1);")
        panel_layout.addWidget(title_label)
        self.stacked_pages = QStackedWidget(self.content_panel)
        panel_layout.addWidget(self.stacked_pages, 1)

        self.photo_capture_page = PhotoCapturePage(self.get_current_camera_frame_callback, self.stacked_pages)
        self.photo_capture_page.photos_ready_signal.connect(self._collect_photo_data)
        self.stacked_pages.addWidget(self.photo_capture_page)

        self.username_page = UsernamePage(self.profile_manager, self.stacked_pages)
        # اتصال سیگنال جدید از UsernamePage به تابع به‌روزرسانی دکمه‌ها
        self.username_page.username_validation_status_changed.connect(self.update_navigation_buttons_visibility)
        self.stacked_pages.addWidget(self.username_page)

        self.weather_prefs_page = WeatherPrefsPage(self.stacked_pages)
        self.stacked_pages.addWidget(self.weather_prefs_page)

        self.music_prefs_page = MusicPrefsPage(self.stacked_pages)
        self.stacked_pages.addWidget(self.music_prefs_page)

        nav_buttons_layout = QHBoxLayout();
        nav_buttons_layout.setSpacing(12)
        self.btn_cancel = QPushButton("لغو ثبت نام", self.content_panel)
        self.btn_previous = QPushButton("مرحله قبلی", self.content_panel)
        self.btn_next = QPushButton("مرحله بعدی", self.content_panel)
        self.btn_finish = QPushButton("تکمیل و ذخیره", self.content_panel)
        nav_button_style = f"""
            QPushButton {{ background-color: rgba(80, 80, 100, {UI_OPACITY * 220}); color: white; font-size: 14px; font-weight: bold; border-radius: 10px; padding: 10px 18px; border: 1px solid rgba(150,150,170, {UI_OPACITY * 100}); min-height: 40px;}}
            QPushButton:hover {{ background-color: rgba(100, 100, 120, {UI_OPACITY * 230}); }}
            QPushButton:disabled {{ background-color: rgba(70,70,90,0.7); color: #999; }}
        """
        for btn in [self.btn_cancel, self.btn_previous, self.btn_next, self.btn_finish]:
            btn.setStyleSheet(nav_button_style)
        nav_buttons_layout.addWidget(self.btn_cancel);
        nav_buttons_layout.addStretch(1)
        nav_buttons_layout.addWidget(self.btn_previous);
        nav_buttons_layout.addWidget(self.btn_next)
        nav_buttons_layout.addWidget(self.btn_finish)
        panel_layout.addLayout(nav_buttons_layout)

        self.btn_next.clicked.connect(self.go_to_next_page)
        self.btn_previous.clicked.connect(self.go_to_previous_page)
        self.btn_cancel.clicked.connect(self._trigger_cancel_signup)
        self.btn_finish.clicked.connect(self._trigger_finish_signup)
        self.main_layout.addWidget(self.content_panel)
        self.update_navigation_buttons_visibility()

    def start_flow(self):
        print("SignupFlowWidget: شروع جریان ثبت نام...")
        self.is_active_flow = True
        self.current_signup_data = {
            "username": None, "is_username_valid_and_unique": False,
            "face_images_rgb": [],
            "weather_city": DEFAULT_CITY, "receive_weather": False,
            "ask_music_preference": True, "music_preferences": []
        }
        self.stacked_pages.setCurrentIndex(self.PAGE_PHOTO_CAPTURE)
        self._activate_current_page()
        # update_navigation_buttons_visibility() در انتهای _activate_current_page از طریق سیگنال username_page فراخوانی می‌شود
        # اما برای اطمینان، یکبار هم اینجا فراخوانی می‌کنیم
        self.update_navigation_buttons_visibility()
        self.setVisible(True)

    def _activate_current_page(self):
        current_widget = self.stacked_pages.currentWidget()
        if hasattr(current_widget, 'activate_page'):
            current_widget.activate_page(self.current_signup_data)
        # پس از فعال کردن صفحه، وضعیت دکمه‌ها را به‌روز کن
        # این کار به خصوص برای اولین صفحه و صفحاتی که سیگنال مستقیم نمی‌فرستند مفید است
        self.update_navigation_buttons_visibility()

    def _collect_photo_data(self, images_rgb_list):
        print(f"SignupFlowWidget: {len(images_rgb_list)} عکس از PhotoCapturePage دریافت شد.")
        self.current_signup_data["face_images_rgb"] = images_rgb_list
        self.update_navigation_buttons_visibility()

    def _collect_data_from_current_page(self):
        current_widget = self.stacked_pages.currentWidget()
        if hasattr(current_widget, 'get_data'):
            page_data = current_widget.get_data()
            if page_data:
                self.current_signup_data.update(page_data)
                print(
                    f"SignupFlowWidget: داده‌های صفحه {self.stacked_pages.currentIndex()} جمع‌آوری شد: {list(page_data.keys())}")
                return True  # نشان‌دهنده موفقیت در جمع‌آوری داده
            else:
                print(f"SignupFlowWidget: صفحه {self.stacked_pages.currentIndex()} داده‌ای برای جمع‌آوری نداشت.")
        return False  # اگر داده‌ای جمع‌آوری نشد یا متد get_data وجود نداشت

    def go_to_next_page(self):
        current_widget = self.stacked_pages.currentWidget()
        if hasattr(current_widget, 'is_page_complete') and not current_widget.is_page_complete():
            QMessageBox.warning(self, "مرحله ناقص", "لطفاً این مرحله را به طور کامل انجام دهید تا بتوانید ادامه دهید.")
            return

        self._collect_data_from_current_page()

        current_index = self.stacked_pages.currentIndex()
        if current_index < self.stacked_pages.count() - 1:
            self.stacked_pages.setCurrentIndex(current_index + 1)
            self._activate_current_page()
            # update_navigation_buttons_visibility() در _activate_current_page فراخوانی می‌شود
        else:
            self._trigger_finish_signup()

    def go_to_previous_page(self):
        current_index = self.stacked_pages.currentIndex()
        if current_index > 0:
            current_widget = self.stacked_pages.currentWidget()
            if hasattr(current_widget, 'stop_page_activities'):  # فعالیت صفحه فعلی را متوقف کن
                current_widget.stop_page_activities()
            # داده‌های صفحه فعلی را قبل از بازگشت ذخیره کن
            self._collect_data_from_current_page()

            self.stacked_pages.setCurrentIndex(current_index - 1)
            self._activate_current_page()
            # update_navigation_buttons_visibility() در _activate_current_page فراخوانی می‌شود

    def update_navigation_buttons_visibility(self, status=None):  # پارامتر status برای سیگنال‌ها
        # اگر status از سیگنال آمده، از آن استفاده کن، وگرنه از is_page_complete صفحه فعلی
        current_widget = self.stacked_pages.currentWidget()
        can_proceed = False
        if status is not None and isinstance(current_widget, UsernamePage):  # اگر سیگنال از UsernamePage بود
            can_proceed = status
        elif hasattr(current_widget, 'is_page_complete'):
            can_proceed = current_widget.is_page_complete()
        elif isinstance(current_widget, QLabel):  # Placeholder
            can_proceed = True

        current_index = self.stacked_pages.currentIndex()
        self.btn_previous.setEnabled(current_index > 0)
        is_last_page = (current_index == self.stacked_pages.count() - 1)
        self.btn_next.setVisible(not is_last_page)
        self.btn_finish.setVisible(is_last_page)
        self.btn_next.setEnabled(can_proceed and not is_last_page)
        self.btn_finish.setEnabled(can_proceed and is_last_page)
        print(
            f"SignupFlowWidget: دکمه‌های ناوبری به‌روز شدند. can_proceed: {can_proceed}, is_last_page: {is_last_page}")

    def _trigger_finish_signup(self):
        print("SignupFlowWidget: دکمه 'پایان و ذخیره' کلیک شد.")
        # اطمینان از جمع‌آوری داده‌های صفحه آخر
        if not self._collect_data_from_current_page():
            if hasattr(self.stacked_pages.currentWidget(), 'is_page_complete') and \
                    not self.stacked_pages.currentWidget().is_page_complete():
                QMessageBox.warning(self, "مرحله ناقص", "لطفاً اطلاعات این مرحله را تکمیل کنید.")
                return

        username = self.current_signup_data.get("username")
        is_username_ok = self.current_signup_data.get("is_username_valid_and_unique", False)
        face_images = self.current_signup_data.get("face_images_rgb", [])

        if not (username and is_username_ok):
            QMessageBox.critical(self, "خطای ثبت نام", "نام کاربری معتبر نیست یا انتخاب نشده است.");
            return
        if len(face_images) < 3:
            QMessageBox.critical(self, "خطای ثبت نام", "عکس‌های چهره کامل نیستند (باید ۳ عکس باشد).");
            return

        user_face_folder = os.path.join(FACE_DB_PATH, username)
        try:
            os.makedirs(user_face_folder, exist_ok=True)
        except OSError as e:
            QMessageBox.critical(self, "خطا", f"ایجاد پوشه کاربر ناموفق بود: {e}"); return

        saved_face_filenames = []
        for i, img_rgb in enumerate(face_images):
            try:
                img_bgr_to_save = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
                filename = f"face_{i + 1}.png";
                filepath = os.path.join(user_face_folder, filename)
                if not cv2.imwrite(filepath, img_bgr_to_save): raise IOError(f"ذخیره {filepath} ناموفق بود.")
                saved_face_filenames.append(filename)
            except Exception as e:
                QMessageBox.critical(self, "خطا", f"ذخیره عکس {i + 1} ناموفق بود: {e}"); return

        profile_created = self.profile_manager.create_new_profile(
            username=username,
            weather_city=self.current_signup_data.get("weather_city"),
            receive_weather=self.current_signup_data.get("receive_weather", False),
            ask_music=self.current_signup_data.get("ask_music_preference", True),
            music_preferences=self.current_signup_data.get("music_preferences", []),
            face_image_filenames=saved_face_filenames
        )

        if profile_created:
            self.face_handler.load_known_faces()
            QMessageBox.information(self, "موفقیت", f"ثبت نام کاربر '{username}' انجام شد.")
            self.is_active_flow = False;
            self.setVisible(False)
            self.signup_completed_signal.emit(username)
        else:
            QMessageBox.critical(self, "خطا", f"ایجاد پروفایل برای '{username}' ناموفق بود.")

    def _trigger_cancel_signup(self):
        print("SignupFlowWidget: ثبت نام لغو شد.")
        current_widget = self.stacked_pages.currentWidget()
        if hasattr(current_widget, 'stop_page_activities'): current_widget.stop_page_activities()
        self.is_active_flow = False;
        self.setVisible(False)
        self.signup_cancelled_signal.emit()

    def set_active(self, active):
        self.is_active_flow = active
        self.setVisible(active)
        if active:
            self.start_flow()
        else:
            for i in range(self.stacked_pages.count()):
                page_widget = self.stacked_pages.widget(i)
                if hasattr(page_widget, 'stop_page_activities'): page_widget.stop_page_activities()
