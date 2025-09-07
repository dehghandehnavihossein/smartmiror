# core/face_handler.py
import face_recognition
import os
import numpy as np
import cv2  # برای رسم مستطیل، هرچند رسم ممکن است در main_window انجام شود
from config import FACE_DB_PATH, FACE_RECOGNITION_THRESHOLD


class FaceHandler:
    """
    این کلاس وظیفه بارگذاری چهره‌های شناخته شده، تشخیص چهره‌ها در فریم،
    و شناسایی آن‌ها را بر عهده دارد.
    """

    def __init__(self):
        self.known_face_encodings = []  # لیست انکودینگ‌های چهره‌های شناخته شده
        self.known_face_names = []  # لیست نام‌های متناظر با انکودینگ‌های شناخته شده
        self.current_face_locations = []  # موقعیت چهره‌های شناسایی شده در فریم فعلی
        self.current_face_names = []  # نام‌های شناسایی شده برای چهره‌های فریم فعلی
        self.load_known_faces()  # بارگذاری چهره‌های شناخته شده هنگام ایجاد نمونه

    def load_known_faces(self):
        """
        بارگذاری چهره‌های شناخته شده از مسیر FACE_DB_PATH.
        هر زیرپوشه در FACE_DB_PATH به عنوان نام یک فرد در نظر گرفته می‌شود.
        تصاویر داخل هر زیرپوشه برای یادگیری چهره آن فرد استفاده می‌شوند.
        """
        self.known_face_encodings = []
        self.known_face_names = []
        print(f"درحال بارگذاری چهره‌های شناخته شده از: {FACE_DB_PATH}")

        if not os.path.exists(FACE_DB_PATH):
            print(f"هشدار: مسیر پایگاه داده چهره یافت نشد: {FACE_DB_PATH}")
            return

        for person_name in os.listdir(FACE_DB_PATH):
            person_dir = os.path.join(FACE_DB_PATH, person_name)
            if os.path.isdir(person_dir):  # اگر یک پوشه بود (هر پوشه برای یک کاربر)
                images_loaded_for_person = 0
                for image_file in os.listdir(person_dir):
                    image_path = os.path.join(person_dir, image_file)
                    # بررسی اینکه آیا فایل است و پسوند تصویر معتبری دارد
                    if os.path.isfile(image_path) and image_file.lower().endswith(('.png', '.jpg', '.jpeg')):
                        try:
                            print(f"درحال بارگذاری تصویر {image_file} برای کاربر {person_name}...")
                            face_image = face_recognition.load_image_file(image_path)
                            # دریافت انکودینگ چهره(ها) در تصویر
                            # فرض می‌کنیم برای سادگی در پایگاه داده هر تصویر یک چهره دارد،
                            # یا اولین چهره یافت شده را در نظر می‌گیریم.
                            face_encodings_in_image = face_recognition.face_encodings(face_image)

                            if face_encodings_in_image:
                                # اضافه کردن اولین انکودینگ یافت شده به لیست چهره‌های شناخته شده
                                self.known_face_encodings.append(face_encodings_in_image[0])
                                self.known_face_names.append(person_name)  # نام پوشه به عنوان نام کاربر
                                images_loaded_for_person += 1
                            else:
                                print(f"هشدار: هیچ چهره‌ای در تصویر {image_file} برای کاربر {person_name} یافت نشد.")
                        except Exception as e:
                            print(f"خطا در بارگذاری تصویر {image_file} برای کاربر {person_name}: {e}")
                if images_loaded_for_person > 0:
                    print(f"تعداد {images_loaded_for_person} چهره برای کاربر {person_name} بارگذاری شد.")

        if not self.known_face_encodings:
            print("هشدار: هیچ چهره شناخته شده‌ای بارگذاری نشد. پایگاه داده ممکن است خالی یا دارای ساختار نامناسب باشد.")
        else:
            print(f"تعداد کل انکودینگ‌های چهره شناخته شده بارگذاری شده: {len(self.known_face_encodings)}")

    def detect_and_recognize_faces(self, frame_rgb):
        """
        چهره‌ها را در فریم RGB داده شده تشخیص داده و سعی در شناسایی آن‌ها می‌کند.
        مقادیر self.current_face_locations و self.current_face_names را به‌روز می‌کند.
        """
        # یافتن تمام موقعیت‌های چهره و انکودینگ‌های چهره در فریم فعلی
        self.current_face_locations = face_recognition.face_locations(frame_rgb)

        # اگر هیچ چهره‌ای یافت نشد، نام‌های قبلی را پاک کرده و خارج شو
        if not self.current_face_locations:
            self.current_face_names = []
            return

        face_encodings_in_frame = face_recognition.face_encodings(frame_rgb, self.current_face_locations)
        self.current_face_names = []

        if not self.known_face_encodings:  # اگر پایگاه داده خالی است
            for _ in face_encodings_in_frame:  # برای هر چهره ناشناس
                self.current_face_names.append("ناشناس")
            return

        for face_encoding in face_encodings_in_frame:
            # بررسی اینکه آیا چهره با چهره(های) شناخته شده مطابقت دارد
            matches = face_recognition.compare_faces(self.known_face_encodings, face_encoding,
                                                     tolerance=FACE_RECOGNITION_THRESHOLD)
            name = "ناشناس"  # پیش‌فرض

            # استفاده از چهره شناخته شده با کمترین فاصله (بیشترین شباهت)
            face_distances = face_recognition.face_distance(self.known_face_encodings, face_encoding)
            if len(face_distances) > 0:  # اطمینان از وجود چهره‌های شناخته شده برای مقایسه
                best_match_index = np.argmin(face_distances)
                if matches[best_match_index]:
                    name = self.known_face_names[best_match_index]

            self.current_face_names.append(name)

    def get_recognized_user(self):
        """
        نام اولین کاربر شناسایی شده (که "ناشناس" نیست) در فریم فعلی را برمی‌گرداند.
        اگر هیچ کاربر شناخته شده‌ای شناسایی نشود، None برمی‌گرداند.
        """
        for name in self.current_face_names:
            if name != "ناشناس":
                return name
        return None

    def has_detected_any_face(self):
        """بررسی می‌کند آیا در آخرین فریم پردازش شده، حداقل یک چهره (شناخته شده یا ناشناس) تشخیص داده شده است."""
        return len(self.current_face_locations) > 0

    def draw_face_rects_and_names(self, frame_bgr):
        """
        مستطیل‌ها و نام‌ها را برای چهره‌های تشخیص داده شده روی فریم BGR رسم می‌کند.
        این متد می‌تواند از MainWindow برای نمایش اطلاعات فراخوانی شود.
        """
        for (top, right, bottom, left), name in zip(self.current_face_locations, self.current_face_names):
            # رسم یک کادر قرمز دور چهره
            cv2.rectangle(frame_bgr, (left, top), (right, bottom), (0, 0, 255), 2)

            # رسم یک برچسب با نام زیر چهره
            cv2.rectangle(frame_bgr, (left, bottom - 25), (right, bottom), (0, 0, 255), cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            # برای نمایش صحیح متن فارسی با OpenCV ممکن است نیاز به Pillow باشد، فعلا ساده
            cv2.putText(frame_bgr, name, (left + 6, bottom - 6), font, 0.7, (255, 255, 255), 1)  # اندازه فونت 0.7


if __name__ == '__main__':
    # برای تست این ماژول، مطمئن شوید که پوشه پایگاه داده چهره شما
    # (مشخص شده در config.FACE_DB_PATH، مثلا data/face_db/)
    # حاوی حداقل یک زیرپوشه با نام یک کاربر (مثلا test_user)
    # و داخل آن زیرپوشه، یک یا چند عکس از چهره آن کاربر با فرمت jpg یا png باشد.
    print("تست ماژول FaceHandler...")
    if not os.path.exists(FACE_DB_PATH) or not os.listdir(FACE_DB_PATH):
        print(f"هشدار: مسیر پایگاه داده چهره ('{FACE_DB_PATH}') خالی است یا وجود ندارد.")
        print("لطفاً یک پوشه کاربر (مثلاً 'test_user') با چند عکس چهره jpg یا png در آن ایجاد کنید.")
    else:
        handler = FaceHandler()  # این تابع load_known_faces را فراخوانی می‌کند
        if handler.known_face_encodings:
            print(f"با موفقیت {len(handler.known_face_names)} نام/انکودینگ منحصر به فرد بارگذاری شد.")
        else:
            print(
                "FaceHandler مقداردهی اولیه شد، اما هیچ چهره شناخته شده‌ای بارگذاری نشد. مسیر و ساختار پایگاه داده را بررسی کنید.")
