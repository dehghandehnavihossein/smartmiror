# core/gesture_handler.py (فاز ۶ - رفع خطا)
try:
    import mediapipe as mp
except ImportError as e:
    print("=" * 60)
    print("خطای حیاتی: کتابخانه MediaPipe به درستی بارگذاری نشد.")
    print(f"پیام خطا: {e}")
    print("\nاین مشکل معمولاً به دلیل تداخل بین کتابخانه‌ها (مانند OpenCV و MediaPipe) رخ می‌دهد.")
    print("لطفاً راه حل‌های زیر را امتحان کنید:")
    print("۱. مطمئن شوید که نسخه 'headless' کتابخانه OpenCV نصب است:")
    print("   pip uninstall opencv-python opencv-contrib-python")
    print("   pip install opencv-python-headless")
    print("۲. اگر مشکل پابرجا بود، دو خط کد زیر را به ابتدای فایل main.py اضافه کنید:")
    print("   import os")
    print("   os.environ['KMP_DUPLICATE_LIB_OK']='TRUE'")
    print("=" * 60)
    # خروج از برنامه یا raise کردن خطا تا از اجرای ناقص جلوگیری شود
    raise e

import cv2
import numpy as np
import math
from config import HAND_MIN_DETECTION_CONFIDENCE, HAND_MIN_TRACKING_CONFIDENCE, PINCH_THRESHOLD, WINDOW_WIDTH, \
    WINDOW_HEIGHT


class GestureHandler:
    """
    این کلاس وظیفه تشخیص دست، پیدا کردن نقاط کلیدی آن،
    و شناسایی ژست‌ها (مانند Pinch) را بر عهده دارد.
    """

    def __init__(self):
        # مقداردهی اولیه MediaPipe Hands
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            min_detection_confidence=HAND_MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=HAND_MIN_TRACKING_CONFIDENCE,
            max_num_hands=1  # برای سادگی، فقط یک دست را پردازش می‌کنیم
        )
        self.mp_drawing = mp.solutions.drawing_utils

        # متغیرهای وضعیت ژست
        self.hand_landmarks = None
        self.is_pinching = False
        self.cursor_pos = (0, 0)
        self.hand_detected = False

    def process_frame(self, frame_rgb):
        """
        یک فریم RGB را برای تشخیص دست و ژست‌ها پردازش می‌کند.
        """
        # برای بهبود پرفورمنس، فریم را به صورت فقط خواندنی علامت می‌زنیم
        frame_rgb.flags.writeable = False
        results = self.hands.process(frame_rgb)
        frame_rgb.flags.writeable = True

        self.hand_detected = bool(results.multi_hand_landmarks)
        if self.hand_detected:
            # استفاده از اولین دست تشخیص داده شده
            self.hand_landmarks = results.multi_hand_landmarks[0]

            # پیدا کردن نقاط کلیدی نوک انگشت شست و اشاره
            thumb_tip = self.hand_landmarks.landmark[self.mp_hands.HandLandmark.THUMB_TIP]
            index_finger_tip = self.hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]

            # محاسبه موقعیت نشانگر بر اساس نوک انگشت اشاره
            # مختصات نرمال شده (0 تا 1) را به مختصات صفحه تبدیل می‌کنیم
            self.cursor_pos = (int(index_finger_tip.x * WINDOW_WIDTH), int(index_finger_tip.y * WINDOW_HEIGHT))

            # محاسبه فاصله بین دو انگشت برای تشخیص Pinch
            distance = math.sqrt(
                (thumb_tip.x - index_finger_tip.x) ** 2 +
                (thumb_tip.y - index_finger_tip.y) ** 2
            )

            # فاصله نرمال شده است، پس آستانه هم باید کوچک باشد (مثلا 0.05)
            # برای تبدیل به پیکسل: distance_px = distance * WINDOW_WIDTH (تقریبا)
            if distance < PINCH_THRESHOLD:
                self.is_pinching = True
            else:
                self.is_pinching = False
        else:
            self.hand_landmarks = None
            self.is_pinching = False

    def get_gesture_state(self):
        """
        وضعیت فعلی ژست را برمی‌گرداند.
        Returns:
            tuple: (hand_detected, cursor_x, cursor_y, is_pinching)
        """
        return self.hand_detected, self.cursor_pos[0], self.cursor_pos[1], self.is_pinching

    def draw_hand_on_frame(self, frame_bgr):
        """
        نقاط و خطوط دست را برای بازخورد بصری روی فریم BGR رسم می‌کند.
        """
        if self.hand_landmarks:
            self.mp_drawing.draw_landmarks(
                frame_bgr,
                self.hand_landmarks,
                self.mp_hands.HAND_CONNECTIONS)
