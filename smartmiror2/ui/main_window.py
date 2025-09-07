# ui/main_window.py (فاز ۶)
import sys
import cv2
import numpy as np
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QApplication, \
    QMessageBox
from PyQt6.QtGui import QPixmap, QImage, QColor, QFont, QKeyEvent, QPainter  # QPainter اضافه شد
from PyQt6.QtCore import QTimer, Qt, QSize, QPoint

from config import (WINDOW_WIDTH, WINDOW_HEIGHT, CAMERA_INDEX, UI_SIDE_PANEL_WIDTH, UI_OPACITY,
                    FACE_DETECTION_INTERVAL_BLACK_SCREEN, FACE_RECOGNITION_INTERVAL_ACTIVE, GESTURE_COOLDOWN_MS)
from core.face_handler import FaceHandler
from core.gesture_handler import GestureHandler  # وارد کردن کلاس جدید
from ui.screens.guest_screen import GuestScreen
from ui.screens.signup_flow_widget import SignupFlowWidget
from core.user_profile_manager import UserProfileManager
from ui.screens.user_dashboard_screen import UserDashboardScreen


class MainWindow(QWidget):
    STATE_BLACK_SCREEN = 0
    STATE_AWAITING_USER_INTERACTION = 1
    STATE_GUEST_MODE = 2
    STATE_SIGNUP_MODE = 3
    STATE_USER_LOGGED_IN = 4
    STATE_LOGGING_OUT = 5

    current_frame_rgb_for_photo_capture = None

    def __init__(self):
        super().__init__()
        self.setWindowTitle("آینه هوشمند - فاز ۶ (کنترل با دست)")

        self.current_state = self.STATE_BLACK_SCREEN
        self.frame_counter = 0
        self.recognized_user_name = None
        self.active_user_on_dashboard = None

        # متغیرهای مربوط به کنترل با دست
        self.pinch_was_active = False
        self.can_pinch_click = True  # برای مدیریت cooldown کلیک

        self._init_managers_and_handlers()
        self._init_camera()
        self._init_ui_elements()
        self._init_guest_screen_ui()
        self._init_signup_flow_ui()
        self._init_user_dashboard_ui()

        self.camera_timer = QTimer(self)
        self.camera_timer.timeout.connect(self.update_frame)
        self.camera_timer.start(30)

        self.no_face_timer = QTimer(self)
        self.no_face_timer.setSingleShot(True)
        self.no_face_timer.timeout.connect(self._go_to_black_screen)

        self.update_ui_for_state()

    def _init_managers_and_handlers(self):
        self.face_handler = FaceHandler()
        self.gesture_handler = GestureHandler()  # ساخت نمونه از GestureHandler
        self.profile_manager = UserProfileManager()
        print("FaceHandler, GestureHandler, و UserProfileManager مقداردهی اولیه شدند.")

    def _init_camera(self):
        # ... (بدون تغییر) ...
        self.cap = cv2.VideoCapture(CAMERA_INDEX)
        if not self.cap.isOpened():
            QApplication.quit();
            sys.exit("دوربین یافت نشد.")
        print("دوربین با موفقیت باز شد.")

    def _init_ui_elements(self):
        # ... (بخش زیادی بدون تغییر) ...
        self.main_container_widget = QWidget(self)
        self.main_container_widget.setGeometry(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.video_label = QLabel(self.main_container_widget)
        self.video_label.setGeometry(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("background-color: black;")
        self.video_label.setScaledContents(False)

        # ویجت نشانگر دست
        self.cursor_label = QLabel(self)
        self.cursor_label.setFixedSize(24, 24)
        self.cursor_label.setStyleSheet(
            "background-color: rgba(52, 152, 219, 180); border: 2px solid white; border-radius: 12px;")
        self.cursor_label.setVisible(False)
        self.cursor_label.raise_()  # همیشه روی بقیه ویجت‌ها باشد

        self.auth_choice_widget = QWidget(self.main_container_widget)
        panel_width = int(UI_SIDE_PANEL_WIDTH * 1.1);
        panel_height = int(WINDOW_HEIGHT * 0.6)
        panel_x = 30;
        panel_y = (WINDOW_HEIGHT - panel_height) // 2
        self.auth_choice_widget.setGeometry(panel_x, panel_y, panel_width, panel_height)
        self.auth_choice_widget.setStyleSheet(
            f"background-color: rgba(20, 20, 30, {UI_OPACITY * 0.7 * 255}); border-radius: 20px;"
        )
        auth_layout = QVBoxLayout(self.auth_choice_widget)
        auth_layout.setContentsMargins(25, 25, 25, 25);
        auth_layout.setAlignment(Qt.AlignmentFlag.AlignCenter);
        auth_layout.addStretch(1)
        self.btn_guest_mode = QPushButton("ورود مهمان", self.auth_choice_widget)
        self.btn_signup_login = QPushButton("ثبت نام / شناسایی", self.auth_choice_widget)
        button_font = QFont("Arial", 16, QFont.Weight.Bold);
        button_min_height = 60
        button_style = f"""
            QPushButton {{ background-color: rgba(75, 75, 95, {UI_OPACITY * 230}); color: white; border-radius: 15px; padding: 10px; min-height: {button_min_height}px; border: 1px solid rgba(150, 150, 170, {UI_OPACITY * 100});}}
            QPushButton:hover {{ background-color: rgba(95, 95, 115, {UI_OPACITY * 240}); border: 1px solid rgba(200, 200, 220, {UI_OPACITY * 150}); }}
        """
        for btn in [self.btn_guest_mode, self.btn_signup_login]:
            btn.setFont(button_font);
            btn.setStyleSheet(button_style)
        auth_layout.addWidget(self.btn_guest_mode);
        auth_layout.addSpacing(30)
        auth_layout.addWidget(self.btn_signup_login);
        auth_layout.addStretch(1)
        self.auth_choice_widget.setVisible(False)

        self.btn_guest_mode.clicked.connect(self._action_enter_guest_mode)
        self.btn_signup_login.clicked.connect(self._action_enter_signup_login_flow)

        self.status_label = QLabel("", self.main_container_widget)
        self.status_label.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        self.status_label.setStyleSheet(
            f"color: white; background-color: rgba(0,0,0, {UI_OPACITY * 0.65}); border-radius: 12px; padding: 10px 20px;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter);
        self.status_label.setVisible(False)

    def _init_guest_screen_ui(self):
        # ... (بدون تغییر) ...
        self.guest_screen_widget = GuestScreen(self.main_container_widget)
        self.guest_screen_widget.setGeometry(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.guest_screen_widget.setVisible(False)
        self.guest_screen_widget.back_to_main_requested.connect(self._action_return_to_awaiting_user)

    def _init_signup_flow_ui(self):
        # ... (بدون تغییر) ...
        self.signup_flow_widget = SignupFlowWidget(
            self.face_handler, self.profile_manager,
            self.get_current_frame_for_photo_capture_callback, self.main_container_widget
        )
        signup_panel_width = int(UI_SIDE_PANEL_WIDTH * 1.7);
        signup_panel_height = int(WINDOW_HEIGHT * 0.9)
        signup_x = int(WINDOW_WIDTH * 0.03);
        signup_y = (WINDOW_HEIGHT - signup_panel_height) // 2
        self.signup_flow_widget.setGeometry(signup_x, signup_y, signup_panel_width, signup_panel_height)
        self.signup_flow_widget.setVisible(False)
        self.signup_flow_widget.signup_completed_signal.connect(self._handle_signup_completion)
        self.signup_flow_widget.signup_cancelled_signal.connect(self._action_return_to_awaiting_user)

    def _init_user_dashboard_ui(self):
        # ... (بدون تغییر) ...
        self.user_dashboard_screen = UserDashboardScreen(self.profile_manager, self.main_container_widget)
        self.user_dashboard_screen.setGeometry(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.user_dashboard_screen.setVisible(False)
        self.user_dashboard_screen.logout_requested_signal.connect(self._action_logout_user)
        self.user_dashboard_screen.delete_account_requested_signal.connect(self._action_delete_user_account)
        self.user_dashboard_screen.explicit_logout_requested_signal.connect(self._action_handle_explicit_logout)

    def get_current_frame_for_photo_capture_callback(self):
        # ... (بدون تغییر) ...
        if self.current_frame_rgb_for_photo_capture is not None:
            return self.current_frame_rgb_for_photo_capture.copy()
        return np.zeros((480, 640, 3), dtype=np.uint8)

    def _go_to_black_screen(self):
        # ... (بدون تغییر) ...
        if self.current_state == self.STATE_AWAITING_USER_INTERACTION:
            print("MainWindow: برای ۳ ثانیه چهره‌ای تشخیص داده نشد. بازگشت به صفحه سیاه.")
            self.current_state = self.STATE_BLACK_SCREEN
            self.update_ui_for_state()

    # ... (بقیه توابع action بدون تغییر) ...
    def _action_enter_guest_mode(self):
        self.no_face_timer.stop()
        self.current_state = self.STATE_GUEST_MODE
        self.update_ui_for_state()

    def _action_enter_signup_login_flow(self):
        self.no_face_timer.stop()
        self.current_state = self.STATE_SIGNUP_MODE
        self.update_ui_for_state()

    def _action_return_to_awaiting_user(self):
        print("MainWindow: بازگشت به صفحه انتظار کاربر.")
        self.current_state = self.STATE_AWAITING_USER_INTERACTION
        if self.face_handler:
            self.recognized_user_name = self.face_handler.get_recognized_user()
        else:
            self.recognized_user_name = None
        self.update_ui_for_state()

    def _handle_signup_completion(self, new_username):
        print(f"MainWindow: ثبت نام برای '{new_username}' کامل شد. ورود به داشبورد...")
        self.active_user_on_dashboard = new_username
        self.recognized_user_name = new_username
        self.current_state = self.STATE_USER_LOGGED_IN
        self.update_ui_for_state()

    def _action_logout_user(self):
        print(f"MainWindow: کاربر '{self.active_user_on_dashboard}' از حساب خارج شد (خروج داخلی).")
        self.user_dashboard_screen.set_active(False, None)
        self.active_user_on_dashboard = None
        self.recognized_user_name = None
        self.current_state = self.STATE_AWAITING_USER_INTERACTION
        self.update_ui_for_state()

    def _action_handle_explicit_logout(self):
        print("MainWindow: درخواست خروج از حساب کاربری. شروع تاخیر ۱۰ ثانیه‌ای...")
        self.current_state = self.STATE_LOGGING_OUT
        self.user_dashboard_screen.set_active(False, None)
        self.update_ui_for_state()
        QTimer.singleShot(10000, self._finalize_logout)

    def _finalize_logout(self):
        print("MainWindow: خروج کامل شد. بازگشت به صفحه سیاه اولیه.")
        self.active_user_on_dashboard = None
        self.recognized_user_name = None
        self.current_state = self.STATE_BLACK_SCREEN
        self.update_ui_for_state()

    def _action_delete_user_account(self, username_to_delete):
        print(f"MainWindow: دریافت درخواست حذف حساب برای کاربر '{username_to_delete}'.")
        if self.profile_manager.delete_user_profile(username_to_delete):
            print(f"MainWindow: پروفایل کاربر '{username_to_delete}' با موفقیت حذف شد.")
            if self.face_handler: self.face_handler.load_known_faces()
            QMessageBox.information(self, "حذف موفق", f"حساب کاربری '{username_to_delete}' با موفقیت حذف شد.")
        else:
            print(f"MainWindow: خطا در حذف پروفایل کاربر '{username_to_delete}'.")
            QMessageBox.warning(self, "خطای حذف", f"حذف حساب کاربری '{username_to_delete}' ناموفق بود.")
        if self.active_user_on_dashboard == username_to_delete:
            self._action_logout_user()
        else:
            self.current_state = self.STATE_AWAITING_USER_INTERACTION
            if self.face_handler:
                self.recognized_user_name = self.face_handler.get_recognized_user()
            else:
                self.recognized_user_name = None
            self.update_ui_for_state()

    def _handle_pinch_click(self, x, y):
        """
        یک کلیک مجازی را در مختصات داده شده شبیه‌سازی می‌کند.
        """
        # پیدا کردن ویجتی که زیر نشانگر قرار دارد
        global_pos = self.mapToGlobal(QPoint(x, y))
        widget_under_cursor = QApplication.widgetAt(global_pos)

        if widget_under_cursor and isinstance(widget_under_cursor, QPushButton):
            if widget_under_cursor.isVisible() and widget_under_cursor.isEnabled():
                print(f"MainWindow: کلیک با ژست روی دکمه '{widget_under_cursor.text()}'")
                widget_under_cursor.click()
                self.can_pinch_click = False  # غیرفعال کردن کلیک موقت
                self.cursor_label.setStyleSheet(
                    "background-color: rgba(46, 204, 113, 220); border: 2px solid white; border-radius: 12px;")  # سبز کردن نشانگر
                QTimer.singleShot(GESTURE_COOLDOWN_MS, self._reset_pinch_ability)  # فعال کردن مجدد پس از تاخیر

    def _reset_pinch_ability(self):
        """پس از cooldown، قابلیت کلیک با ژست را دوباره فعال می‌کند."""
        self.can_pinch_click = True
        self.cursor_label.setStyleSheet(
            "background-color: rgba(52, 152, 219, 180); border: 2px solid white; border-radius: 12px;")  # برگرداندن به رنگ آبی

    def update_frame(self):
        if not self.camera_timer.isActive(): return

        ret, frame_bgr = self.cap.read()
        if not ret: return

        frame_bgr_flipped = cv2.flip(frame_bgr, 1)
        self.current_frame_rgb_for_photo_capture = cv2.cvtColor(frame_bgr_flipped, cv2.COLOR_BGR2RGB)

        # --- پردازش ژست دست ---
        # فقط در حالت‌های تعاملی، ژست‌ها را پردازش کن
        process_gestures = self.current_state not in [self.STATE_BLACK_SCREEN, self.STATE_LOGGING_OUT]
        if process_gestures and self.gesture_handler:
            self.gesture_handler.process_frame(self.current_frame_rgb_for_photo_capture)
            hand_detected, x, y, is_pinching = self.gesture_handler.get_gesture_state()

            if hand_detected:
                self.cursor_label.move(x - self.cursor_label.width() // 2, y - self.cursor_label.height() // 2)
                self.cursor_label.setVisible(True)

                # تشخیص شروع یک Pinch
                if is_pinching and not self.pinch_was_active and self.can_pinch_click:
                    self._handle_pinch_click(x, y)

                self.pinch_was_active = is_pinching
            else:
                self.cursor_label.setVisible(False)
        else:
            self.cursor_label.setVisible(False)

        # ... (بقیه منطق پردازش چهره بدون تغییر) ...
        process_this_frame_for_faces = False
        if self.current_state == self.STATE_BLACK_SCREEN or \
                (self.current_state == self.STATE_AWAITING_USER_INTERACTION and not self.active_user_on_dashboard):
            interval = FACE_DETECTION_INTERVAL_BLACK_SCREEN if self.current_state == self.STATE_BLACK_SCREEN else FACE_RECOGNITION_INTERVAL_ACTIVE
            if self.frame_counter % interval == 0:
                process_this_frame_for_faces = True

        if process_this_frame_for_faces and self.face_handler:
            self.face_handler.detect_and_recognize_faces(self.current_frame_rgb_for_photo_capture.copy())
            if self.current_state == self.STATE_BLACK_SCREEN:
                if self.face_handler.has_detected_any_face():
                    self.current_state = self.STATE_AWAITING_USER_INTERACTION
                    self.recognized_user_name = self.face_handler.get_recognized_user()
                    self.update_ui_for_state()
            elif self.current_state == self.STATE_AWAITING_USER_INTERACTION:
                if not self.face_handler.has_detected_any_face():
                    if not self.no_face_timer.isActive():
                        self.no_face_timer.start(3000)
                else:
                    if self.no_face_timer.isActive(): self.no_face_timer.stop()

                newly_recognized_user = self.face_handler.get_recognized_user()
                if newly_recognized_user:
                    if newly_recognized_user != self.recognized_user_name:
                        self.no_face_timer.stop()
                        self.recognized_user_name = newly_recognized_user
                        self.active_user_on_dashboard = self.recognized_user_name
                        self.current_state = self.STATE_USER_LOGGED_IN
                        self.update_ui_for_state()
                elif self.recognized_user_name is not None:
                    self.recognized_user_name = None
                    self.update_ui_for_state()

        display_frame = frame_bgr_flipped
        # رسم دست‌ها روی فریم (اختیاری، برای دیباگ)
        if self.cursor_label.isVisible():
            self.gesture_handler.draw_hand_on_frame(display_frame)

        if self.current_state == self.STATE_BLACK_SCREEN or self.current_state == self.STATE_LOGGING_OUT:
            # ... (بدون تغییر) ...
            black_pixmap = QPixmap(self.video_label.size());
            black_pixmap.fill(Qt.GlobalColor.black)
            self.video_label.setPixmap(black_pixmap)
        else:
            if self.current_state == self.STATE_AWAITING_USER_INTERACTION and self.face_handler and self.face_handler.has_detected_any_face():
                self.face_handler.draw_face_rects_and_names(display_frame)

            h, w, ch = display_frame.shape
            qt_image = QImage(display_frame.data, w, h, ch * w, QImage.Format.Format_BGR888)
            pixmap = QPixmap.fromImage(qt_image)
            scaled_pixmap = pixmap.scaled(self.video_label.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                          Qt.TransformationMode.SmoothTransformation)
            self.video_label.setPixmap(scaled_pixmap)

        self.frame_counter = (self.frame_counter + 1) % 60

    def update_ui_for_state(self):
        # ... (بدون تغییر) ...
        current_width = self.width();
        current_height = self.height()
        status_label_width = int(current_width * 0.6);
        status_label_x = (current_width - status_label_width) // 2
        status_label_y = int(current_height * 0.05);
        if status_label_y < 20: status_label_y = 20
        self.status_label.setGeometry(status_label_x, status_label_y, status_label_width, 60)
        if self.current_state != self.STATE_AWAITING_USER_INTERACTION and self.no_face_timer.isActive(): self.no_face_timer.stop()
        self.auth_choice_widget.setVisible(False);
        self.guest_screen_widget.set_active(False)
        self.signup_flow_widget.set_active(False);
        self.user_dashboard_screen.set_active(False, None)
        self.status_label.setVisible(False)
        if self.current_state == self.STATE_BLACK_SCREEN:
            self.video_label.setStyleSheet("background-color: black;")
        elif self.current_state == self.STATE_LOGGING_OUT:
            self.video_label.setStyleSheet("background-color: black;")
        elif self.current_state == self.STATE_AWAITING_USER_INTERACTION:
            self.video_label.setStyleSheet("")
            if self.recognized_user_name and not self.active_user_on_dashboard:
                self.active_user_on_dashboard = self.recognized_user_name
                self.current_state = self.STATE_USER_LOGGED_IN
                self.update_ui_for_state();
                return
            elif not self.recognized_user_name:
                self.auth_choice_widget.setVisible(True)
        elif self.current_state == self.STATE_GUEST_MODE:
            self.video_label.setStyleSheet("");
            self.guest_screen_widget.set_active(True)
        elif self.current_state == self.STATE_SIGNUP_MODE:
            self.video_label.setStyleSheet("");
            self.signup_flow_widget.set_active(True)
        elif self.current_state == self.STATE_USER_LOGGED_IN:
            self.video_label.setStyleSheet("")
            if self.active_user_on_dashboard:
                self.user_dashboard_screen.set_active(True, self.active_user_on_dashboard)
            else:
                self.current_state = self.STATE_AWAITING_USER_INTERACTION
                self.update_ui_for_state()

    def keyPressEvent(self, event: QKeyEvent):
        # ... (بدون تغییر) ...
        if event.key() == Qt.Key.Key_Q:
            self.close()
        elif event.key() == Qt.Key.Key_F:
            if self.isFullScreen():
                self.showNormal(); self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
            else:
                self.showFullScreen()
        else:
            super().keyPressEvent(event)

    def resizeEvent(self, event: QKeyEvent):
        # ... (بدون تغییر) ...
        new_size = event.size();
        self.resize_ui_elements(new_size.width(), new_size.height())
        super().resizeEvent(event)

    def resize_ui_elements(self, width, height):
        # ... (بدون تغییر) ...
        self.main_container_widget.setGeometry(0, 0, width, height);
        self.video_label.setGeometry(0, 0, width, height)
        panel_width_auth = int(UI_SIDE_PANEL_WIDTH * 1.1);
        panel_height_auth = int(height * 0.6)
        panel_x_auth = 30;
        panel_y_auth = (height - panel_height_auth) // 2
        self.auth_choice_widget.setGeometry(panel_x_auth, panel_y_auth, panel_width_auth, panel_height_auth)
        self.guest_screen_widget.setGeometry(0, 0, width, height)
        if hasattr(self.guest_screen_widget, 'content_panel'):
            panel_width_guest = int(UI_SIDE_PANEL_WIDTH * 1.3);
            panel_height_guest = int(height * 0.7)
            panel_x_guest = 40;
            panel_y_guest = (height - panel_height_guest) // 2
            self.guest_screen_widget.content_panel.setGeometry(panel_x_guest, panel_y_guest, panel_width_guest,
                                                               panel_height_guest)
        if hasattr(self, 'signup_flow_widget'):
            signup_panel_width = int(UI_SIDE_PANEL_WIDTH * 1.7);
            signup_panel_height = int(height * 0.9)
            signup_x = int(width * 0.03);
            signup_y = (height - signup_panel_height) // 2
            self.signup_flow_widget.setGeometry(signup_x, signup_y, signup_panel_width, signup_panel_height)
            if hasattr(self.signup_flow_widget, 'content_panel'): self.signup_flow_widget.content_panel.setFixedSize(
                signup_panel_width, signup_panel_height)
        if hasattr(self, 'user_dashboard_screen'): self.user_dashboard_screen.setGeometry(0, 0, width, height)
        status_label_width = int(width * 0.6);
        status_label_x = (width - status_label_width) // 2
        status_label_y = int(height * 0.05);
        if status_label_y < 20: status_label_y = 20
        self.status_label.setGeometry(status_label_x, status_label_y, status_label_width, 60)

    def closeEvent(self, event):
        # ... (بدون تغییر) ...
        print("بستن برنامه...");
        self.camera_timer.stop()
        if self.cap.isOpened(): self.cap.release()
        if hasattr(self, 'guest_screen_widget'): self.guest_screen_widget.set_active(False)
        if hasattr(self, 'signup_flow_widget'): self.signup_flow_widget.set_active(False)
        if hasattr(self, 'user_dashboard_screen'): self.user_dashboard_screen.set_active(False, None)
        print("منابع آزاد شدند.");
        event.accept()
