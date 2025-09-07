# core/user_profile_manager.py
import json
import os
import shutil  # برای حذف پوشه عکس‌ها
from config import DATA_DIR, FACE_DB_PATH

USER_PROFILES_FILENAME = "user_profiles.json"
USER_PROFILES_FILE_PATH = os.path.join(DATA_DIR, USER_PROFILES_FILENAME)


class UserProfileManager:
    """
    کلاسی برای مدیریت پروفایل‌های کاربران، شامل ذخیره، بازیابی، به‌روزرسانی و حذف اطلاعات.
    """

    def __init__(self):
        self.profiles_file_path = USER_PROFILES_FILE_PATH
        self.user_profiles_data = self._load_profiles()
        print(
            f"UserProfileManager مقداردهی اولیه شد. {len(self.user_profiles_data)} پروفایل بارگذاری شد از {self.profiles_file_path}")

    def _load_profiles(self):
        if os.path.exists(self.profiles_file_path):
            try:
                with open(self.profiles_file_path, 'r', encoding='utf-8') as f:
                    profiles = json.load(f)
                    for username, data in profiles.items():  # اطمینان از وجود کلیدهای پیش‌فرض
                        data.setdefault('username', username)  # اطمینان از وجود کلید نام کاربری در خود دیتا
                        data.setdefault('weather_city', None)
                        data.setdefault('receive_weather', False)
                        data.setdefault('ask_music_preference', True)
                        data.setdefault('music_preferences', [])
                        data.setdefault('face_image_paths', [])
                    return profiles
            except (json.JSONDecodeError, IOError) as e:
                print(f"خطا در بارگذاری فایل پروفایل‌ها ({self.profiles_file_path}): {e}")
                return {}
        return {}

    def _save_profiles(self):
        try:
            with open(self.profiles_file_path, 'w', encoding='utf-8') as f:
                json.dump(self.user_profiles_data, f, indent=4, ensure_ascii=False)
            print(f"پروفایل‌ها در {self.profiles_file_path} ذخیره شدند.")
            return True
        except IOError as e:
            print(f"خطا در ذخیره فایل پروفایل‌ها ({self.profiles_file_path}): {e}")
            return False

    def get_all_usernames(self):
        return list(self.user_profiles_data.keys())

    def is_username_taken(self, username):
        return username in self.user_profiles_data

    def suggest_unique_username(self, base_username):
        if not self.is_username_taken(base_username):
            return base_username
        counter = 1
        while True:
            new_username = f"{base_username}{counter}"
            if not self.is_username_taken(new_username):
                return new_username
            counter += 1

    def create_new_profile(self, username, weather_city=None, receive_weather=False,
                           ask_music=True, music_preferences=None, face_image_filenames=None):
        if self.is_username_taken(username):
            print(f"خطا: نام کاربری '{username}' قبلا استفاده شده است.")
            return False
        self.user_profiles_data[username] = {
            "username": username,
            "weather_city": weather_city,
            "receive_weather": receive_weather,
            "ask_music_preference": ask_music,
            "music_preferences": music_preferences if music_preferences is not None else [],
            "face_image_paths": face_image_filenames if face_image_filenames is not None else []
        }
        return self._save_profiles()

    def get_user_profile(self, username):
        return self.user_profiles_data.get(username)

    def update_user_profile(self, username, **kwargs):
        if username not in self.user_profiles_data:
            print(f"خطا: پروفایل برای کاربر '{username}' جهت به‌روزرسانی یافت نشد.")
            return False
        profile_changed = False
        for key, value in kwargs.items():
            # فقط کلیدهایی را که از قبل در ساختار پروفایل انتظار داریم، به‌روز کن
            # یا اگر می‌خواهیم انعطاف‌پذیر باشیم، کلیدهای جدید را هم اضافه کنیم
            if key in self.user_profiles_data[username] or key in ["weather_city", "receive_weather",
                                                                   "ask_music_preference", "music_preferences",
                                                                   "face_image_paths", "username"]:
                if self.user_profiles_data[username].get(
                        key) != value:  # استفاده از .get برای جلوگیری از KeyError اگر کلید جدید است
                    self.user_profiles_data[username][key] = value
                    profile_changed = True
                    if key not in self.user_profiles_data[username]:  # اگر کلید جدید بود
                        print(f"هشدار/اطلاع: کلید جدید '{key}' به پروفایل کاربر '{username}' اضافه شد.")
            else:
                print(f"هشدار: کلید ناشناخته '{key}' برای به‌روزرسانی پروفایل کاربر '{username}' نادیده گرفته شد.")

        if profile_changed:
            return self._save_profiles()
        return True  # اگر تغییری لازم نبود، موفقیت‌آمیز در نظر بگیر

    def delete_user_profile(self, username):
        """
        حذف پروفایل کاربر و پوشه عکس‌های چهره مربوط به او.
        """
        if username not in self.user_profiles_data:
            print(f"UserProfileManager: پروفایل برای کاربر '{username}' جهت حذف یافت نشد.")
            return False

        # ۱. حذف اطلاعات پروفایل از دیکشنری در حافظه
        profile_to_delete = self.user_profiles_data.pop(username, None)  # با pop حذف کن و اگر نبود خطا نده
        if profile_to_delete is None:  # اگر به هر دلیلی در مرحله قبل حذف نشده بود
            print(f"UserProfileManager: پروفایل '{username}' قبلا از حافظه حذف شده بود یا وجود نداشت.")
            # ادامه بده برای حذف فایل‌ها چون ممکن است پروفایل در فایل باشد اما در حافظه نه
        else:
            print(f"UserProfileManager: اطلاعات پروفایل '{username}' از حافظه حذف شد.")

        # ۲. ذخیره تغییرات در فایل JSON
        if not self._save_profiles():
            print(f"UserProfileManager: خطا! تغییرات (حذف پروفایل '{username}') در فایل JSON ذخیره نشد.")
            # برای حفظ یکپارچگی، می‌توان پروفایل حذف شده را به حافظه برگرداند
            if profile_to_delete:  # اگر واقعا از حافظه حذف شده بود
                self.user_profiles_data[username] = profile_to_delete
            return False

            # ۳. حذف پوشه عکس‌های چهره کاربر
        user_face_folder = os.path.join(FACE_DB_PATH, username)
        if os.path.exists(user_face_folder) and os.path.isdir(user_face_folder):
            try:
                shutil.rmtree(user_face_folder)  # حذف پوشه و تمام محتویات آن
                print(f"UserProfileManager: پوشه عکس‌های چهره '{user_face_folder}' با موفقیت حذف شد.")
            except OSError as e:
                print(f"UserProfileManager: خطا در حذف پوشه عکس‌های چهره '{user_face_folder}': {e}")
                # در این حالت، پروفایل از JSON حذف شده اما پوشه عکس‌ها باقی مانده است.
                # این یک وضعیت نامطلوب است. می‌توان به کاربر هشدار داد یا سعی در بازگرداندن پروفایل به JSON کرد.
                # فعلا فقط هشدار می‌دهیم.
        else:
            print(
                f"UserProfileManager: پوشه عکس‌های چهره برای '{username}' یافت نشد یا از قبل حذف شده بود ({user_face_folder}).")

        print(f"UserProfileManager: پروفایل کاربر '{username}' و اطلاعات مربوطه با موفقیت از سیستم حذف شدند.")
        return True


