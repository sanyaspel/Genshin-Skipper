import time
import threading
import pydirectinput
import keyboard
from pynput import mouse
import os as _os_silent
import warnings as _warnings_silent
_os_silent.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "hide"
_warnings_silent.filterwarnings("ignore", category=UserWarning)
from pygame import mixer
import cv2
import numpy
import os
import sys
import mss
import customtkinter
import configparser
import pygetwindow as gw

customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("blue")

# --- Console color helpers ---
CSI = "\033["
def rgb(r, g, b, s):
    return f"{CSI}38;2;{r};{g};{b}m{s}{CSI}0m"

def print_start_banner():
    try:
        # Attempt to enable ANSI on older consoles (no-op on newer)
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass

    pink_9 = rgb(255, 105, 180, "9")  # hot pink
    orange_mb5 = rgb(255, 165, 0, "mb5")
    orange_mb4 = rgb(255, 165, 0, "mb4")
    orange_ctrl = rgb(255, 165, 0, "CTRL")

    print(f"🍪 Genshin Skipper v4.{pink_9}")
    print("")
    print("╭────────────────────────────────╮")
    print("│⚪Бинды:                        │")
    print(f"│⚙️Открыть настройки: {orange_mb5}(mouse) │")
    print(f"│▶Вкл/выкл скрипт: {orange_mb4}(mouse)    │")
    print(f"│🔄Сбросить калибровку {orange_ctrl}+MB4  │")
    print("╰────────────────────────────────╯")

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- Config Management ---
CONFIG_PATH = os.path.join(os.getenv('APPDATA'), 'GenshinSkipper', 'config.ini')

class Config:
    SPAM_KEY = 'f'
    HOTKEY = 'f9'
    RESET_HOTKEY = 'ctrl+f9'
    SETTINGS_HOTKEY = 'ctrl+f10'
    CHECK_INTERVAL = 0
    SKIP_CONFIDENCE = 0.98
    CHOICE_CONFIDENCE = 0.98
    SOUND_VOLUME = 0.15
    SEARCH_ALL_MONITORS = False
    PAUSE_ON_CHOICE = False # Default OFF
    MISS_THRESHOLD = 50 # New Setting
    WINDOW_X = None
    WINDOW_Y = None

def load_config():
    if not os.path.exists(CONFIG_PATH):
        return
    config = configparser.ConfigParser()
    config.read(CONFIG_PATH)
    if 'Settings' in config:
        settings = config['Settings']
        Config.SKIP_CONFIDENCE = settings.getfloat('skipconfidence', Config.SKIP_CONFIDENCE)
        Config.CHOICE_CONFIDENCE = settings.getfloat('choiceconfidence', Config.CHOICE_CONFIDENCE)
        Config.CHECK_INTERVAL = settings.getfloat('checkinterval', Config.CHECK_INTERVAL)
        Config.SOUND_VOLUME = settings.getfloat('soundvolume', Config.SOUND_VOLUME)
        Config.SEARCH_ALL_MONITORS = settings.getboolean('searchallmonitors', Config.SEARCH_ALL_MONITORS)
        Config.PAUSE_ON_CHOICE = settings.getboolean('pauseonchoice', Config.PAUSE_ON_CHOICE)
        Config.MISS_THRESHOLD = settings.getint('missthreshold', Config.MISS_THRESHOLD)
        Config.HOTKEY = settings.get('hotkey', Config.HOTKEY)
        Config.RESET_HOTKEY = settings.get('resethotkey', Config.RESET_HOTKEY)
        Config.SETTINGS_HOTKEY = settings.get('settingshotkey', Config.SETTINGS_HOTKEY)
        Config.WINDOW_X = settings.getint('window_x', None)
        Config.WINDOW_Y = settings.getint('window_y', None)

