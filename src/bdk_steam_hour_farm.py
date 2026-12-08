#!/usr/bin/env python3
"""
BDK Steam Hour Farm - native Linux (and Windows) port.

For every AppID it spawns a child process that sets SteamAppId, calls
SteamAPI_Init() and keeps running RunCallbacks(), so Steam believes the game
is open and counts the playtime.

Usage:
  ./bdk_steam_hour_farm.py                 # opens the GUI (tkinter)
  ./bdk_steam_hour_farm.py 730 440 570     # terminal mode, Ctrl+C to stop

Requirements:
  - Steam running and logged in
  - python3 (+ python3-tk for the GUI)
  - the 64-bit Steam API library (libsteam_api.so on Linux, steam_api64.dll on
    Windows). Many Steam games ship a copy and the app searches your Steam
    libraries for it. Or set STEAM_API_LIB=/path/to/the/library

Made by vortexESKK - vibecoded.
"""
import argparse
import ctypes
import json
import os
import re
import signal
import subprocess
import sys
import time

VERSION = "1.1.0"
APP_ID = "bdk-steam-hour-farm"
AUTHOR = "vortexESKK"
REPO_URL = "https://github.com/vortexESKK/bdk-steam-hour-farm"

IS_WINDOWS = sys.platform.startswith("win")
FROZEN = bool(getattr(sys, "frozen", False))  # PyInstaller build
HERE = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
EXE_DIR = os.path.dirname(os.path.abspath(sys.executable)) if FROZEN else HERE
STEAM_LIB_NAME = "steam_api64.dll" if IS_WINDOWS else "libsteam_api.so"
NO_WINDOW = {"creationflags": subprocess.CREATE_NO_WINDOW} if IS_WINDOWS else {}

EXIT_INIT_FAILED = 2
EXIT_LIB_FAILED = 3


def _dirs():
    home = os.path.expanduser("~")
    if IS_WINDOWS:
        roaming = os.environ.get("APPDATA") or home
        local = os.environ.get("LOCALAPPDATA") or roaming
        return (os.path.join(local, APP_ID),      # state (logs)
                os.path.join(roaming, APP_ID),    # config
                os.path.join(roaming, APP_ID))    # data
    return (os.path.join(os.environ.get("XDG_STATE_HOME") or home + "/.local/state", APP_ID),
            os.path.join(os.environ.get("XDG_CONFIG_HOME") or home + "/.config", APP_ID),
            os.path.join(os.environ.get("XDG_DATA_HOME") or home + "/.local/share", APP_ID))


STATE_DIR, CONFIG_DIR, DATA_DIR = _dirs()
try:
    os.makedirs(STATE_DIR, exist_ok=True)
except OSError:
    pass
LOG_FILE = os.path.join(STATE_DIR, "steam_idle_manager.log")
IDS_FILE = os.path.join(CONFIG_DIR, "appids.txt")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")


# --------------------------------------------------------------------------
# Translations
# --------------------------------------------------------------------------
LANGS = {  # code -> name shown in the language picker (always in its own language)
    "en": "English",
    "zh": "简体中文",
    "ja": "日本語",
    "pt_BR": "Português (Brasil)",
    "fr": "Français",
    "de": "Deutsch",
    "ru": "Русский",
    "it": "Italiano",
    "es": "Español",
}

