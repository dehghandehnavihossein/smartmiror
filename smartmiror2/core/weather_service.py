# core/weather_service.py
import requests
import json
from config import WEATHER_API_KEY  # کلید API از config.py خوانده می‌شود


class WeatherService:
    """
    کلاسی برای دریافت اطلاعات آب و هوا از سرویس OpenWeatherMap.
    """

    def __init__(self, api_key=WEATHER_API_KEY):
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5/weather"
        if not self.api_key:
            print("هشدار WeatherService: کلید API هواشناسی تنظیم نشده است. سرویس کار نخواهد کرد.")

    def get_current_weather(self, city_name, lang="fa", units="metric"):
        """
        دریافت اطلاعات آب و هوای فعلی برای یک شهر مشخص.

        Args:
            city_name (str): نام شهر (مثال: "Yazd,IR" یا "London,UK").
            lang (str): زبان پاسخ (مثال: "fa" برای فارسی).
            units (str): واحد دما ("metric" برای سلسیوس، "imperial" برای فارنهایت).

        Returns:
            dict or None: دیکشنری حاوی اطلاعات آب و هوا در صورت موفقیت،
                          یا None در صورت بروز خطا یا عدم تنظیم کلید API.
        """
        if not self.api_key:
            print("WeatherService: امکان دریافت اطلاعات هواشناسی وجود ندارد (کلید API موجود نیست).")
            return None
        if not city_name:
            print("WeatherService: نام شهر برای دریافت اطلاعات هواشناسی مشخص نشده است.")
            return None

        params = {
            "q": city_name,
            "appid": self.api_key,
            "units": units,
            "lang": lang
        }
        try:
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()  # بررسی خطاهای HTTP

            data = response.json()

            # بررسی وجود کلیدهای اصلی در پاسخ
            if "weather" not in data or not data["weather"] or "main" not in data:
                print(f"WeatherService: پاسخ API برای شهر {city_name} کامل نیست. پاسخ: {data}")
                return None

            weather_info = {
                "city": data.get("name", city_name.split(',')[0]),
                "temperature": data["main"].get("temp"),
                "feels_like": data["main"].get("feels_like"),
                "humidity": data["main"].get("humidity"),
                "description": data["weather"][0].get("description", "نامشخص"),
                "icon_code": data["weather"][0].get("icon", "01d"),  # یک کد آیکون پیش‌فرض
                "country": data.get("sys", {}).get("country", ""),
            }
            print(
                f"WeatherService: اطلاعات هواشناسی برای {weather_info['city']} دریافت شد: {weather_info['temperature']}°C, {weather_info['description']}")
            return weather_info

        except requests.exceptions.HTTPError as http_err:
            print(
                f"WeatherService: خطای HTTP رخ داد: {http_err}. پاسخ: {response.text if 'response' in locals() else 'N/A'}")
        except requests.exceptions.RequestException as req_err:
            print(f"WeatherService: خطای درخواست رخ داد: {req_err}")
        except json.JSONDecodeError:
            print(
                f"WeatherService: خطا در پارس کردن پاسخ JSON. پاسخ: {response.text if 'response' in locals() else 'N/A'}")
        except KeyError as key_err:
            print(f"WeatherService: کلید مورد انتظار ({key_err}) در پاسخ API یافت نشد.")

        return None

    def get_weather_icon_url(self, icon_code):
        """ URL آیکون هواشناسی را بر اساس کد آن برمی‌گرداند. """
        if icon_code:
            return f"https://openweathermap.org/img/wn/{icon_code}@2x.png"
        return None


if __name__ == '__main__':
    # تست مستقیم WeatherService
    print("تست WeatherService...")
    # مطمئن شوید WEATHER_API_KEY در config.py مقداردهی شده است
    if not WEATHER_API_KEY or WEATHER_API_KEY == "YOUR_OPENWEATHERMAP_API_KEY_HERE":
        print("لطفاً کلید API معتبر OpenWeatherMap را در فایل config.py (متغیر WEATHER_API_KEY) قرار دهید.")
    else:
        service = WeatherService()
        city_to_test = "Yazd,IR"  # یا هر شهر دیگر
        weather = service.get_current_weather(city_to_test)
        if weather:
            print(f"\nاطلاعات هواشناسی برای {weather['city']} ({weather['country']}):")
            print(f"  دما: {weather['temperature']}°C (احساس واقعی: {weather['feels_like']}°C)")
            print(f"  وضعیت: {weather['description']}")
            print(f"  رطوبت: {weather['humidity']}%")
            icon_url = service.get_weather_icon_url(weather['icon_code'])
            if icon_url:
                print(f"  آدرس آیکون: {icon_url}")
        else:
            print(f"دریافت اطلاعات هواشناسی برای شهر {city_to_test} ناموفق بود.")

        weather_london = service.get_current_weather("London,UK", lang="en")
        if weather_london:
            print(f"\nWeather for {weather_london['city']} ({weather_london['country']}):")
            print(f"  Temp: {weather_london['temperature']}°C, Condition: {weather_london['description']}")