def save_config():
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    config = configparser.ConfigParser()
    config['Settings'] = {
        'SkipConfidence': str(Config.SKIP_CONFIDENCE),
        'ChoiceConfidence': str(Config.CHOICE_CONFIDENCE),
        'CheckInterval': str(Config.CHECK_INTERVAL),
        'SoundVolume': str(Config.SOUND_VOLUME),
        'SearchAllMonitors': str(Config.SEARCH_ALL_MONITORS),
        'PauseOnChoice': str(Config.PAUSE_ON_CHOICE),
        'MissThreshold': str(Config.MISS_THRESHOLD),
        'Hotkey': str(Config.HOTKEY),
        'ResetHotkey': str(Config.RESET_HOTKEY),
        'SettingsHotkey': str(Config.SETTINGS_HOTKEY),
        'window_x': str(Config.WINDOW_X) if Config.WINDOW_X is not None else '',
        'window_y': str(Config.WINDOW_Y) if Config.WINDOW_Y is not None else ''
    }
    with open(CONFIG_PATH, 'w') as configfile:
        config.write(configfile)

# --- File Paths ---
ICON_APP_PATH = resource_path('genshin impact logo (pink diluc version).ico')
ICON_PATHS = [resource_path(f'{i}.png') for i in range(1, 7)] + [resource_path('genshin_dialog_icons.png')]
ICON_CHOICE_PATH = resource_path('ButtonNotSkipp.png')
SOUND_ENABLED_PATH = resource_path('first_Enabled.mp3')
SOUND_DISABLED_PATH = resource_path('two_disabled.mp3')
SOUND_CALIBRATING_PATH = resource_path('find_kalib.mp3')
SOUND_CALIBRATED_PATH = resource_path('Find_Done.mp3')

# --- Global Variables ---
mixer.init()
script_enabled = threading.Event()
calibrated_region = None
last_toggle_time = 0
COOLDOWN_SECONDS = 0.3
settings_window_instance = None
SETTINGS_WINDOW_CLOSE_REQUESTED = threading.Event()

def is_app_active():
    try:
        active_window = gw.getActiveWindow()
        if active_window:
            title = active_window.title
            if "Genshin Impact" in title or "Genshin Skipper" in title:
                return True
    except Exception:
        return False
    return False

def load_and_set_sounds():
    global sound_enabled, sound_disabled, sound_calibrating, sound_calibrated
    try:
        sound_enabled = mixer.Sound(SOUND_ENABLED_PATH)
        sound_disabled = mixer.Sound(SOUND_DISABLED_PATH)
        sound_calibrating = mixer.Sound(SOUND_CALIBRATING_PATH)
        sound_calibrated = mixer.Sound(SOUND_CALIBRATED_PATH)
        
        sound_enabled.set_volume(Config.SOUND_VOLUME)
        sound_disabled.set_volume(Config.SOUND_VOLUME)
        sound_calibrating.set_volume(Config.SOUND_VOLUME)
        sound_calibrated.set_volume(Config.SOUND_VOLUME)
    except Exception as e:
        print(f"ОШИБКА: Не удалось загрузить один из звуковых файлов: {e}")

def toggle_script():
    if not is_app_active(): return
    global last_toggle_time, calibrated_region
    current_time = time.time()
    if current_time - last_toggle_time < COOLDOWN_SECONDS: return
    last_toggle_time = current_time

    if script_enabled.is_set():
        script_enabled.clear()
        # Затираем текущую строку статуса поиска после выключения
        try:
            sys.stdout.write('\r' + ' ' * 120 + '\r')
            sys.stdout.flush()
        except Exception:
            pass
        # Лёгкий красный статус
        print("\n\033[38;2;220;20;60mВЫКЛЮЧЕН\033[0m")
        mixer.stop()
        sound_disabled.play()
    else:
        script_enabled.set()
        # Лёгкий зелёный статус
        print("\n\033[38;2;0;200;0mВКЛЮЧЕН\033[0m")
        sound_enabled.play()

def reset_calibration():
    if not is_app_active(): return
    global calibrated_region
    calibrated_region = None
    # Лёгкий красный
    print("\n\033[38;2;220;20;60mКАЛИБРОВКА СБРОШЕНА!\033[0m")
    mixer.stop()
    sound_enabled.play()
    time.sleep(0.15)
    sound_disabled.play()