STRINGS = {
    "en": {
        "appids_label": "AppIDs (one per line, press Enter to add another):",
        "start": "Start",
        "stop_all": "Stop all",
        "col_appid": "AppID",
        "col_status": "Status",
        "col_time": "Time",
        "st_running": "running",
        "st_failed": "failed: {msg}",
        "err_init": "SteamAPI_Init() failed (is Steam running? do you own this game?)",
        "err_lib": "Could not load the Steam API library",
        "err_exit": "exited with code {rc}",
        "warn_title": "Warning",
        "no_ids": "Enter at least one game ID.",
        "nosteam_title": "Steam not detected",
        "nosteam_msg": "Steam doesn't seem to be running.\nContinue anyway?",
        "settings_title": "Settings",
        "language": "Language",
        "credits": "Credits",
        "made_by": "Made by {author}",
        "vibecoded": "Vibecoded: built with AI assistance.",
        "disclaimer": "Independent project, not affiliated with Valve. Use at your own risk.",
        "version": "Version {v}",
        "close": "Close",
        "github": "Open GitHub page",
        "lib_missing": "Steam API library ({lib}) not found.\nCopy one from any Steam game (or the Steamworks SDK) next to the app, or set STEAM_API_LIB / use --lib.",
        "cli_nosteam": "WARNING: Steam doesn't seem to be running.",
        "cli_stop": "Ctrl+C to stop",
    },
    "zh": {
        "appids_label": "AppID(每行一个,按 Enter 添加下一个):",
        "start": "开始",
        "stop_all": "全部停止",
        "col_appid": "AppID",
        "col_status": "状态",
        "col_time": "时间",
        "st_running": "运行中",
        "st_failed": "失败:{msg}",
        "err_init": "SteamAPI_Init() 失败(Steam 是否已运行?你是否拥有该游戏?)",
        "err_lib": "无法加载 Steam API 库",
        "err_exit": "已退出,代码 {rc}",
        "warn_title": "警告",
        "no_ids": "请至少输入一个游戏 ID。",
        "nosteam_title": "未检测到 Steam",
        "nosteam_msg": "Steam 似乎没有运行。\n仍要继续吗?",
        "settings_title": "设置",
        "language": "语言",
        "credits": "制作信息",
        "made_by": "作者:{author}",
        "vibecoded": "Vibecoded:由 AI 辅助开发。",
        "disclaimer": "独立项目,与 Valve 无关。使用风险自负。",
        "version": "版本 {v}",
        "close": "关闭",
        "github": "打开 GitHub 页面",
        "lib_missing": "未找到 Steam API 库({lib})。\n请从任意 Steam 游戏(或 Steamworks SDK)中复制一份放到程序旁边,或设置 STEAM_API_LIB / 使用 --lib。",
        "cli_nosteam": "警告:Steam 似乎没有运行。",
        "cli_stop": "按 Ctrl+C 停止",
    },
    "ja": {
        "appids_label": "AppID(1行に1つ、Enterで次を追加):",
        "start": "開始",
        "stop_all": "すべて停止",
        "col_appid": "AppID",
        "col_status": "状態",
        "col_time": "時間",
        "st_running": "実行中",
        "st_failed": "失敗: {msg}",
        "err_init": "SteamAPI_Init() に失敗しました(Steam は起動していますか?そのゲームを所有していますか?)",
        "err_lib": "Steam API ライブラリを読み込めませんでした",
        "err_exit": "終了コード {rc} で終了しました",
        "warn_title": "警告",
        "no_ids": "ゲーム ID を少なくとも 1 つ入力してください。",
        "nosteam_title": "Steam が見つかりません",
        "nosteam_msg": "Steam が起動していないようです。\nそれでも続行しますか?",
        "settings_title": "設定",
        "language": "言語",
        "credits": "クレジット",
        "made_by": "制作: {author}",
        "vibecoded": "Vibecoded:AI の支援で作られました。",
        "disclaimer": "非公式の独立プロジェクトで、Valve とは無関係です。自己責任でご利用ください。",
        "version": "バージョン {v}",
        "close": "閉じる",
        "github": "GitHub ページを開く",
        "lib_missing": "Steam API ライブラリ({lib})が見つかりません。\n任意の Steam ゲーム(または Steamworks SDK)からコピーしてアプリの隣に置くか、STEAM_API_LIB を設定するか --lib を使ってください。",
        "cli_nosteam": "警告: Steam が起動していないようです。",
        "cli_stop": "Ctrl+C で停止",
    },
    "pt_BR": {
        "appids_label": "AppIDs (um por linha, Enter para adicionar outro):",
        "start": "Iniciar",
        "stop_all": "Parar tudo",
        "col_appid": "AppID",
        "col_status": "Status",
        "col_time": "Tempo",
        "st_running": "rodando",
        "st_failed": "falhou: {msg}",
        "err_init": "SteamAPI_Init() falhou (Steam aberta? você possui o jogo?)",
        "err_lib": "Não foi possível carregar a biblioteca da Steam API",
        "err_exit": "saiu com código {rc}",
        "warn_title": "Aviso",
        "no_ids": "Digite pelo menos um ID de jogo.",
        "nosteam_title": "Steam não detectada",
        "nosteam_msg": "A Steam não parece estar rodando.\nDeseja continuar mesmo assim?",
        "settings_title": "Configurações",
        "language": "Idioma",
        "credits": "Créditos",
        "made_by": "Feito por {author}",
        "vibecoded": "Vibecoded: feito com ajuda de IA.",
        "disclaimer": "Projeto independente, sem ligação com a Valve. Use por sua conta e risco.",
        "version": "Versão {v}",
        "close": "Fechar",
        "github": "Abrir página no GitHub",
        "lib_missing": "Biblioteca da Steam API ({lib}) não encontrada.\nCopie uma de qualquer jogo da Steam (ou do Steamworks SDK) para junto do app, ou defina STEAM_API_LIB / use --lib.",
        "cli_nosteam": "AVISO: a Steam não parece estar rodando.",
        "cli_stop": "Ctrl+C para parar",
    },
    "fr": {
        "appids_label": "AppIDs (un par ligne, Entrée pour en ajouter un autre) :",
        "start": "Démarrer",
        "stop_all": "Tout arrêter",
        "col_appid": "AppID",
        "col_status": "Statut",
        "col_time": "Durée",
        "st_running": "en cours",
        "st_failed": "échec : {msg}",
        "err_init": "Échec de SteamAPI_Init() (Steam est-il lancé ? possédez-vous ce jeu ?)",
        "err_lib": "Impossible de charger la bibliothèque Steam API",
        "err_exit": "arrêt avec le code {rc}",
        "warn_title": "Attention",
        "no_ids": "Saisissez au moins un ID de jeu.",
        "nosteam_title": "Steam non détecté",
        "nosteam_msg": "Steam ne semble pas être lancé.\nContinuer quand même ?",
        "settings_title": "Paramètres",
        "language": "Langue",
        "credits": "Crédits",
        "made_by": "Créé par {author}",
        "vibecoded": "Vibecoded : réalisé avec l'aide d'une IA.",
        "disclaimer": "Projet indépendant, non affilié à Valve. À utiliser à vos risques et périls.",
        "version": "Version {v}",
        "close": "Fermer",
        "github": "Ouvrir la page GitHub",
        "lib_missing": "Bibliothèque Steam API ({lib}) introuvable.\nCopiez-en une depuis n'importe quel jeu Steam (ou le SDK Steamworks) à côté de l'application, ou définissez STEAM_API_LIB / utilisez --lib.",
        "cli_nosteam": "ATTENTION : Steam ne semble pas être lancé.",
        "cli_stop": "Ctrl+C pour arrêter",
    },
    "de": {
        "appids_label": "AppIDs (eine pro Zeile, Enter für die nächste):",
        "start": "Starten",
        "stop_all": "Alle stoppen",
        "col_appid": "AppID",
        "col_status": "Status",
        "col_time": "Zeit",
        "st_running": "läuft",
        "st_failed": "fehlgeschlagen: {msg}",
        "err_init": "SteamAPI_Init() fehlgeschlagen (läuft Steam? besitzt du das Spiel?)",
        "err_lib": "Steam-API-Bibliothek konnte nicht geladen werden",
        "err_exit": "beendet mit Code {rc}",
        "warn_title": "Warnung",
        "no_ids": "Gib mindestens eine Spiel-ID ein.",
        "nosteam_title": "Steam nicht erkannt",
        "nosteam_msg": "Steam scheint nicht zu laufen.\nTrotzdem fortfahren?",
        "settings_title": "Einstellungen",
        "language": "Sprache",
        "credits": "Credits",
        "made_by": "Erstellt von {author}",
        "vibecoded": "Vibecoded: mit KI-Unterstützung entwickelt.",
        "disclaimer": "Unabhängiges Projekt, nicht mit Valve verbunden. Nutzung auf eigene Gefahr.",
        "version": "Version {v}",
        "close": "Schließen",
        "github": "GitHub-Seite öffnen",
        "lib_missing": "Steam-API-Bibliothek ({lib}) nicht gefunden.\nKopiere sie aus einem beliebigen Steam-Spiel (oder dem Steamworks SDK) neben die App oder setze STEAM_API_LIB / nutze --lib.",
        "cli_nosteam": "WARNUNG: Steam scheint nicht zu laufen.",
        "cli_stop": "Strg+C zum Beenden",
    },
    "ru": {
        "appids_label": "AppID (по одному на строку, Enter — добавить следующий):",
        "start": "Запустить",
        "stop_all": "Остановить всё",
        "col_appid": "AppID",
        "col_status": "Статус",
        "col_time": "Время",
        "st_running": "работает",
        "st_failed": "ошибка: {msg}",
        "err_init": "Не удалось выполнить SteamAPI_Init() (Steam запущен? игра есть в вашей библиотеке?)",
        "err_lib": "Не удалось загрузить библиотеку Steam API",
        "err_exit": "завершено с кодом {rc}",
        "warn_title": "Внимание",
        "no_ids": "Введите хотя бы один ID игры.",
        "nosteam_title": "Steam не обнаружен",
        "nosteam_msg": "Похоже, Steam не запущен.\nВсё равно продолжить?",
        "settings_title": "Настройки",
        "language": "Язык",
        "credits": "Авторы",
        "made_by": "Автор: {author}",
        "vibecoded": "Vibecoded: создано с помощью ИИ.",
        "disclaimer": "Независимый проект, не связан с Valve. Используйте на свой риск.",
        "version": "Версия {v}",
        "close": "Закрыть",
        "github": "Открыть страницу GitHub",
        "lib_missing": "Библиотека Steam API ({lib}) не найдена.\nСкопируйте её из любой игры Steam (или из Steamworks SDK) рядом с приложением либо задайте STEAM_API_LIB / используйте --lib.",
        "cli_nosteam": "ВНИМАНИЕ: похоже, Steam не запущен.",
        "cli_stop": "Ctrl+C — остановить",
    },
    "it": {
        "appids_label": "AppID (uno per riga, Invio per aggiungerne un altro):",
        "start": "Avvia",
        "stop_all": "Ferma tutto",
        "col_appid": "AppID",
        "col_status": "Stato",
        "col_time": "Tempo",
        "st_running": "in esecuzione",
        "st_failed": "errore: {msg}",
        "err_init": "SteamAPI_Init() non riuscita (Steam è aperto? possiedi il gioco?)",
        "err_lib": "Impossibile caricare la libreria Steam API",
        "err_exit": "terminato con codice {rc}",
        "warn_title": "Attenzione",
        "no_ids": "Inserisci almeno un ID di gioco.",
        "nosteam_title": "Steam non rilevato",
        "nosteam_msg": "Steam non sembra essere in esecuzione.\nContinuare comunque?",
        "settings_title": "Impostazioni",
        "language": "Lingua",
        "credits": "Crediti",
        "made_by": "Creato da {author}",
        "vibecoded": "Vibecoded: realizzato con l'aiuto dell'IA.",
        "disclaimer": "Progetto indipendente, non affiliato a Valve. Usalo a tuo rischio.",
        "version": "Versione {v}",
        "close": "Chiudi",
        "github": "Apri la pagina GitHub",
        "lib_missing": "Libreria Steam API ({lib}) non trovata.\nCopiane una da qualsiasi gioco Steam (o dallo Steamworks SDK) accanto all'app, oppure imposta STEAM_API_LIB / usa --lib.",
        "cli_nosteam": "ATTENZIONE: Steam non sembra essere in esecuzione.",
        "cli_stop": "Ctrl+C per fermare",
    },
    "es": {
        "appids_label": "AppIDs (uno por línea, Enter para añadir otro):",
        "start": "Iniciar",
        "stop_all": "Detener todo",
        "col_appid": "AppID",
        "col_status": "Estado",
        "col_time": "Tiempo",
        "st_running": "en ejecución",
        "st_failed": "falló: {msg}",
        "err_init": "SteamAPI_Init() falló (¿Steam está abierto? ¿tienes el juego?)",
        "err_lib": "No se pudo cargar la biblioteca de la API de Steam",
        "err_exit": "terminó con código {rc}",
        "warn_title": "Aviso",
        "no_ids": "Introduce al menos un ID de juego.",
        "nosteam_title": "Steam no detectado",
        "nosteam_msg": "Steam no parece estar en ejecución.\n¿Continuar de todos modos?",
        "settings_title": "Configuración",
        "language": "Idioma",
        "credits": "Créditos",
        "made_by": "Hecho por {author}",
        "vibecoded": "Vibecoded: creado con ayuda de IA.",
        "disclaimer": "Proyecto independiente, sin relación con Valve. Úsalo bajo tu propia responsabilidad.",
        "version": "Versión {v}",
        "close": "Cerrar",
        "github": "Abrir página de GitHub",
        "lib_missing": "No se encontró la biblioteca de la API de Steam ({lib}).\nCopia una de cualquier juego de Steam (o del SDK de Steamworks) junto a la aplicación, o define STEAM_API_LIB / usa --lib.",
        "cli_nosteam": "AVISO: Steam no parece estar en ejecución.",
        "cli_stop": "Ctrl+C para detener",
    },
}

