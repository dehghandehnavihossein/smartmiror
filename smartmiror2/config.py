# config.py

import os

# مسیر پایه پروژه
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# پوشه‌های داده و منابع
DATA_DIR = os.path.join(BASE_DIR, "data")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
MUSIC_ASSETS_DIR = os.path.join(ASSETS_DIR, "music")
IMAGE_ASSETS_DIR = os.path.join(ASSETS_DIR, "images")

# اطمینان از وجود پوشه‌های منابع
os.makedirs(MUSIC_ASSETS_DIR, exist_ok=True)
os.makedirs(os.path.join(MUSIC_ASSETS_DIR, "guest"), exist_ok=True)
os.makedirs(os.path.join(MUSIC_ASSETS_DIR, "user_library"), exist_ok=True)
os.makedirs(IMAGE_ASSETS_DIR, exist_ok=True)

# تنظیمات تشخیص چهره
FACE_DB_PATH = os.path.join(DATA_DIR, "face_db")
os.makedirs(FACE_DB_PATH, exist_ok=True)
FACE_RECOGNITION_THRESHOLD = 0.6
FACE_RECOGNITION_INTERVAL_ACTIVE = 15
FACE_DETECTION_INTERVAL_BLACK_SCREEN = 5

# --- تنظیمات تشخیص حرکات دست (فاز ۶) ---
HAND_MIN_DETECTION_CONFIDENCE = 0.7
HAND_MIN_TRACKING_CONFIDENCE = 0.7
PINCH_THRESHOLD = 0.06 # آستانه فاصله نرمال شده بین انگشتان (مقدار تجربی)
GESTURE_COOLDOWN_MS = 500 # تاخیر بین هر کلیک ژست برای جلوگیری از کلیک‌های متعدد

# تنظیمات رابط کاربری
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
UI_SIDE_PANEL_WIDTH = 300
UI_OPACITY = 0.75

# تنظیمات دوربین
CAMERA_INDEX = 0

# تنظیمات موسیقی
GUEST_MUSIC_FOLDER = os.path.join(MUSIC_ASSETS_DIR, "guest")
USER_MUSIC_LIBRARY_FOLDER = os.path.join(MUSIC_ASSETS_DIR, "user_library")
DEFAULT_COVER_IMAGE = os.path.join(IMAGE_ASSETS_DIR, "default_cover.png")

# --- تنظیمات هواشناسی ---
WEATHER_API_KEY = "023ccadb96912acbeb7610e6636dccde"
DEFAULT_CITY = "Yazd,IR"

# ایجاد تصویر کاور پیش‌فرض اگر وجود ندارد
if not os.path.exists(DEFAULT_COVER_IMAGE):
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (100, 100), color = (50, 50, 70))
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except IOError:
            font = ImageFont.load_default()
        text = "No\nCover"
        try:
            text_bbox = draw.textbbox((0,0), text, font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_height = text_bbox[3] - text_bbox[1]
        except AttributeError:
            text_width, text_height = draw.textsize(text, font=font)

        x = (100 - text_width) / 2
        y = (100 - text_height) / 2
        draw.text((x, y), text, fill=(200, 200, 220), font=font, align="center")
        img.save(DEFAULT_COVER_IMAGE)
        print(f"تصویر کاور پیش‌فرض در {DEFAULT_COVER_IMAGE} ایجاد شد.")
    except ImportError:
        print("کتابخانه Pillow برای ایجاد تصویر پیش‌فرض نصب نیست. لطفاً نصب کنید: pip install Pillow")
    except Exception as e:
        print(f"خطا در ایجاد تصویر کاور پیش‌فرض: {e}")

# --- تنظیمات مربوط به فایل پروفایل کاربران ---
# UserProfileManager خودش مسیر فایل را بر اساس DATA_DIR می‌سازد،
# اما اگر بخواهیم نام فایل را اینجا تعریف کنیم، می‌توانیم:
# USER_PROFILES_FILENAME = "user_profiles.json"
# USER_PROFILES_FILE_PATH = os.path.join(DATA_DIR, USER_PROFILES_FILENAME)
# در حال حاضر، UserProfileManager از "user_profiles.json" به صورت هاردکد شده استفاده می‌کند.
