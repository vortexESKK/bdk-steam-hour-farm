#!/usr/bin/env python3
"""
BDK Steam Hour Farm - port nativo para Linux.

Faz o mesmo que o original (BDKSteamHourFarm.exe + steam-idle.exe):
para cada AppID abre um processo que define SteamAppId, chama SteamAPI_Init()
e fica rodando RunCallbacks(), fazendo a Steam achar que o jogo esta aberto.

Uso:
  ./bdk_steam_hour_farm.py                 # abre a interface grafica (tkinter)
  ./bdk_steam_hour_farm.py 730 440 570     # modo terminal, Ctrl+C para parar

Requisitos:
  - Steam aberta e logada
  - python3 (+ python3-tk para a interface grafica)
  - libsteam_api.so (64-bit). Muitos jogos da Steam ja trazem uma copia; o
    script procura nas suas bibliotecas. Ou use STEAM_API_LIB=/caminho/libsteam_api.so
"""
import argparse
import ctypes
import os
import re
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP_ID = "bdk-steam-hour-farm"
STATE_DIR = os.path.join(
    os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), APP_ID)
DATA_DIR = os.path.join(
    os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), APP_ID)
try:
    os.makedirs(STATE_DIR, exist_ok=True)
except OSError:
    pass
LOG_FILE = os.path.join(STATE_DIR, "steam_idle_manager.log")
CONFIG_DIR = os.path.join(
    os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), APP_ID)
IDS_FILE = os.path.join(CONFIG_DIR, "appids.txt")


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
VERSION = "1.0.0"


def log(msg, level="INFO"):
    line = "%s - [%s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), level, msg)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass
    return line


# --------------------------------------------------------------------------
# Localizacao da libsteam_api.so
# --------------------------------------------------------------------------
def steam_roots():
    home = os.path.expanduser("~")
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
                    libs += re.findall(r'"path"\s+"([^"]+)"', f.read())
            except OSError:
                pass
    seen, out = set(), []
    for p in roots + libs:
        rp = os.path.realpath(p)
        if rp not in seen and os.path.isdir(rp):
            seen.add(rp)
            out.append(rp)
    return out


def find_steam_api(explicit=None):
    cands = [explicit, os.environ.get("STEAM_API_LIB"),
             os.path.join(DATA_DIR, "libsteam_api.so"),
             os.path.join(HERE, "libsteam_api.so")]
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
            if "libsteam_api.so" in fn:
                path = os.path.join(dp, "libsteam_api.so")
                try:  # precisa ser 64-bit
                    with open(path, "rb") as f:
                        h = f.read(5)
                    if h[:4] == b"\x7fELF" and h[4] == 2:
                        return path
                except OSError:
                    pass
    return None


def steam_running():
    try:
        return subprocess.run(["pgrep", "-x", "steam"],
                              capture_output=True).returncode == 0
    except FileNotFoundError:
        return True  # sem pgrep, nao da pra verificar


# --------------------------------------------------------------------------
# Processo filho: equivalente do steam-idle.exe
# --------------------------------------------------------------------------
def run_child(appid, lib):
    os.environ["SteamAppId"] = str(appid)
    os.environ["SteamGameId"] = str(appid)
    stop = {"v": False}
    signal.signal(signal.SIGTERM, lambda *_: stop.update(v=True))
    signal.signal(signal.SIGINT, lambda *_: stop.update(v=True))
    try:
        api = ctypes.CDLL(lib)
    except OSError as e:
        sys.stderr.write("Falha ao carregar %s: %s\n" % (lib, e))
        return 3
    ok = False
    if hasattr(api, "SteamAPI_Init"):
        api.SteamAPI_Init.restype = ctypes.c_bool
        ok = api.SteamAPI_Init()
    elif hasattr(api, "SteamAPI_InitFlat"):
        buf = ctypes.create_string_buffer(1024)
        api.SteamAPI_InitFlat.restype = ctypes.c_int
        ok = api.SteamAPI_InitFlat(buf) == 0
        if not ok:
            sys.stderr.write(buf.value.decode(errors="ignore") + "\n")
    if not ok:
        sys.stderr.write("SteamAPI_Init() falhou para AppID %s "
                         "(Steam aberta? voce possui o jogo?)\n" % appid)
        return 2
    while not stop["v"]:
        api.SteamAPI_RunCallbacks()
        time.sleep(0.1)
    api.SteamAPI_Shutdown()
    return 0


