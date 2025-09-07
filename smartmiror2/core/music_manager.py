# core/music_manager.py
import os
import vlc
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, ID3NoHeaderError
from PyQt6.QtGui import QPixmap
from config import DEFAULT_COVER_IMAGE, GUEST_MUSIC_FOLDER


class MusicManager:
    def __init__(self):
        try:
            self.vlc_instance = vlc.Instance()
            self.player = self.vlc_instance.media_player_new()
        except Exception as e:
            print(f"خطا در مقداردهی اولیه VLC: {e}")
            print("لطفاً مطمئن شوید VLC media player (برنامه اصلی) روی سیستم شما نصب است.")
            print("و کتابخانه python-vlc با دستور 'pip install python-vlc' نصب شده است.")
            self.vlc_instance = None
            self.player = None

        self.music_files = []
        self.metadata_list = []
        self.current_song_index = -1
        self.is_playing = False
        self.current_music_folder = None

    def load_music_from_folder(self, folder_path):
        if not self.player:
            print("خطا: VLC player مقداردهی اولیه نشده است. امکان بارگذاری موسیقی وجود ندارد.")
            return False

        self.music_files = []
        self.metadata_list = []
        self.current_song_index = -1
        self.current_music_folder = folder_path

        if not os.path.isdir(folder_path):
            print(f"خطا: پوشه موسیقی یافت نشد: {folder_path}")
            return False

        supported_formats = ('.mp3', '.wav', '.ogg', '.flac', '.m4a')
        print(f"درحال بارگذاری موسیقی از پوشه: {folder_path}")

        for filename in os.listdir(folder_path):
            if filename.lower().endswith(supported_formats):
                filepath = os.path.join(folder_path, filename)
                self.music_files.append(filepath)

                title = os.path.splitext(filename)[0]
                artist = "هنرمند ناشناس"
                album = "آلبوم ناشناس"
                cover_pixmap = QPixmap(DEFAULT_COVER_IMAGE)

                try:
                    if filename.lower().endswith('.mp3'):
                        audio_tags = ID3(filepath)
                        title_tag = audio_tags.get("TIT2")
                        if title_tag: title = str(title_tag.text[0])

                        artist_tag = audio_tags.get("TPE1")
                        if artist_tag: artist = str(artist_tag.text[0])

                        album_tag = audio_tags.get("TALB")
                        if album_tag: album = str(album_tag.text[0])

                        if "APIC:" in audio_tags:
                            apic_data = audio_tags.getall("APIC:")[0].data
                            temp_pixmap = QPixmap()
                            if temp_pixmap.loadFromData(apic_data):
                                cover_pixmap = temp_pixmap
                except ID3NoHeaderError:
                    print(f"فایل {filename} هدر ID3 ندارد. از نام فایل استفاده می‌شود.")
                except Exception as e_meta:
                    print(f"خطا در خواندن متادیتای فایل {filename}: {e_meta}")

                self.metadata_list.append({
                    "title": title, "artist": artist, "album": album,
                    "cover_pixmap": cover_pixmap, "filepath": filepath
                })

        if self.music_files:
            print(f"تعداد {len(self.music_files)} فایل موسیقی بارگذاری شد.")
            return True
        else:
            print("هیچ فایل موسیقی در پوشه یافت نشد.")
            return False

    def get_current_song_metadata_tuple(self):
        if 0 <= self.current_song_index < len(self.metadata_list):
            meta = self.metadata_list[self.current_song_index]
            return meta['title'], meta['artist'], meta['cover_pixmap']
        return "بدون آهنگ", " ", QPixmap(DEFAULT_COVER_IMAGE)

    def play_song_at_index(self, index):
        if not self.player: return False
        if 0 <= index < len(self.music_files):
            self.current_song_index = index
            media_path = self.music_files[self.current_song_index]
            # اطمینان از اینکه مسیر به فرمت صحیح برای VLC است (معمولا مشکلی نیست)
            # media = self.vlc_instance.media_new_path(media_path) # برای فایل‌های محلی
            media = self.vlc_instance.media_new(media_path)
            self.player.set_media(media)
            self.player.play()
            self.is_playing = True
            print(f"درحال پخش: {self.metadata_list[self.current_song_index]['title']}")
            return True
        print(f"ایندکس آهنگ نامعتبر: {index}")
        return False

    def toggle_play_pause(self):
        if not self.player: return
        if not self.music_files:
            print("لیست پخش خالی است.")
            return

        if self.player.get_media() is None and self.current_song_index == -1:
            self.play_song_at_index(0)
        elif self.player.is_playing():
            self.player.pause()
            self.is_playing = False
            print("موسیقی متوقف شد (pause).")
        else:
            # اگر مدیا قبلا ست شده و فقط pause شده، play() آن را resume می‌کند
            # اگر مدیا None است (مثلا بعد از stop)، باید دوباره ست شود
            if self.player.get_state() == vlc.State.NothingSpecial or self.player.get_state() == vlc.State.Stopped or self.player.get_media() is None:
                if self.current_song_index != -1:
                    print("ست کردن مجدد مدیا و پخش...")
                    self.play_song_at_index(self.current_song_index)  # این is_playing را True می‌کند
                else:  # اگر هیچ آهنگی قبلا انتخاب نشده بود
                    self.play_song_at_index(0)
            else:  # اگر فقط pause شده بود
                self.player.play()
                self.is_playing = True
                print("موسیقی ادامه یافت.")

    def play_next(self):
        if not self.player or not self.music_files: return False
        next_idx = (self.current_song_index + 1) % len(self.music_files)
        return self.play_song_at_index(next_idx)

    def play_previous(self):
        if not self.player or not self.music_files: return False
        prev_idx = (self.current_song_index - 1 + len(self.music_files)) % len(self.music_files)
        return self.play_song_at_index(prev_idx)

    def stop_playback(self):
        if not self.player: return
        self.player.stop()
        self.is_playing = False
        print("پخش موسیقی متوقف شد (stop).")

    def release_resources(self):
        if not self.player: return
        self.stop_playback()
        self.player.release()
        self.player = None
        if self.vlc_instance:
            self.vlc_instance.release()
            self.vlc_instance = None
        print("منابع MusicManager آزاد شدند.")
