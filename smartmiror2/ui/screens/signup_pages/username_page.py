# ui/screens/signup_pages/username_page.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QLineEdit, QSpacerItem, QSizePolicy, QMessageBox)
from PyQt6.QtGui import QFont, QRegularExpressionValidator
from PyQt6.QtCore import Qt, pyqtSignal, QRegularExpression


class UsernamePage(QWidget):
    """
    صفحه‌ای برای وارد کردن و اعتبارسنجی نام کاربری در فرآیند ثبت نام.
    """
    # سیگنالی که وضعیت اعتبار نام کاربری را اعلام می‌کند
    username_validation_status_changed = pyqtSignal(bool)

    def __init__(self, profile_manager_ref, parent=None):
        super().__init__(parent)
        self.profile_manager = profile_manager_ref
        self.current_entered_username = ""
        self.is_current_username_valid_and_unique = False
        self._init_ui()

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(15)
        self.setStyleSheet("background-color: transparent;")

        title_label = QLabel("مرحله ۲: انتخاب نام کاربری", self)
        title_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: white; padding-bottom: 10px;")
        self.main_layout.addWidget(title_label)

        instruction_label = QLabel(
            "یک نام کاربری برای خود انتخاب کنید.\n"
            "نام کاربری باید شامل حروف انگلیسی (کوچک یا بزرگ)، اعداد و آندرلاین (_) باشد.\n"
            "طول نام کاربری باید بین ۳ تا ۲۰ کاراکتر و بدون فاصله باشد.",
            self
        )
        instruction_label.setFont(QFont("Arial", 11))
        instruction_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        instruction_label.setStyleSheet("color: #e0e0e0; padding-bottom: 10px; line-height: 150%;")
        instruction_label.setWordWrap(True)
        self.main_layout.addWidget(instruction_label)

        self.username_input = QLineEdit(self)
        self.username_input.setFont(QFont("Arial", 14))
        self.username_input.setPlaceholderText("نام کاربری را اینجا وارد کنید...")
        self.username_input.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.username_input.setLayoutDirection(Qt.LayoutDirection.LeftToRight)

        regex = QRegularExpression("^[a-zA-Z0-9_]{3,20}$")
        validator = QRegularExpressionValidator(regex, self.username_input)
        self.username_input.setValidator(validator)

        self.username_input.setStyleSheet("""
            QLineEdit { background-color: rgba(255, 255, 255, 0.95); color: black; border: 1px solid #777; border-radius: 8px; padding: 10px; font-size: 15px; }
            QLineEdit:focus { border: 2px solid #3498DB; }
        """)
        self.username_input.textChanged.connect(self._on_username_input_changed)
        self.main_layout.addWidget(self.username_input)

        self.btn_check_username = QPushButton("بررسی در دسترس بودن نام کاربری", self)
        self.btn_check_username.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        page_button_style = """
            QPushButton { background-color: rgba(80, 100, 130, 0.9); color: white; font-size: 14px; font-weight: bold; border-radius: 10px; padding: 10px 15px; border: 1px solid rgba(150,170,200, 0.7); min-height: 40px; }
            QPushButton:hover {background-color: rgba(100, 120, 150, 0.95);}
            QPushButton:disabled {background-color: rgba(70,70,90,0.8); color: #aaa;}
        """
        self.btn_check_username.setStyleSheet(page_button_style)
        self.btn_check_username.clicked.connect(self._perform_username_check)
        self.main_layout.addWidget(self.btn_check_username)

        self.status_label = QLabel(" ", self)
        self.status_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        self.status_label.setMinimumHeight(40)
        self.status_label.setStyleSheet("color: lightgray; padding-top: 5px;")
        self.main_layout.addWidget(self.status_label)

        self.main_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

    def activate_page(self, existing_data=None):
        print("UsernamePage: صفحه فعال شد.")
        self.is_current_username_valid_and_unique = False
        self.status_label.setText("لطفاً نام کاربری را وارد و دکمه بررسی را بزنید.")
        self.status_label.setStyleSheet("color: lightgray; padding-top: 5px;")

        if existing_data and existing_data.get("username"):
            self.current_entered_username = existing_data["username"]
            self.username_input.setText(self.current_entered_username)
            self.is_current_username_valid_and_unique = existing_data.get("is_username_valid_and_unique", False)
            if self.is_current_username_valid_and_unique:
                self.status_label.setText(f"نام کاربری '{self.current_entered_username}' تایید شده است.")
                self.status_label.setStyleSheet("color: #2ECC71; font-weight: bold; padding-top: 5px;")
        else:
            self.username_input.clear()
            self.current_entered_username = ""

        self.username_input.setFocus()
        # ارسال وضعیت اولیه به SignupFlowWidget
        self.username_validation_status_changed.emit(self.is_current_username_valid_and_unique)

    def _on_username_input_changed(self, text):
        self.is_current_username_valid_and_unique = False
        self.current_entered_username = text.strip()
        if not self.username_input.hasAcceptableInput() and text:
            self.status_label.setText("فرمت نام کاربری نامعتبر است.")
            self.status_label.setStyleSheet("color: #E74C3C; font-weight: bold; padding-top: 5px;")
        elif not text:
            self.status_label.setText("لطفاً نام کاربری را وارد و دکمه بررسی را بزنید.")
            self.status_label.setStyleSheet("color: lightgray; padding-top: 5px;")
        else:
            self.status_label.setText("برای بررسی در دسترس بودن، دکمه را بزنید.")
            self.status_label.setStyleSheet("color: #F39C12; padding-top: 5px;")
        # ارسال سیگنال تغییر وضعیت
        self.username_validation_status_changed.emit(self.is_current_username_valid_and_unique)

    def _perform_username_check(self):
        username_to_check = self.username_input.text().strip()
        self.current_entered_username = username_to_check
        self.is_current_username_valid_and_unique = False  # ریست کردن قبل از بررسی

        if not username_to_check:
            self.status_label.setText("نام کاربری نمی‌تواند خالی باشد.")
            self.status_label.setStyleSheet("color: #E74C3C; font-weight: bold; padding-top: 5px;")
        elif not self.username_input.hasAcceptableInput():
            self.status_label.setText("فرمت نام کاربری نامعتبر است (حروف انگلیسی/عدد/_، ۳-۲۰ کاراکتر).")
            self.status_label.setStyleSheet("color: #E74C3C; font-weight: bold; padding-top: 5px;")
        elif self.profile_manager.is_username_taken(username_to_check):
            suggested_name = self.profile_manager.suggest_unique_username(username_to_check)
            self.status_label.setText(
                f"نام کاربری '{username_to_check}' قبلاً گرفته شده.\n"
                f"نام پیشنهادی: '{suggested_name}'. می‌توانید این نام را وارد و بررسی کنید."
            )
            self.status_label.setStyleSheet("color: #F39C12; font-weight: bold; padding-top: 5px;")
        else:
            self.status_label.setText(f"نام کاربری '{username_to_check}' عالیه و در دسترسه!")
            self.status_label.setStyleSheet("color: #2ECC71; font-weight: bold; padding-top: 5px;")
            self.is_current_username_valid_and_unique = True

        # ارسال سیگنال تغییر وضعیت
        self.username_validation_status_changed.emit(self.is_current_username_valid_and_unique)

    def get_data(self):
        if self.is_current_username_valid_and_unique:
            return {
                "username": self.current_entered_username,
                "is_username_valid_and_unique": True
            }
        return {
            "username": self.current_entered_username,
            "is_username_valid_and_unique": False
        }

    def is_page_complete(self):
        return self.is_current_username_valid_and_unique

    def stop_page_activities(self):
        print("UsernamePage: فعالیت‌های صفحه نام کاربری متوقف شد.")
