# ui/screens/signup_pages/photo_capture_page.py
import cv2
import os
import numpy as np
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QSpacerItem, QSizePolicy, QGridLayout, QMessageBox)
from PyQt6.QtGui import QPixmap, QImage, QFont, QColor
from PyQt6.QtCore import Qt, pyqtSignal, QTimer


# از config فعلا چیزی لازم نیست، مگر اینکه مسیر ذخیره موقت عکس‌ها را بخواهیم
# from config import DATA_DIR

# TEMP_CAPTURE_DIR = os.path.join(DATA_DIR, "temp_captures") # در صورت نیاز
# os.makedirs(TEMP_CAPTURE_DIR, exist_ok=True)

class PhotoCapturePage(QWidget):
    """
    صفحه‌ای برای گرفتن سه عکس از چهره کاربر در طول فرآیند ثبت نام.
    این صفحه از MainWindow یک callback برای دریافت فریم فعلی دوربین می‌گیرد.
    """
    photos_ready_signal = pyqtSignal(list)  # لیستی از تصاویر numpy RGB
    capture_error_signal = pyqtSignal(str)  # پیام خطا

    CAPTURE_STATE_IDLE = "idle"
    CAPTURE_STATE_FRONT = "front"
    CAPTURE_STATE_LEFT_PROFILE = "left_profile"
    CAPTURE_STATE_RIGHT_PROFILE = "right_profile"
    CAPTURE_STATE_REVIEW = "review"

    def __init__(self, get_current_camera_frame_callback, parent=None):
        super().__init__(parent)
        self.get_current_frame_callback = get_current_camera_frame_callback

        self.captured_images_rgb = []  # لیست تصاویر numpy RGB گرفته شده
        self.thumbnail_labels = []  # لیست QLabelها برای نمایش تصاویر کوچک

        self.current_capture_step = self.CAPTURE_STATE_IDLE
        self.countdown_timer = QTimer(self)
        self.countdown_timer.timeout.connect(self._trigger_photo_capture)
        self.countdown_value = 3  # شمارش معکوس 3 ثانیه

        self._init_ui()
        self.update_ui_for_step()

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)  # حاشیه بیشتر
        self.main_layout.setSpacing(15)  # فاصله بیشتر
        self.setStyleSheet("background-color: transparent;")

        self.title_label = QLabel("مرحله ۱: گرفتن عکس چهره", self)
        self.title_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("color: white; padding-bottom: 10px;")
        self.main_layout.addWidget(self.title_label)

        self.instruction_label = QLabel("", self)  # متن در update_ui_for_step ست می‌شود
        self.instruction_label.setFont(QFont("Arial", 12))
        self.instruction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # مرکز چین
        self.instruction_label.setStyleSheet("color: #e0e0e0; padding: 5px; min-height: 60px;")  # ارتفاع حداقلی
        self.instruction_label.setWordWrap(True)
        self.main_layout.addWidget(self.instruction_label)

        self.countdown_display_label = QLabel("", self)
        self.countdown_display_label.setFont(QFont("Arial", 72, QFont.Weight.Bold))  # فونت بسیار بزرگ
        self.countdown_display_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.countdown_display_label.setStyleSheet("color: #3498DB; qproperty-alignment: AlignCenter;")
        self.main_layout.addWidget(self.countdown_display_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # چیدمان برای نمایش تصاویر کوچک در یک ردیف
        thumbnails_container = QWidget(self)
        thumbnails_layout = QHBoxLayout(thumbnails_container)
        thumbnails_layout.setContentsMargins(0, 0, 0, 0)
        thumbnails_layout.setSpacing(10)

        thumb_size = 100  # اندازه هر تصویر کوچک
        for i in range(3):
            thumb_label = QLabel(self)
            thumb_label.setFixedSize(thumb_size, thumb_size)
            thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            thumb_label.setStyleSheet(
                f"background-color: rgba(0,0,0,0.4); border: 2px solid #555; "
                f"border-radius: 8px; color:white; font-size: 10px;"
            )
            thumb_label.setText(f"عکس {i + 1}\nآماده نیست")
            thumbnails_layout.addWidget(thumb_label)
            self.thumbnail_labels.append(thumb_label)
        self.main_layout.addWidget(thumbnails_container, alignment=Qt.AlignmentFlag.AlignCenter)

        self.main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(15)
        self.btn_start_capture = QPushButton("شروع عکس‌برداری", self)
        self.btn_retake_all = QPushButton("گرفتن مجدد همه", self)

        page_button_style = """
            QPushButton {
                background-color: rgba(80, 100, 130, 0.85); color: white;
                font-size: 14px; font-weight: bold; border-radius: 10px; 
                padding: 10px 15px;
                border: 1px solid rgba(150,170,200, 0.6);
            }
            QPushButton:hover {background-color: rgba(100, 120, 150, 0.9);}
            QPushButton:disabled {background-color: rgba(70,70,90,0.7); color: #aaa;}
        """
        for btn in [self.btn_start_capture, self.btn_retake_all]:
            btn.setStyleSheet(page_button_style)
            btn.setFixedHeight(45)

        buttons_layout.addStretch()
        buttons_layout.addWidget(self.btn_start_capture)
        buttons_layout.addWidget(self.btn_retake_all)
        buttons_layout.addStretch()
        self.main_layout.addLayout(buttons_layout)

        self.btn_start_capture.clicked.connect(self._initiate_capture_sequence)
        self.btn_retake_all.clicked.connect(self._reset_and_restart_sequence)

    def activate_page(self, existing_data=None):
        print("PhotoCapturePage: صفحه فعال شد.")
        self.captured_images_rgb = []  # همیشه با لیست خالی شروع کن
        self._clear_all_thumbnails()

        if existing_data and "face_images_rgb" in existing_data and len(existing_data["face_images_rgb"]) == 3:
            # اگر داده‌های معتبر قبلی وجود دارد، آن‌ها را بارگذاری کن
            self.captured_images_rgb = existing_data["face_images_rgb"]
            self._display_all_thumbnails()
            self.current_capture_step = self.CAPTURE_STATE_REVIEW
            print("PhotoCapturePage: عکس‌های قبلی بارگذاری شدند.")
        else:
            self.current_capture_step = self.CAPTURE_STATE_IDLE

        self.update_ui_for_step()

    # اولین تابع شروع فرایند ماشین حالت روی وضعیت عکس گرفتن بصورت تمام رخ قرار میگیرد
    def _initiate_capture_sequence(self):
        if self.current_capture_step == self.CAPTURE_STATE_IDLE or self.current_capture_step == self.CAPTURE_STATE_REVIEW:
            self.captured_images_rgb = []  # پاک کردن عکس‌های قبلی
            self._clear_all_thumbnails()
            self.current_capture_step = self.CAPTURE_STATE_FRONT
            self.update_ui_for_step()
            self._start_countdown_for_current_step()

    def _reset_and_restart_sequence(self):
        print("PhotoCapturePage: گرفتن مجدد همه عکس‌ها.")
        self._initiate_capture_sequence()  # مثل شروع از اول

    def _start_countdown_for_current_step(self):
        self.countdown_value = 3
        self.countdown_display_label.setText(str(self.countdown_value))
        self.countdown_display_label.setVisible(True)
        self.countdown_timer.start(1000)  # تایمر هر 1 ثانیه

    # شمارش معکوس و گرفتن عکس
    def _trigger_photo_capture(self):
        self.countdown_value -= 1
        if self.countdown_value > 0:
            self.countdown_display_label.setText(str(self.countdown_value))
        elif self.countdown_value == 0:
            self.countdown_display_label.setText("📸")  # آیکون دوربین

            current_frame_rgb = self.get_current_frame_callback()
            if current_frame_rgb is not None and current_frame_rgb.size > 0:
                # در اینجا می‌توان بررسی کیفیت عکس را اضافه کرد (مثلا آیا چهره تشخیص داده شده)
                # فعلا فرض می‌کنیم عکس گرفته شده مناسب است
                self.captured_images_rgb.append(current_frame_rgb.copy())
                self._display_thumbnail_for_step(self.current_capture_step, current_frame_rgb)
                print(f"PhotoCapturePage: عکس برای حالت '{self.current_capture_step}' گرفته شد.")
            else:
                print("PhotoCapturePage: خطا، فریمی برای عکس‌برداری دریافت نشد.")
                self.capture_error_signal.emit(f"خطا در گرفتن عکس برای حالت {self.current_capture_step}")
                # متوقف کردن توالی یا تلاش مجدد؟ فعلا متوقف می‌کنیم.
                self.countdown_timer.stop()
                self.countdown_display_label.setText("خطا!")
                self.current_capture_step = self.CAPTURE_STATE_IDLE  # بازگشت به حالت اولیه
                self.update_ui_for_step()
                return

            self.countdown_timer.stop()
            QTimer.singleShot(700, self._advance_to_next_step)  # تاخیر کوتاه برای نمایش "عکس!"
        else:  # شمارش تمام شده
            self.countdown_timer.stop()
            self.countdown_display_label.setVisible(False)
    # •	بلافاصله پس از گرفته شدن یک عکس، این تابع اجرا می‌شود.
    def _advance_to_next_step(self):
        self.countdown_display_label.setVisible(False)
        if self.current_capture_step == self.CAPTURE_STATE_FRONT:
            self.current_capture_step = self.CAPTURE_STATE_LEFT_PROFILE
        elif self.current_capture_step == self.CAPTURE_STATE_LEFT_PROFILE:
            self.current_capture_step = self.CAPTURE_STATE_RIGHT_PROFILE
        elif self.current_capture_step == self.CAPTURE_STATE_RIGHT_PROFILE:
            self.current_capture_step = self.CAPTURE_STATE_REVIEW
            self.photos_ready_signal.emit(self.captured_images_rgb)  # ارسال سیگنال تکمیل
            print("PhotoCapturePage: هر سه عکس گرفته شدند.")

        self.update_ui_for_step()
        if self.current_capture_step != self.CAPTURE_STATE_REVIEW and self.current_capture_step != self.CAPTURE_STATE_IDLE:
            self._start_countdown_for_current_step()  # شروع شمارش برای مرحله بعد

    def update_ui_for_step(self):
        is_capturing = self.current_capture_step not in [self.CAPTURE_STATE_IDLE, self.CAPTURE_STATE_REVIEW]
        self.btn_start_capture.setDisabled(is_capturing)
        self.btn_retake_all.setDisabled(
            not (self.current_capture_step == self.CAPTURE_STATE_REVIEW and len(self.captured_images_rgb) > 0))

        if self.current_capture_step == self.CAPTURE_STATE_IDLE:
            self.instruction_label.setText(
                "برای شروع، دکمه 'شروع عکس‌برداری' را بزنید.\nمطمئن شوید نور محیط مناسب و چهره شما واضح است.")
            self.btn_start_capture.setText("شروع عکس‌برداری")
        elif self.current_capture_step == self.CAPTURE_STATE_FRONT:
            self.instruction_label.setText("آماده برای عکس تمام رخ...\nلطفاً مستقیم به دوربین نگاه کنید.")
        elif self.current_capture_step == self.CAPTURE_STATE_LEFT_PROFILE:
            self.instruction_label.setText(
                "آماده برای عکس از نیمرخ چپ...\nلطفاً صورت خود را کمی به سمت راست خودتان بچرخانید.")
        elif self.current_capture_step == self.CAPTURE_STATE_RIGHT_PROFILE:
            self.instruction_label.setText(
                "آماده برای عکس از نیمرخ راست...\nلطفاً صورت خود را کمی به سمت چپ خودتان بچرخانید.")
        elif self.current_capture_step == self.CAPTURE_STATE_REVIEW:
            if len(self.captured_images_rgb) == 3:
                self.instruction_label.setText(
                    "عکس‌برداری کامل شد! می‌توانید عکس‌ها را مجدد بگیرید یا به مرحله بعد بروید.")
                self.btn_start_capture.setText("شروع مجدد (از اول)")  # تغییر متن دکمه
            else:  # اگر به دلایلی کامل نشده بود
                self.instruction_label.setText(
                    "خطایی در عکس‌برداری رخ داده یا توالی کامل نشده. لطفاً دوباره شروع کنید.")
                self.current_capture_step = self.CAPTURE_STATE_IDLE
                self.update_ui_for_step()  # فراخوانی مجدد برای آپدیت دکمه‌ها

    def _display_thumbnail_for_step(self, step, image_rgb):
        thumb_index = -1
        if step == self.CAPTURE_STATE_FRONT:
            thumb_index = 0
        elif step == self.CAPTURE_STATE_LEFT_PROFILE:
            thumb_index = 1
        elif step == self.CAPTURE_STATE_RIGHT_PROFILE:
            thumb_index = 2

        if 0 <= thumb_index < len(self.thumbnail_labels):
            h, w, ch = image_rgb.shape
            q_image = QImage(image_rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
            pixmap = QPixmap.fromImage(q_image)
            self.thumbnail_labels[thumb_index].setPixmap(pixmap.scaled(
                self.thumbnail_labels[thumb_index].size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))
            self.thumbnail_labels[thumb_index].setText("")  # پاک کردن متن "آماده نیست"

    def _display_all_thumbnails(self):
        """نمایش تمام تصاویر کوچک موجود در self.captured_images_rgb."""
        steps_order = [self.CAPTURE_STATE_FRONT, self.CAPTURE_STATE_LEFT_PROFILE, self.CAPTURE_STATE_RIGHT_PROFILE]
        for i, image_rgb in enumerate(self.captured_images_rgb):
            if i < len(steps_order):
                self._display_thumbnail_for_step(steps_order[i], image_rgb)

    def _clear_all_thumbnails(self):
        for i, lbl in enumerate(self.thumbnail_labels):
            lbl.clear()  # پاک کردن QPixmap
            lbl.setText(f"عکس {i + 1}\nآماده نیست")
            lbl.setStyleSheet(
                f"background-color: rgba(0,0,0,0.4); border: 2px solid #555; "
                f"border-radius: 8px; color:white; font-size: 10px;"
            )

    def get_data(self):
        """ داده‌های جمع‌آوری شده توسط این صفحه (لیست تصاویر RGB) را برمی‌گرداند. """
        if self.is_page_complete():
            return {"face_images_rgb": self.captured_images_rgb}
        return None  # اگر صفحه کامل نشده، داده‌ای برنگردان

    def is_page_complete(self):
        """ بررسی می‌کند آیا هر سه عکس گرفته شده‌اند. """
        return len(self.captured_images_rgb) == 3 and self.current_capture_step == self.CAPTURE_STATE_REVIEW

    def stop_page_activities(self):
        """فراخوانی می‌شود وقتی صفحه غیرفعال می‌شود یا جریان لغو می‌شود."""
        if self.countdown_timer.isActive():
            self.countdown_timer.stop()
        self.countdown_display_label.setVisible(False)
        print("PhotoCapturePage: فعالیت‌های صفحه عکس متوقف شد.")

    # get_interactive_buttons_for_gestures