_lang = ["en"]


def t(key, **kw):
    s = STRINGS.get(_lang[0], {}).get(key) or STRINGS["en"][key]
    return s.format(**kw) if kw else s


def set_language(code):
    _lang[0] = code if code in LANGS else "en"


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(**changes):
    data = load_settings()
    data.update(changes)
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


_PREFIX_TO_LANG = {"pt": "pt_BR", "zh": "zh", "ja": "ja", "fr": "fr",
                   "de": "de", "ru": "ru", "it": "it", "es": "es", "en": "en"}
_WIN_PRIMARY_LANGID = {0x16: "pt_BR", 0x04: "zh", 0x11: "ja", 0x0C: "fr",
                       0x07: "de", 0x19: "ru", 0x10: "it", 0x0A: "es"}


def detect_language():
    """Saved choice first, then the system language, then English."""
    saved = load_settings().get("language")
    if saved in LANGS:
        return saved
    if IS_WINDOWS:
        try:
            langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return _WIN_PRIMARY_LANGID.get(langid & 0x3FF, "en")
        except Exception:
            return "en"
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        val = (os.environ.get(var) or "").strip().lower()
        if val and val not in ("c", "posix"):
            return _PREFIX_TO_LANG.get(re.split(r"[_.@:-]", val)[0], "en")
    return "en"