if __name__ == '__main__':
    print("تست UserProfileManager با قابلیت حذف...")
    # برای تست کامل، ابتدا یک فایل user_profiles.json خالی یا با چند کاربر ایجاد کنید
    # و پوشه‌های عکس مربوطه را هم بسازید.

    # مثال:
    # config.py باید DATA_DIR و FACE_DB_PATH را به درستی تنظیم کرده باشد.
    # os.makedirs(os.path.join(FACE_DB_PATH, "user_to_delete"), exist_ok=True)
    # with open(os.path.join(FACE_DB_PATH, "user_to_delete", "face.png"), "w") as f: f.write("dummy")
    #
    # manager = UserProfileManager()
    # if not manager.is_username_taken("user_to_delete"):
    #     manager.create_new_profile("user_to_delete", face_image_filenames=["face.png"])
    #
    # if manager.get_user_profile("user_to_delete"):
    #     print("\nتلاش برای حذف کاربر: user_to_delete")
    #     delete_success = manager.delete_user_profile("user_to_delete")
    #     if delete_success:
    #         print(f"کاربر user_to_delete با موفقیت حذف شد.")
    #         print(f"بررسی وجود پروفایل پس از حذف: {manager.get_user_profile('user_to_delete')}")
    #         print(f"بررسی وجود پوشه عکس پس از حذف: {os.path.exists(os.path.join(FACE_DB_PATH, 'user_to_delete'))}")
    #     else:
    #         print(f"حذف کاربر user_to_delete ناموفق بود.")
    # else:
    #     print(f"کاربر user_to_delete برای تست حذف یافت نشد. ابتدا آن را ایجاد کنید یا فایل JSON را بررسی کنید.")
    pass
