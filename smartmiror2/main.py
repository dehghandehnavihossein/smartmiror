# main.py
import os
os.environ['KMP_DUPLICATE_LIB_OK']='TRUE'
import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow # وارد کردن کلاس پنجره اصلی

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    # window.show()
    window.showFullScreen() # <--- تغییر برای اجرای تمام صفحه
    sys.exit(app.exec())

if __name__ == '__main__':
    print("شروع برنامه آینه هوشمند - فاز 6")
    main()