# --------------------------------------------------------------------------
# Saved AppIDs, logging
# --------------------------------------------------------------------------
def parse_ids(text):
    return [i for i in re.split(r"[\s,;]+", text.strip()) if i.isdigit()]


def load_saved_ids():
    try:
        with open(IDS_FILE, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def save_ids(text):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(IDS_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(parse_ids(text)) + "\n")
    except OSError:
        pass


def log(msg, level="INFO"):
    line = "%s - [%s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), level, msg)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass
    return line


def eprint(msg):
    """stderr can be None in windowed (no console) builds."""
    try:
        sys.stderr.write(msg + "\n")
        sys.stderr.flush()
    except Exception:
        pass


# --------------------------------------------------------------------------
# Locating the Steam API library
# --------------------------------------------------------------------------
def steam_roots():
    home = os.path.expanduser("~")
    if IS_WINDOWS:
        roots = []
        try:
            import winreg
            for hive, sub, val in (
                    (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")):
                try:
                    with winreg.OpenKey(hive, sub) as k:
                        roots.append(winreg.QueryValueEx(k, val)[0])
                except OSError:
                    pass
        except ImportError:
            pass
        roots += [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"]
    else:
        roots = [
            os.path.join(home, ".local/share/Steam"),
            os.path.join(home, ".steam/steam"),
            os.path.join(home, ".steam/root"),
            os.path.join(home, ".var/app/com.valvesoftware.Steam/.local/share/Steam"),
            os.path.join(home, "snap/steam/common/.local/share/Steam"),
        ]
    libs = []
    for r in roots:
        vdf = os.path.join(r, "steamapps", "libraryfolders.vdf")
        if os.path.isfile(vdf):
            try:
                with open(vdf, encoding="utf-8", errors="ignore") as f:
                    libs += [p.replace("\\\\", "\\")
                             for p in re.findall(r'"path"\s+"([^"]+)"', f.read())]
            except OSError:
                pass
    seen, out = set(), []
    for p in roots + libs:
        rp = os.path.realpath(p)
        if rp not in seen and os.path.isdir(rp):
            seen.add(rp)
            out.append(rp)
    return out


def is_64bit_lib(path):
    try:
        with open(path, "rb") as f:
            h = f.read(4096)
    except OSError:
        return False
    if IS_WINDOWS:  # PE header, machine type x86-64
        if h[:2] != b"MZ" or len(h) < 0x40:
            return False
        off = int.from_bytes(h[0x3C:0x40], "little")
        return h[off:off + 4] == b"PE\0\0" and h[off + 4:off + 6] == b"\x64\x86"
    return h[:4] == b"\x7fELF" and h[4:5] == b"\x02"  # ELF64


def find_steam_api(explicit=None):
    cands = [explicit, os.environ.get("STEAM_API_LIB"),
             os.path.join(DATA_DIR, STEAM_LIB_NAME),
             os.path.join(EXE_DIR, STEAM_LIB_NAME),
             os.path.join(HERE, STEAM_LIB_NAME)]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    for root in steam_roots():
        common = os.path.join(root, "steamapps", "common")
        if not os.path.isdir(common):
            continue
        base_depth = common.count(os.sep)
        for dp, dn, fn in os.walk(common):
            if dp.count(os.sep) - base_depth >= 5:
                dn[:] = []
            if STEAM_LIB_NAME in fn:
                path = os.path.join(dp, STEAM_LIB_NAME)
                if is_64bit_lib(path):
                    return path
    return None


def steam_running():
    try:
        if IS_WINDOWS:
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq steam.exe", "/NH"],
                                 capture_output=True, text=True, **NO_WINDOW).stdout
            return "steam.exe" in out.lower()
        return subprocess.run(["pgrep", "-x", "steam"],
                              capture_output=True).returncode == 0
    except OSError:
        return True  # cannot check, assume it is


# --------------------------------------------------------------------------
# Child process: one per AppID
# --------------------------------------------------------------------------
def run_child(appid, lib):
    os.environ["SteamAppId"] = str(appid)
    os.environ["SteamGameId"] = str(appid)
    stop = {"v": False}
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, lambda *_: stop.update(v=True))
        except (ValueError, OSError):
            pass
    try:
        api = ctypes.CDLL(lib)
    except OSError as e:
        eprint("Failed to load %s: %s" % (lib, e))
        return EXIT_LIB_FAILED
    ok = False
    if hasattr(api, "SteamAPI_Init"):
        api.SteamAPI_Init.restype = ctypes.c_bool
        ok = api.SteamAPI_Init()
    elif hasattr(api, "SteamAPI_InitFlat"):
        buf = ctypes.create_string_buffer(1024)
        api.SteamAPI_InitFlat.restype = ctypes.c_int
        ok = api.SteamAPI_InitFlat(buf) == 0
        if not ok:
            eprint(buf.value.decode(errors="ignore"))
    if not ok:
        eprint("SteamAPI_Init() failed for AppID %s (is Steam running? do you own the game?)" % appid)
        return EXIT_INIT_FAILED
    while not stop["v"]:
        api.SteamAPI_RunCallbacks()
        time.sleep(0.1)
    api.SteamAPI_Shutdown()
    return 0


# --------------------------------------------------------------------------
# Manager
# --------------------------------------------------------------------------
class Farm:
    def __init__(self, lib):
        self.lib = lib
        self.procs = {}   # appid -> (Popen, start_time)
        self.failed = {}  # appid -> exit code

    def start(self, appid):
        appid = str(appid)
        if appid in self.procs and self.procs[appid][0].poll() is None:
            return
        self.failed.pop(appid, None)
        cmd = [sys.executable] + ([] if FROZEN else [os.path.abspath(__file__)])
        cmd += ["--child", appid, "--lib", self.lib]
        p = subprocess.Popen(cmd, cwd=EXE_DIR, stderr=subprocess.PIPE,
                             stdout=subprocess.DEVNULL, **NO_WINDOW)
        self.procs[appid] = (p, time.time())
        log("Started AppID %s (PID %d)" % (appid, p.pid))

    def stop(self, appid):
        appid = str(appid)
        item = self.procs.pop(appid, None)
        if item:
            p = item[0]
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(3)
                except subprocess.TimeoutExpired:
                    p.kill()
            log("Stopped AppID %s" % appid)

    def stop_all(self):
        for a in list(self.procs):
            self.stop(a)

    def status(self):
        """-> list of (appid, rc, seconds); rc is None while running, else the exit code."""
        rows = []
        for appid, (p, t0) in list(self.procs.items()):
            rc = p.poll()
            if rc is None:
                rows.append((appid, None, int(time.time() - t0)))
            else:
                err = (p.stderr.read() or b"").decode(errors="ignore").strip()
                self.failed[appid] = rc
                log("AppID %s ended with code %s %s" % (appid, rc, err), "ERROR")
                del self.procs[appid]
        for appid, rc in self.failed.items():
            rows.append((appid, rc, 0))
        return rows


def state_text(rc):
    if rc is None:
        return t("st_running")
    if rc == EXIT_INIT_FAILED:
        msg = t("err_init")
    elif rc == EXIT_LIB_FAILED:
        msg = t("err_lib")
    else:
        msg = t("err_exit", rc=rc)
    return t("st_failed", msg=msg)


def fmt(sec):
    return "%02d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)


# --------------------------------------------------------------------------
# Terminal mode
# --------------------------------------------------------------------------
def run_cli(ids, lib):
    if not steam_running():
        print(t("cli_nosteam"))
    farm = Farm(lib)
    for i in ids:
        farm.start(i)
    try:
        while True:
            time.sleep(1)
            rows = farm.status()
            sys.stdout.write("\033[2J\033[H")
            print("BDK Steam Hour Farm %s  (%s)  - made by %s\n" % (VERSION, t("cli_stop"), AUTHOR))
            for appid, rc, sec in rows:
                print("AppID %-10s %-40s %s" % (appid, state_text(rc), fmt(sec) if sec else ""))
            if not farm.procs:
                break
    except KeyboardInterrupt:
        pass
    finally:
        farm.stop_all()


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------
def run_gui(lib):
    import tkinter as tk
    import tkinter.font as tkfont
    import webbrowser
    from tkinter import ttk, messagebox

    farm = Farm(lib)
    root = tk.Tk(className="BDKSteamHourFarm")
    root.title("BDK Steam Hour Farm")
    root.geometry("700x500")
    for ico in (os.path.join(HERE, "bdk-steam-hour-farm.png"),
                os.path.join(HERE, "..", "icons", "hicolor", "256x256", "apps",
                             APP_ID + ".png"),
                "/usr/share/icons/hicolor/256x256/apps/%s.png" % APP_ID):
        if os.path.isfile(ico):
            try:
                root.iconphoto(True, tk.PhotoImage(file=ico))
            except tk.TclError:
                pass
            break


    gear_font = tkfont.nametofont("TkDefaultFont").copy()
    gear_font.configure(size=16)
    ttk.Style(root).configure("Gear.TButton", font=gear_font, padding=(6, 0))

    top = ttk.Frame(root, padding=10)
    top.pack(fill="x")

    header = ttk.Frame(top)
    header.pack(fill="x")
    lbl_ids = ttk.Label(header, justify="left", wraplength=560)
    lbl_ids.pack(side="left", anchor="w", fill="x", expand=True)
    btn_gear = ttk.Button(header, text="\u2699", width=3, style="Gear.TButton")
    btn_gear.pack(side="right")

    box = ttk.Frame(top)
    box.pack(fill="x", pady=4)
    entry = tk.Text(box, height=6, width=30, wrap="none")
    sb = ttk.Scrollbar(box, orient="vertical", command=entry.yview)
    entry.configure(yscrollcommand=sb.set)
    entry.pack(side="left", fill="x", expand=True)
    sb.pack(side="right", fill="y")
    saved = load_saved_ids()
    if saved:
        entry.insert("1.0", saved)
    entry.focus_set()

    btns = ttk.Frame(top)
    btns.pack(fill="x")

    tree = ttk.Treeview(root, columns=("app", "st", "t"), show="headings", height=12)
    for c, w in (("app", 90), ("st", 460), ("t", 100)):
        tree.column(c, width=w)
    tree.pack(fill="both", expand=True, padx=10, pady=10)

    def start():
        ids = parse_ids(entry.get("1.0", "end"))
        if not ids:
            messagebox.showwarning(t("warn_title"), t("no_ids"))
            return
        if not steam_running() and not messagebox.askyesno(
                t("nosteam_title"), t("nosteam_msg")):
            return
        save_ids(entry.get("1.0", "end"))
        for i in ids:
            farm.start(i)

    def stop():
        farm.stop_all()
        farm.failed.clear()

    btn_start = ttk.Button(btns, command=start)
    btn_start.pack(side="left")
    btn_stop = ttk.Button(btns, command=stop)
    btn_stop.pack(side="left", padx=6)

    def apply_main_texts():
        lbl_ids.configure(text=t("appids_label"))
        btn_start.configure(text=t("start"))
        btn_stop.configure(text=t("stop_all"))
        tree.heading("app", text=t("col_appid"))
        tree.heading("st", text=t("col_status"))
        tree.heading("t", text=t("col_time"))
        refresh_rows()

    # ---- settings window (gear) -------------------------------------------
    settings_win = {"w": None}

    def open_settings():
        if settings_win["w"] is not None and settings_win["w"].winfo_exists():
            settings_win["w"].lift()
            settings_win["w"].focus_set()
            return
        win = tk.Toplevel(root)
        settings_win["w"] = win
        win.transient(root)
        win.resizable(False, False)
        body = ttk.Frame(win, padding=14)
        body.pack(fill="both", expand=True)

        bold = tkfont.nametofont("TkDefaultFont").copy()
        bold.configure(weight="bold")

        lang_row = ttk.Frame(body)
        lang_row.pack(fill="x")
        lbl_lang = ttk.Label(lang_row, font=bold)
        lbl_lang.pack(side="left")
        codes = list(LANGS)
        combo = ttk.Combobox(lang_row, state="readonly", width=22,
                             values=[LANGS[c] for c in codes])
        combo.current(codes.index(_lang[0]))
        combo.pack(side="right")

        ttk.Separator(body).pack(fill="x", pady=12)

        lbl_credits = ttk.Label(body, font=bold)
        lbl_credits.pack(anchor="w")
        lbl_made = ttk.Label(body)
        lbl_made.pack(anchor="w", pady=(6, 0))
        lbl_vibe = ttk.Label(body, wraplength=340, justify="left")
        lbl_vibe.pack(anchor="w")
        lbl_ver = ttk.Label(body)
        lbl_ver.pack(anchor="w")
        lbl_disc = ttk.Label(body, wraplength=340, justify="left")
        lbl_disc.pack(anchor="w", pady=(6, 0))

        bottom = ttk.Frame(body)
        bottom.pack(fill="x", pady=(12, 0))
        btn_gh = ttk.Button(bottom, command=lambda: webbrowser.open(REPO_URL))
        btn_gh.pack(side="left")
        btn_close = ttk.Button(bottom, command=win.destroy)
        btn_close.pack(side="right")

        def apply_texts():
            win.title(t("settings_title"))
            lbl_lang.configure(text=t("language"))
            lbl_credits.configure(text=t("credits"))
            lbl_made.configure(text=t("made_by", author=AUTHOR))
            lbl_vibe.configure(text=t("vibecoded"))
            lbl_ver.configure(text=t("version", v=VERSION))
            lbl_disc.configure(text=t("disclaimer"))
            btn_gh.configure(text=t("github"))
            btn_close.configure(text=t("close"))

        def on_pick(_event=None):
            code = codes[combo.current()]
            set_language(code)
            save_settings(language=code)
            apply_main_texts()
            apply_texts()

        combo.bind("<<ComboboxSelected>>", on_pick)
        apply_texts()

    btn_gear.configure(command=open_settings)

    def refresh_rows():
        tree.delete(*tree.get_children())
        for appid, rc, sec in farm.status():
            tree.insert("", "end", values=(appid, state_text(rc), fmt(sec) if sec else ""))

    def refresh():
        refresh_rows()
        root.after(1000, refresh)

    def on_close():
        save_ids(entry.get("1.0", "end"))
        farm.stop_all()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    apply_main_texts()
    root.after(1000, refresh)
    root.mainloop()


def fail(msg, gui=False):
    if gui:
        try:
            import tkinter as tk
            from tkinter import messagebox
            r = tk.Tk()
            r.withdraw()
            messagebox.showerror("BDK Steam Hour Farm", msg)
            r.destroy()
            sys.exit(1)
        except ImportError:
            pass
        except Exception:
            pass
    sys.exit(msg)


def main():
    ap = argparse.ArgumentParser(description="BDK Steam Hour Farm")
    ap.add_argument("appids", nargs="*", help="AppIDs to farm (terminal mode)")
    ap.add_argument("--lib", help="path to the Steam API library")
    ap.add_argument("--child", help=argparse.SUPPRESS)
    ap.add_argument("--cli", action="store_true", help="force terminal mode")
    ap.add_argument("--version", action="version", version=VERSION)
    a = ap.parse_args()

    set_language(detect_language())
    lib = find_steam_api(a.lib)

    if a.child:
        if not lib:
            return sys.exit(EXIT_LIB_FAILED)
        sys.exit(run_child(a.child, lib))

    gui = not a.appids and not a.cli
    if not lib:
        fail(t("lib_missing", lib=STEAM_LIB_NAME), gui)

    log("=== BDK Steam Hour Farm started (%s) | lib: %s ===" % (VERSION, lib))
    if a.appids:
        run_cli(parse_ids(" ".join(a.appids)), lib)
        return
    if a.cli:
        run_cli(parse_ids(input("AppIDs: ")), lib)
        return
    try:
        run_gui(lib)
    except ImportError:
        sys.exit("tkinter is not installed (sudo apt install python3-tk / "
                 "sudo dnf install python3-tkinter / sudo pacman -S tk).\n"
                 "Or use terminal mode: ./bdk_steam_hour_farm.py 730 440")


if __name__ == "__main__":
    main()