def recognition_loop():
    global calibrated_region
    miss_counter = 0

    def load_template_with_mask(path):
        try:
            with open(path, "rb") as f:
                chunk = f.read()
            chunk_arr = numpy.frombuffer(chunk, dtype=numpy.uint8)
            template_rgba = cv2.imdecode(chunk_arr, cv2.IMREAD_UNCHANGED)
            if template_rgba is None or template_rgba.shape[2] != 4:
                print(f"ПРЕДУПРЕЖДЕНИЕ: Шаблон {os.path.basename(path)} не имеет альфа-канала (прозрачности) и будет пропущен.")
                return None, None
            bgr = template_rgba[:,:,:3]
            alpha = template_rgba[:,:,3]
            template_gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            return template_gray, alpha
        except FileNotFoundError:
            print(f"ПРЕДУПРЕЖДЕНИЕ: Файл шаблона не найден: {path}")
            return None, None
        except Exception as e:
            print(f"ПРЕДУПРЕЖДЕНИЕ: Ошибка при загрузке шаблона {path}: {e}")
            return None, None

    templates_with_masks = []
    for i, path in enumerate(ICON_PATHS):
        template, mask = load_template_with_mask(path)
        if template is not None:
            templates_with_masks.append((template, mask))
            

    choice_template, choice_mask = load_template_with_mask(ICON_CHOICE_PATH)
    if choice_template is not None:
        pass

    if not templates_with_masks:
        print("\n!!! ОШИБКА: Не загружено ни одного рабочего шаблона для СКИПА. Скрипт не может продолжить.")
        return

    # recolor existing line and move it one line down (prepend newline)
    print("\n\033[38;2;0;200;0mЦикл распознавания запущен...\033[0m")
    is_calibrating_sound_playing = False
    last_inf_warning_time = 0.0
    with mss.mss() as sct:
        while True:
            if not is_app_active():
                time.sleep(1)
                continue
            script_enabled.wait()
            try:
                monitor_to_grab = sct.monitors[0] if Config.SEARCH_ALL_MONITORS else sct.monitors[1]
                sct_img = sct.grab(monitor_to_grab)
                screenshot_np = numpy.array(sct_img)
                screenshot_gray = cv2.cvtColor(screenshot_np, cv2.COLOR_BGRA2GRAY)

                # --- ПРИОРИТЕТ 1: Поиск иконки ВЫБОРА ---
                choice_found = False
                if Config.PAUSE_ON_CHOICE and choice_template is not None:
                    h, w = screenshot_gray.shape
                    choice_area = screenshot_gray[h // 4 :, w // 2:]
                    
                    res = cv2.matchTemplate(choice_area, choice_template, cv2.TM_CCORR_NORMED, mask=choice_mask)
                    _minVal, maxVal, _minLoc, _maxLoc = cv2.minMaxLoc(res)

                    if maxVal >= Config.CHOICE_CONFIDENCE:
                        if not numpy.isfinite(maxVal):
                            now = time.time()
                            if now - last_inf_warning_time >= 1.0:
                                last_inf_warning_time = now
                                try:
                                    sys.stdout.write('\r' + ' ' * 120 + '\r')
                                    sys.stdout.flush()
                                except Exception:
                                    pass
                                print(f"{CSI}38;2;220;20;60mНЕ В ИГРЕ!{CSI}0m")
                            continue
                        print(f"Обнаружен ВЫБОР ДИАЛОГА (уверенность: {maxVal:.2f}). Ожидание...         ", end='\r')
                        choice_found = True
                        # Сбрасываем звук калибровки, если он играл
                        if is_calibrating_sound_playing:
                            sound_calibrating.stop()
                            is_calibrating_sound_playing = False
                
                if choice_found:
                    time.sleep(0.2) # Небольшая пауза, чтобы не грузить процессор
                    continue

                # --- ПРИОРИТЕТ 2: Поиск иконок СКИПА (только если выбор не найден) ---
                search_area = screenshot_gray
                search_msg = "на всем экране (калибровка)"
                offset_x, offset_y = 0, 0

                if calibrated_region:
                    # Обрезаем скриншот до быстрой области
                    x1 = calibrated_region['left'] - monitor_to_grab['left']
                    y1 = calibrated_region['top'] - monitor_to_grab['top']
                    x2 = x1 + calibrated_region['width']
                    y2 = y1 + calibrated_region['height']
                    search_area = screenshot_gray[y1:y2, x1:x2]
                    search_msg = "в быстрой области"
                    offset_x, offset_y = x1, y1

                if not calibrated_region and not is_calibrating_sound_playing:
                    sound_calibrating.play(loops=-1)
                    is_calibrating_sound_playing = True

                match_found_this_cycle = False
                best_overall_confidence = 0

                for idx, (template_skip, mask) in enumerate(templates_with_masks):
                    if template_skip.shape[0] > search_area.shape[0] or template_skip.shape[1] > search_area.shape[1]:
                        continue # Шаблон больше области поиска

                    res = cv2.matchTemplate(search_area, template_skip, cv2.TM_CCORR_NORMED, mask=mask)
                    _minVal, maxVal, _minLoc, _maxLoc = cv2.minMaxLoc(res)
                    
                    if maxVal > best_overall_confidence: best_overall_confidence = maxVal

                    if maxVal >= Config.SKIP_CONFIDENCE:
                        # Если метрика некорректная (inf/NaN) – очищаем строку и выводим предупреждение красным
                        if not numpy.isfinite(maxVal):
                            # rate-limit warning to 1/second
                            now = time.time()
                            if now - last_inf_warning_time >= 1.0:
                                last_inf_warning_time = now
                                try:
                                    sys.stdout.write('\r' + ' ' * 120 + '\r')
                                    sys.stdout.flush()
                                except Exception:
                                    pass
                                red_msg = f"{CSI}38;2;220;20;60mКалибровка завершена: НЕ В ИГРЕ!{CSI}0m"
                                print(red_msg)
                            continue

                        miss_counter = 0
                        print(f"Иконка скипа #{idx} найдена (уверенность: {maxVal:.2f}). Нажимаю '{Config.SPAM_KEY}'...", end='\r')
                        pydirectinput.press(Config.SPAM_KEY)

                        if not calibrated_region:
                            abs_x = monitor_to_grab["left"] + offset_x + _maxLoc[0]
                            abs_y = monitor_to_grab["top"] + offset_y + _maxLoc[1]
                            new_left = max(0, abs_x - 150)
                            new_top = max(0, abs_y - 100)
                            calibrated_region = {"top": new_top, "left": new_left, "width": 400, "height": 250}
                            if is_calibrating_sound_playing:
                                sound_calibrating.stop()
                                sound_calibrated.play()
                                is_calibrating_sound_playing = False
                            # Лёгкий зелёный
                            print(f"\n\033[38;2;0;200;0mКАЛИБРОВКА ЗАВЕРШЕНА УСПЕШНО!\033[0m")

                        match_found_this_cycle = True
                        time.sleep(0.1)
                        break

                if not match_found_this_cycle:
                    if not numpy.isfinite(best_overall_confidence) and "калибровка" in search_msg:
                        now = time.time()
                        if now - last_inf_warning_time >= 1.0:
                            last_inf_warning_time = now
                            try:
                                sys.stdout.write('\r' + ' ' * 120 + '\r')
                                sys.stdout.flush()
                            except Exception:
                                pass
                            print(f"{CSI}38;2;220;20;60mКалибровка завершена: НЕ В ИГРЕ!{CSI}0m")
                    else:
                        best_disp = best_overall_confidence if numpy.isfinite(best_overall_confidence) else 0.0
                        print(f"Поиск {search_msg}: лучшая уверенность {best_disp:.4f}, необходимо {Config.SKIP_CONFIDENCE:.2f}          ", end='\r')

            except Exception as e:
                print(f"\n!!! ОШИБКА в цикле: {e}")
                time.sleep(2)

            if not script_enabled.is_set(): 
                if is_calibrating_sound_playing:
                    sound_calibrating.stop()
                    is_calibrating_sound_playing = False
                continue
            time.sleep(Config.CHECK_INTERVAL)

def on_click(x, y, button, pressed):
    if not is_app_active(): return
    if pressed and button == mouse.Button.x1:
        if keyboard.is_pressed('ctrl'):
            reset_calibration()
        else:
            toggle_script()
    elif pressed and button == mouse.Button.x2:
        request_settings_window_toggle()

class ToolTip(customtkinter.CTkToplevel):
    def __init__(self, master, text, **kwargs):
        super().__init__(master, **kwargs)
        self.withdraw()
        self.overrideredirect(True)
        self.label = customtkinter.CTkLabel(self, text=text, corner_radius=6, fg_color=('#4A4A4A', '#3B3B3B'), text_color='#E0E0E0', wraplength=250, justify="left", font=("Arial", 10))
        self.label.pack(padx=1, pady=1)
        master.bind("<Enter>", self.show)
        master.bind("<Leave>", self.hide)
    def show(self, event):
        x = event.x_root + 20
        y = event.y_root + 10
        self.geometry(f"{x}+{y}")
        self.deiconify()
        self.attributes("-topmost", True)
    def hide(self, _):
        self.withdraw()

class SettingsWindow(customtkinter.CTk):
    def __init__(self):
        super().__init__()
        self.title("Настройки Genshin Skipper")
        if Config.WINDOW_X is not None and Config.WINDOW_Y is not None:
            self.geometry(f"+{Config.WINDOW_X}+{Config.WINDOW_Y}")
        self.attributes("-topmost", True)
        self.hotkey_recording_in_progress = False
        self.hotkey_info_for_update = None
        try:
            self.iconbitmap(ICON_APP_PATH)
        except Exception as e:
            print(f"Не удалось загрузить иконку окна: {e}")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.grid_columnconfigure(1, weight=1)
        self.q_confidence = customtkinter.CTkLabel(self, text="(?)", text_color="gray")
        self.q_confidence.grid(row=0, column=0, padx=(10,0), pady=(20, 5), sticky="w")
        self.label_confidence = customtkinter.CTkLabel(self, text="Уверенность поиска:")
        self.label_confidence.grid(row=0, column=1, padx=10, pady=(20, 5), sticky="w")
        self.slider_confidence = customtkinter.CTkSlider(self, from_=10, to=100, command=self.update_live_settings)
        self.slider_confidence.set(Config.SKIP_CONFIDENCE * 100)
        self.slider_confidence.grid(row=0, column=2, padx=20, pady=(20, 5), sticky="ew")
        self.label_confidence_val = customtkinter.CTkLabel(self, text=f"{int(Config.SKIP_CONFIDENCE*100)}%")
        self.label_confidence_val.grid(row=0, column=3, padx=10, pady=(20, 5), sticky="w")

        self.q_volume = customtkinter.CTkLabel(self, text="(?)", text_color="gray")
        self.q_volume.grid(row=1, column=0, padx=(10,0), pady=5, sticky="w")
        self.label_volume = customtkinter.CTkLabel(self, text="Громкость звуков:")
        self.label_volume.grid(row=1, column=1, padx=10, pady=5, sticky="w")
        self.slider_volume = customtkinter.CTkSlider(self, from_=0, to=100, command=self.update_live_settings)
        self.slider_volume.set(Config.SOUND_VOLUME * 100)
        self.slider_volume.grid(row=1, column=2, padx=10, pady=5, sticky="ew")
        self.label_volume_val = customtkinter.CTkLabel(self, text=f"{int(Config.SOUND_VOLUME*100)}%")
        self.label_volume_val.grid(row=1, column=3, padx=10, pady=5, sticky="w")
        self.q_interval = customtkinter.CTkLabel(self, text="(?)", text_color="gray")
        self.q_interval.grid(row=2, column=0, padx=(10,0), pady=5, sticky="w")
        self.label_interval = customtkinter.CTkLabel(self, text="Интервал проверки:")
        self.label_interval.grid(row=2, column=1, padx=10, pady=5, sticky="w")
        self.entry_interval = customtkinter.CTkEntry(self, placeholder_text=str(Config.CHECK_INTERVAL))
        self.entry_interval.grid(row=2, column=2, columnspan=2, padx=10, pady=5, sticky="ew")
        self.entry_interval.bind("<KeyRelease>", self.update_live_settings)
        
        self.q_monitors = customtkinter.CTkLabel(self, text="(?)" , text_color="gray")
        self.q_monitors.grid(row=5, column=0, padx=(10,0), pady=5, sticky="w")
        self.label_monitors = customtkinter.CTkLabel(self, text="Искать на всех мониторах:")
        self.label_monitors.grid(row=5, column=1, padx=10, pady=5, sticky="w")
        self.switch_monitors = customtkinter.CTkSwitch(self, text="", onvalue=True, offvalue=False, command=self.update_live_settings)
        self.switch_monitors.grid(row=5, column=2, padx=10, pady=5, sticky="w")
        if Config.SEARCH_ALL_MONITORS: self.switch_monitors.select()
        

        self.q_pause_choice = customtkinter.CTkLabel(self, text="(?)", text_color="gray")
        self.q_pause_choice.grid(row=3, column=0, padx=(10,0), pady=5, sticky="w")
        self.label_pause_choice = customtkinter.CTkLabel(self, text="Пауза при выборе ответа:")
        self.label_pause_choice.grid(row=3, column=1, padx=10, pady=5, sticky="w")
        self.switch_pause_choice = customtkinter.CTkSwitch(self, text="", onvalue=True, offvalue=False, command=self.update_live_settings)
        self.switch_pause_choice.grid(row=3, column=2, padx=10, pady=5, sticky="w")
        if Config.PAUSE_ON_CHOICE: self.switch_pause_choice.select()

        self.q_choice_conf = customtkinter.CTkLabel(self, text="(?)", text_color="gray")
        self.q_choice_conf.grid(row=4, column=0, padx=(10,0), pady=5, sticky="w")
        self.label_choice_conf = customtkinter.CTkLabel(self, text="Уверенность (выбор):")
        self.label_choice_conf.grid(row=4, column=1, padx=10, pady=5, sticky="w")
        self.slider_choice_conf = customtkinter.CTkSlider(self, from_=10, to=100, command=self.update_live_settings)
        self.slider_choice_conf.set(Config.CHOICE_CONFIDENCE * 100)
        self.slider_choice_conf.grid(row=4, column=2, padx=20, pady=5, sticky="ew")
        self.label_choice_conf_val = customtkinter.CTkLabel(self, text=f"{int(Config.CHOICE_CONFIDENCE*100)}%")
        self.label_choice_conf_val.grid(row=4, column=3, padx=10, pady=5, sticky="w")


        separator = customtkinter.CTkFrame(self, height=2, fg_color="gray25")
        separator.grid(row=6, column=0, columnspan=4, padx=20, pady=15, sticky="ew")
        self.new_hotkey = Config.HOTKEY
        self.new_reset_hotkey = Config.RESET_HOTKEY
        self.new_settings_hotkey = Config.SETTINGS_HOTKEY
        self.label_hotkey = customtkinter.CTkLabel(self, text="Вкл/Выкл:")
        self.label_hotkey.grid(row=7, column=1, padx=10, pady=(10, 0), sticky="w")
        self.button_hotkey = customtkinter.CTkButton(self, text=self.new_hotkey, command=lambda: self.record_hotkey('toggle', self.label_hotkey_status, self.button_hotkey))
        self.button_hotkey.grid(row=7, column=2, columnspan=2, padx=10, pady=(10, 0), sticky="ew")
        self.label_hotkey_status = customtkinter.CTkLabel(self, text="", text_color="gray", font=("Arial", 9))
        self.label_hotkey_status.grid(row=8, column=2, columnspan=2, padx=10, pady=0, sticky="n")
        self.label_reset_hotkey = customtkinter.CTkLabel(self, text="Сброс калибровки:")
        self.label_reset_hotkey.grid(row=9, column=1, padx=10, pady=(2, 0), sticky="w")
        self.button_reset_hotkey = customtkinter.CTkButton(self, text=self.new_reset_hotkey, command=lambda: self.record_hotkey('reset', self.label_reset_hotkey_status, self.button_reset_hotkey))
        self.button_reset_hotkey.grid(row=9, column=2, columnspan=2, padx=10, pady=(2, 0), sticky="ew")
        self.label_reset_hotkey_status = customtkinter.CTkLabel(self, text="", text_color="gray", font=("Arial", 9))
        self.label_reset_hotkey_status.grid(row=10, column=2, columnspan=2, padx=10, pady=0, sticky="n")
        self.label_settings_hotkey = customtkinter.CTkLabel(self, text="Настройки:")
        self.label_settings_hotkey.grid(row=11, column=1, padx=10, pady=(2, 0), sticky="w")
        self.button_settings_hotkey = customtkinter.CTkButton(self, text=self.new_settings_hotkey, command=lambda: self.record_hotkey('settings', self.label_settings_hotkey_status, self.button_settings_hotkey))
        self.button_settings_hotkey.grid(row=11, column=2, columnspan=2, padx=10, pady=(2, 0), sticky="ew")
        self.label_settings_hotkey_status = customtkinter.CTkLabel(self, text="", text_color="gray", font=("Arial", 9))
        self.label_settings_hotkey_status.grid(row=12, column=2, columnspan=2, padx=10, pady=0, sticky="n")
        self.button_reset_defaults = customtkinter.CTkButton(self, text="Сбросить бинды", command=self.reset_hotkeys_to_default)
        self.button_reset_defaults.grid(row=13, column=1, columnspan=2, padx=80, pady=(15, 10), sticky="ew")
        self.button_apply = customtkinter.CTkButton(self, text="Применить и сохранить", command=self.apply_and_save_settings, fg_color="#4A9A62", hover_color="#3B7A4F")
        self.button_apply.grid(row=14, column=0, columnspan=4, padx=20, pady=(10, 10), sticky="ew")
        ToolTip(self.q_confidence, "Точность поиска иконки диалога. Слишком высокая может её пропускать, слишком низкая может приводить к ошибкам.\nРекомендуемый %: 97-99")
        ToolTip(self.q_volume, "Громкость звуковых уведомлений программы.")
        ToolTip(self.q_interval, "Пауза между попытками найти диалог. Для слабых ПК рекомендуется 0.05, чтобы снизить нагрузку.")
        ToolTip(self.q_monitors, "Включает поиск иконки на всех подключенных мониторах. Полезно, если игра запущена не на основном экране.")
        ToolTip(self.q_pause_choice, "Если включено, скрипт будет останавливаться, когда в диалоге появляется выбор ответа, и ждать вашего действия.\nНиже настройка этого параметра")
        ToolTip(self.q_choice_conf, "Рекомендуемый %: 97-99")
        
        self.check_for_close_request()

    

    def check_for_close_request(self):
        if SETTINGS_WINDOW_CLOSE_REQUESTED.is_set():
            SETTINGS_WINDOW_CLOSE_REQUESTED.clear()
            self.on_closing()
            return
        self.after(100, self.check_for_close_request)

    def update_live_settings(self, event=None):
        self.label_confidence_val.configure(text=f"{int(self.slider_confidence.get())}%")
        if hasattr(self, 'slider_choice_conf'):
            self.label_choice_conf_val.configure(text=f"{int(self.slider_choice_conf.get())}%")
        self.label_volume_val.configure(text=f"{int(self.slider_volume.get())}%")
        Config.SKIP_CONFIDENCE = self.slider_confidence.get() / 100.0
        if hasattr(self, 'slider_choice_conf'):
            Config.CHOICE_CONFIDENCE = self.slider_choice_conf.get() / 100.0
        Config.SOUND_VOLUME = self.slider_volume.get() / 100.0
        Config.SEARCH_ALL_MONITORS = self.switch_monitors.get()
        Config.PAUSE_ON_CHOICE = self.switch_pause_choice.get()
        try:
            inter_str = self.entry_interval.get()
            if inter_str: Config.CHECK_INTERVAL = float(inter_str)
            
            
        except (ValueError, TypeError):
            pass
        load_and_set_sounds()

    def on_closing(self):
        global settings_window_instance
        if self.hotkey_recording_in_progress:
            self.unbind("<KeyPress>")
            self.hotkey_recording_in_progress = False
        
        Config.WINDOW_X = self.winfo_x()
        Config.WINDOW_Y = self.winfo_y()
        save_config()

        settings_window_instance = None
        self.destroy()

    def reset_hotkeys_to_default(self):
        self.new_hotkey = 'f9'
        self.new_reset_hotkey = 'ctrl+f9'
        self.new_settings_hotkey = 'ctrl+f10'
        self.button_hotkey.configure(text=self.new_hotkey)
        self.button_reset_hotkey.configure(text=self.new_reset_hotkey)
        self.button_settings_hotkey.configure(text=self.new_settings_hotkey)

    def on_key_press_for_recording(self, event):
        if event.keysym in ('Control_L', 'Control_R', 'Alt_L', 'Alt_R', 'Shift_L', 'Shift_R', 'Caps_Lock'):
            return
        self.unbind("<KeyPress>")
        parts = []
        if event.state & 0x4: parts.append('ctrl')
        if event.state & 0x20000: parts.append('alt')
        if event.state & 0x1: parts.append('shift')
        key_name = event.keysym.lower()
        if "f" in key_name and len(key_name) > 1:
             pass
        else:
            key_name = key_name.split('_')[0]
        parts.append(key_name)
        hotkey = '+'.join(parts)
        info = self.hotkey_info_for_update
        key_type = info['key_type']
        button = info['button']
        if key_type == 'toggle': self.new_hotkey = hotkey
        elif key_type == 'reset': self.new_reset_hotkey = hotkey
        elif key_type == 'settings': self.new_settings_hotkey = hotkey
        button.configure(text=hotkey)
        info['status_label'].configure(text="")
        self.hotkey_recording_in_progress = False
        self.hotkey_info_for_update = None
        self.attributes("-topmost", True)
        self.focus()

    def record_hotkey(self, key_type, status_label, button):
        if self.hotkey_recording_in_progress:
            return
        self.hotkey_recording_in_progress = True
        self.hotkey_info_for_update = {'key_type': key_type, 'status_label': status_label, 'button': button}
        status_label.configure(text="нажмите клавишу/комбинацию...")
        self.attributes("-topmost", False)
        self.bind("<KeyPress>", self.on_key_press_for_recording)

    def apply_and_save_settings(self):
        if self.hotkey_recording_in_progress:
            print("Нельзя применить настройки во время записи горячей клавиши.")
            return
        if Config.HOTKEY != self.new_hotkey:
            keyboard.remove_hotkey(Config.HOTKEY)
            keyboard.add_hotkey(self.new_hotkey, toggle_script)
            Config.HOTKEY = self.new_hotkey
        if Config.RESET_HOTKEY != self.new_reset_hotkey:
            keyboard.remove_hotkey(Config.RESET_HOTKEY)
            keyboard.add_hotkey(self.new_reset_hotkey, reset_calibration)
            Config.RESET_HOTKEY = self.new_reset_hotkey
        if Config.SETTINGS_HOTKEY != self.new_settings_hotkey:
            keyboard.remove_hotkey(Config.SETTINGS_HOTKEY)
            keyboard.add_hotkey(self.new_settings_hotkey, request_settings_window_toggle)
            Config.SETTINGS_HOTKEY = self.new_settings_hotkey
        self.update_live_settings()
        save_config()
        print("\n--- Настройки применены и сохранены ---")

def request_settings_window_toggle():
    global settings_window_instance
    if settings_window_instance is not None and settings_window_instance.winfo_exists():
        SETTINGS_WINDOW_CLOSE_REQUESTED.set()
    else:
        def run_settings_gui():
            global settings_window_instance
            SETTINGS_WINDOW_CLOSE_REQUESTED.clear()
            settings_window_instance = SettingsWindow()
            settings_window_instance.mainloop()
        
        gui_thread = threading.Thread(target=run_settings_gui, daemon=True)
        gui_thread.start()

if __name__ == "__main__":
    load_config()
    load_and_set_sounds()

    os.system(f"title Genshin Skipper v4.9")
    print_start_banner()

    # silent banner removed
    
    keyboard.add_hotkey(Config.HOTKEY, toggle_script)
    keyboard.add_hotkey(Config.RESET_HOTKEY, reset_calibration)
    keyboard.add_hotkey(Config.SETTINGS_HOTKEY, request_settings_window_toggle)
    

    pydirectinput.PAUSE = 0
    main_thread = threading.Thread(target=recognition_loop, daemon=True)
    main_thread.start()

    mouse_listener = mouse.Listener(on_click=on_click)
    mouse_listener.start()
    

    
    while True:
        time.sleep(1)