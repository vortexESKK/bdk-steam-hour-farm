#!/usr/bin/env python3
"""Builds the Windows .exe with PyInstaller (run this on Windows; CI does it).

    pip install pyinstaller pillow
    python packaging/build_exe.py

Output: dist/BDK_Steam_Hour_Farm-<version>-windows-x64.exe
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
APP = "bdk-steam-hour-farm"
VERSION = open("VERSION", encoding="utf-8").read().strip()
PNG = os.path.join(ROOT, "assets", APP + ".png")
ICO = os.path.join(ROOT, "build", "icon.ico")
OUT_NAME = "BDK_Steam_Hour_Farm-%s-windows-x64.exe" % VERSION

os.makedirs("build", exist_ok=True)
from PIL import Image  # noqa: E402

Image.open(PNG).convert("RGBA").save(
    ICO, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

subprocess.check_call([
    sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
    "--onefile", "--windowed",
    "--name", "BDK_Steam_Hour_Farm",
    "--icon", ICO,
    "--add-data", PNG + os.pathsep + ".",
    "--distpath", ROOT + "/dist", "--workpath", ROOT + "/build/pyinstaller",
    "--specpath", ROOT + "/build/pyinstaller",
    ROOT + "/src/bdk_steam_hour_farm.py",
])
shutil.move(os.path.join("dist", "BDK_Steam_Hour_Farm.exe"), os.path.join("dist", OUT_NAME))
print("=> dist/" + OUT_NAME)