# --------------------------------------------------------------------------
# Gerenciador
# --------------------------------------------------------------------------
class Farm:
    def __init__(self, lib):
        self.lib = lib
        self.procs = {}   # appid -> (Popen, start_time)
        self.failed = {}  # appid -> mensagem

    def start(self, appid):
        appid = str(appid)
        if appid in self.procs and self.procs[appid][0].poll() is None:
            return
        self.failed.pop(appid, None)
        p = subprocess.Popen(
            [sys.executable, os.path.abspath(__file__), "--child", appid,
             "--lib", self.lib],
            cwd=HERE, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL)
        self.procs[appid] = (p, time.time())
        log("Iniciado AppID %s (PID %d)" % (appid, p.pid))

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
            log("Parado AppID %s" % appid)

    def stop_all(self):
        for a in list(self.procs):
            self.stop(a)

    def status(self):
        """-> lista de (appid, estado, segundos)"""
        rows = []
        for appid, (p, t0) in list(self.procs.items()):
            rc = p.poll()
            if rc is None:
                rows.append((appid, "rodando", int(time.time() - t0)))
            else:
                err = (p.stderr.read() or b"").decode(errors="ignore").strip()
                self.failed[appid] = err or ("saiu com codigo %s" % rc)
                log("AppID %s terminou (%s)" % (appid, self.failed[appid]), "ERRO")
                del self.procs[appid]
        for appid, msg in self.failed.items():
            rows.append((appid, "falhou: " + msg, 0))
        return rows


def fmt(sec):
    return "%02d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)


def parse_ids(text):
    return [i for i in re.split(r"[\s,;]+", text.strip()) if i.isdigit()]


# --------------------------------------------------------------------------
# Modo terminal
# --------------------------------------------------------------------------
def run_cli(ids, lib):
    if not steam_running():
        print("AVISO: a Steam nao parece estar rodando.")
    farm = Farm(lib)
    for i in ids:
        farm.start(i)
    try:
        while True:
            time.sleep(1)
            rows = farm.status()
            sys.stdout.write("\033[2J\033[H")
            print("BDK Steam Hour Farm %s  (Ctrl+C para parar)\n" % VERSION)
            for appid, st, sec in rows:
                print("AppID %-10s %-40s %s" % (appid, st, fmt(sec) if sec else ""))
            if not farm.procs:
                break
    except KeyboardInterrupt:
        pass
    finally:
        farm.stop_all()


# --------------------------------------------------------------------------
# Interface grafica
# --------------------------------------------------------------------------
def run_gui(lib):
    import tkinter as tk
    from tkinter import ttk, messagebox

    farm = Farm(lib)
    root = tk.Tk(className="BDKSteamHourFarm")
    root.title("BDK Steam Hour Farm")
    root.geometry("520x500")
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

    top = ttk.Frame(root, padding=10)
    top.pack(fill="x")
    ttk.Label(top, text="AppIDs (um por linha, Enter para adicionar outro):").pack(anchor="w")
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
    for c, t, w in (("app", "AppID", 90), ("st", "Status", 270), ("t", "Tempo", 100)):
        tree.heading(c, text=t)
        tree.column(c, width=w)
    tree.pack(fill="both", expand=True, padx=10, pady=10)

    def start():
        ids = parse_ids(entry.get("1.0", "end"))
        if not ids:
            messagebox.showwarning("Aviso", "Digite pelo menos um ID de jogo.")
            return
        if not steam_running() and not messagebox.askyesno(
                "Steam nao detectada",
                "A Steam nao parece estar rodando.\nDeseja continuar mesmo assim?"):
            return
        save_ids(entry.get("1.0", "end"))
        for i in ids:
            farm.start(i)

    def stop():
        farm.stop_all()
        farm.failed.clear()

    ttk.Button(btns, text="Iniciar", command=start).pack(side="left")
    ttk.Button(btns, text="Parar tudo", command=stop).pack(side="left", padx=6)

    def refresh():
        tree.delete(*tree.get_children())
        for appid, st, sec in farm.status():
            tree.insert("", "end", values=(appid, st, fmt(sec) if sec else ""))
        root.after(1000, refresh)

    def on_close():
        save_ids(entry.get("1.0", "end"))
        farm.stop_all()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    refresh()
    root.mainloop()


def main():
    ap = argparse.ArgumentParser(description="BDK Steam Hour Farm (Linux)")
    ap.add_argument("appids", nargs="*", help="AppIDs para farmar (modo terminal)")
    ap.add_argument("--lib", help="caminho da libsteam_api.so")
    ap.add_argument("--child", help=argparse.SUPPRESS)
    ap.add_argument("--cli", action="store_true", help="forca modo terminal")
    ap.add_argument("--version", action="version", version=VERSION)
    a = ap.parse_args()

    lib = find_steam_api(a.lib)
    if not lib:
        sys.exit("libsteam_api.so (64-bit) nao encontrada.\n"
                 "Copie uma de qualquer jogo da Steam (ou do Steamworks SDK, "
                 "redistributable_bin/linux64/) para esta pasta, ou use "
                 "--lib /caminho/libsteam_api.so")

    if a.child:
        sys.exit(run_child(a.child, lib))

    log("=== BDK Steam Hour Farm iniciado (%s) | lib: %s ===" % (VERSION, lib))
    if a.appids:
        run_cli(parse_ids(" ".join(a.appids)), lib)
        return
    if a.cli:
        ids = parse_ids(input("AppIDs: "))
        run_cli(ids, lib)
        return
    try:
        run_gui(lib)
    except ImportError:
        sys.exit("tkinter nao instalado (sudo apt install python3-tk / "
                 "sudo dnf install python3-tkinter / sudo pacman -S tk).\n"
                 "Ou use o modo terminal: ./bdk_steam_hour_farm.py 730 440")


if __name__ == "__main__":
    main()
