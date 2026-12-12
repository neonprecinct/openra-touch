# OpenRA Touch

OpenRA Touch is an unofficial touch-friendly Android port of the [OpenRA](https://www.openra.net) real-time strategy engine. It is based on OpenRA, licensed under the GNU General Public License v3.0, and on the Android port [nurbsn/OpenRA.Android](https://github.com/nurbsn/OpenRA.Android).

The start screen lets you pick **Red Alert**, **Tiberian Dawn**, **Dune 2000**, or **Neon Precinct**. Neon Precinct is an original cyberpunk police-vs-hackers mod with its own art, sound, and music in `mods/neonprecinct/`. Red Alert, Tiberian Dawn, and Dune 2000 download EA's freeware content on first launch through Quick Install from the official OpenRA mirrors. This repository ships the GPL engine and mods, not those original game files.

**Android APK (v0.2.0):** https://github.com/neonprecinct/openra-touch/releases/tag/v0.2.0

**Play in the browser:** https://neonprecinct.github.io

## Screenshots

The game picker and Neon Precinct pictures are from the live browser build. The Red Alert pictures are captures of the Android app.

![OpenRA Touch game picker, with Red Alert, Tiberian Dawn, Dune 2000, and Neon Precinct](docs/screenshots/game-picker.png)

![Neon Precinct running in the browser, first-run screen over the city](docs/screenshots/neon-precinct.jpg)

![Red Alert main menu on the Android app](docs/screenshots/red-alert-menu.jpg)

![Red Alert skirmish lobby on the Android app](docs/screenshots/skirmish-lobby.jpg)

![Red Alert match on the Android app, with the touch command bar](docs/screenshots/in-game-base.jpg)

The browser and WebAssembly source is on the `neonprecinct-wasm` branch. `openra-touch` is an earlier Android snapshot (touch controls and the game picker). `main` carries the same Android tree as `neonprecinct`, which is tag `v0.2.0` (`e2877d2`). The Android version name in this tree is `0.3.1-touch` (versionCode 7).

## Building the Android APK

Prerequisites: the .NET 10 SDK with the Android workload (`dotnet workload install android`), JDK 17 or newer, and the Android SDK.

Package the tracked engine and mod files into `OpenRA.Android/assets/openra-data.zip`, then publish. Leave `OpenRA.Android/package-assets.ps1` unused for anything you commit: that script downloads a Red Alert quick-install archive and writes `ra-content.zip`.

```bash
git clone https://github.com/neonprecinct/openra-touch.git
cd openra-touch

python3 - <<'PY'
import os, zipfile
os.makedirs("OpenRA.Android/assets", exist_ok=True)
z = zipfile.ZipFile("OpenRA.Android/assets/openra-data.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9)
for top in ("mods", "glsl"):
    for root, dirs, files in os.walk(top):
        parts = root.split(os.sep)
        if len(parts) > 1 and parts[0] == "mods" and parts[1] in ("ts", "ts-content"):
            continue
        for name in files:
            z.write(os.path.join(root, name))
for name in ("global mix database.dat", "VERSION", "AUTHORS"):
    z.write(name)
z.close()
PY

dotnet publish OpenRA.Android/OpenRA.Android.csproj -f net10.0-android -c Release \
  -p:AndroidPackageFormat=apk
```

That publish signs with the local debug key unless you supply your own keystore at build time. Keep keystores (`.keystore`, `.jks`), signing passwords, and original game archives such as `ra-content.zip` out of git.

## License

OpenRA Touch is licensed under the GNU General Public License v3.0. The license text is in [LICENSE](LICENSE) and [COPYING](COPYING).

Upstream engine: https://github.com/OpenRA/OpenRA

Android port this tree is based on: https://github.com/nurbsn/OpenRA.Android

This is an independent community project. It is not affiliated with, endorsed, or sponsored by the OpenRA team or Electronic Arts Inc.
