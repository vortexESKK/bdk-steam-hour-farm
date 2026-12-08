# BDK Steam Hour Farm

<p align="center"><img src="assets/bdk-steam-hour-farm.png" width="128" alt="BDK Steam Hour Farm icon"></p>

A native **Linux** (and **Windows**) app that farms **Steam playtime hours**: type your AppIDs
(one per line) and it "launches" all the games at the same time, without downloading or running them.

For every AppID it starts a small process that sets `SteamAppId` and calls `SteamAPI_Init()`
from the Steam API library, so Steam shows the game as "In-Game". It is an independent
Python/tkinter reimplementation, no Wine needed.

> **Disclaimer:** independent project, not affiliated with Valve. Use it at your own risk and
> read Steam's terms first. It only works with games that are in your own library.

## Features

- GUI (tkinter) and terminal mode
- Farm as many games as you want at once, with a per-game status and timer
- Saves your AppID list between sessions
- **9 languages**: English, 简体中文, 日本語, Português (Brasil), Français, Deutsch, Русский, Italiano, Español.
  Click the **⚙ gear** to change the language (it follows your system language on first launch)
- Credits and links in the ⚙ settings window
- Releases for **.deb**, **AppImage**, **.tar.gz** and **Windows .exe**

## Install

Download the package from the [**Releases**](https://github.com/vortexESKK/bdk-steam-hour-farm/releases) page.

| Format | How |
|---|---|
| `.deb` (Debian / Ubuntu / Mint) | `sudo apt install ./bdk-steam-hour-farm_*_all.deb` |
| `.AppImage` (any distro) | `chmod +x BDK_Steam_Hour_Farm-*.AppImage && ./BDK_Steam_Hour_Farm-*.AppImage` (needs `fuse2` / `libfuse2`) |
| `.tar.gz` (any distro) | `tar xzf bdk-steam-hour-farm-*.tar.gz && cd bdk-steam-hour-farm-* && ./install.sh` |
| Arch Linux | `packaging/PKGBUILD` (`makepkg -si`) or the `.tar.gz` |
| Windows | download `BDK_Steam_Hour_Farm-*-windows-x64.exe` and run it |

Each release also includes `SHA256SUMS.txt`. After installing, the app shows up in your
application menu as **BDK Steam Hour Farm**.

### Requirements

- Steam running and logged in
- **Linux:** `python3` + tkinter (`sudo pacman -S tk` / `sudo apt install python3-tk` / `sudo dnf install python3-tkinter`)
- The **64-bit Steam API library**: `libsteam_api.so` on Linux, `steam_api64.dll` on Windows.
  The app searches your Steam libraries for one on its own (many games ship a copy). If it
  can't find any, put a copy in `~/.local/share/bdk-steam-hour-farm/` (Linux) or
  `%APPDATA%\bdk-steam-hour-farm\` / next to the `.exe` (Windows), or set
  `STEAM_API_LIB=/path/to/the/library`

> **Windows note:** the `.exe` is built with PyInstaller and is not code-signed, so
> SmartScreen or your antivirus may warn about it (a common false positive with
> PyInstaller apps). The code is all in `src/`, and you can build it yourself.

## Usage

- GUI: open it from the menu or run `bdk-steam-hour-farm`
- Terminal: `bdk-steam-hour-farm 730 440 570` (Ctrl+C to stop)
- Log: `~/.local/state/bdk-steam-hour-farm/steam_idle_manager.log` (Windows: `%LOCALAPPDATA%\bdk-steam-hour-farm\`)
- Your AppIDs are saved to `~/.config/bdk-steam-hour-farm/appids.txt` (Windows: `%APPDATA%\bdk-steam-hour-farm\`)
- The chosen language is saved in `settings.json` in the same config folder

## Build the packages

```bash
bash packaging/build-tar.sh
bash packaging/build-deb.sh
bash packaging/build-appimage.sh   # needs network (downloads appimagetool)
python packaging/build_exe.py      # on Windows: pip install pyinstaller pillow
```

Output goes to `dist/`.

## Publish a release

Bump `VERSION`, `VERSION` in `src/bdk_steam_hour_farm.py` and `pkgver` in `packaging/PKGBUILD`,
commit, then tag:

```bash
git tag v1.1.1 && git push origin v1.1.1
```

GitHub Actions builds the Linux packages and the Windows `.exe` and attaches everything to the release.

## Translations

All the texts live in the `STRINGS` dictionary at the top of `src/bdk_steam_hour_farm.py`.
To add or fix a language, edit that dictionary and send a pull request.

## Credits

Made by **vortexESKK**. This project was **vibecoded** (built with AI assistance).

## License

MIT
