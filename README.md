# OpenRA Touch / Neon Precinct

**Play it in your browser: https://neonprecinct.github.io**

**OpenRA Touch** is a touch-first Android port of the [OpenRA](https://www.openra.net) engine, with a
game-picker start screen for **Red Alert**, **Tiberian Dawn**, **Dune 2000** and **Neon Precinct**, plus an
in-game touch command bar. **Neon Precinct** is an original cyberpunk police-vs-hackers real-time strategy
game built as a mod on the same engine, with its own procedurally made art, sound effects and music
(see `mods/neonprecinct/` and the generator scripts in `neonprecinct-src/`).

The **`neonprecinct-wasm`** branch (the default branch) also contains a browser (WebAssembly) build in
`OpenRA.Web/`, which is what runs on the live site above. The other branches are earlier snapshots:
`openra-touch` (0.1.2, Android touch + game picker) and `neonprecinct` (0.3.1, adds Neon Precinct on Android).

## Source and license

This is a fork of **OpenRA**, licensed under the **GNU General Public License v3.0**
(upstream: https://github.com/OpenRA/OpenRA), by way of the Android port
**nurbsn/OpenRA.Android** (https://github.com/nurbsn/OpenRA.Android). The browser build also vendors a
modified copy of Eluant (MIT) in `thirdparty/Eluant.Web/`; see its `LICENSE.md`.

The whole project is GPLv3; see [COPYING](COPYING) and [LICENSE](LICENSE). It is an independent community
project and is not affiliated with, endorsed, or sponsored by Electronic Arts Inc.

### No original game data is included

This repository contains only the GPL engine and mod files. It does **not** contain the original
Command & Conquer / Red Alert / Tiberian Dawn / Dune 2000 game data (.mix, .aud, videos, etc.).
Red Alert, Tiberian Dawn and Dune 2000 get their data from OpenRA's own in-game content installer
(Quick Install downloads the freely released packages from the official OpenRA mirrors).
Neon Precinct needs no original game data.

> **Note on history:** the upstream Android port committed a generated asset bundle,
> `OpenRA.Android/assets/openra-data.zip`. It is a build artifact made only from files tracked in git,
> so it has been removed from this fork's history (and from the branch tips) to keep the repository small.
> The upstream base commit still contains upstream's copy. Regenerate it before building the Android APK
> as shown below.

## Building the Android APK

Prerequisites: .NET 10 SDK with the Android workload (`dotnet workload install android`), JDK 21
(17+ works), Android SDK (API 36), Python 3.

```bash
git clone -b neonprecinct-wasm https://github.com/neonprecinct/openra-touch.git
cd openra-touch

# 1. Regenerate OpenRA.Android/assets/openra-data.zip (mods/ + glsl/, excluding Tiberian Sun,
#    plus "global mix database.dat", VERSION and AUTHORS). No original game content is added.
rm -f OpenRA.Android/assets/openra-data.zip OpenRA.Android/assets/ra-content.zip
python3 - <<'PY'
import os, zipfile
z = zipfile.ZipFile('OpenRA.Android/assets/openra-data.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
for top in ('mods', 'glsl'):
    for root, dirs, files in os.walk(top):
        parts = root.split(os.sep)
        if len(parts) > 1 and parts[0] == 'mods' and parts[1] in ('ts', 'ts-content'):
            continue
        for f in files:
            z.write(os.path.join(root, f))
for rf in ('global mix database.dat', 'VERSION', 'AUTHORS'):
    z.write(rf)
z.close()
PY

# 2. Build (Release APK; signed with the local debug key unless you configure your own signing)
dotnet build OpenRA.Android/OpenRA.Android.csproj -f net10.0-android -c Release \
  -p:AndroidPackageFormat=apk -p:EmbedAssembliesIntoApk=true
# output: OpenRA.Android/bin/Release/net10.0-android/*-Signed.apk
```

`OpenRA.Android/assets/content-tests.txt` (the list of files the picker checks to decide whether a game's
content is installed) is already committed. Do not add `ra-content.zip`: that would bundle original
Red Alert data. Upstream's `OpenRA.Android/package-assets.ps1` downloads it, so don't use that script as-is.
Never commit a signing keystore (`.keystore`, `.jks`); they are git-ignored.

## Building the web (WebAssembly) build

Prerequisites: .NET 10 SDK with the `wasm-tools` workload (`dotnet workload install wasm-tools`, which
brings Emscripten 3.1.56), Python 3, `git` (the data packer lists tracked files with `git ls-files`).

`OpenRA.Web/OpenRA.Web.csproj` links four static libraries that must exist in a `wasm/` folder **next to**
the repository (i.e. `../wasm/` from the repo root):

| File | How it is produced |
|---|---|
| `SDL2.a` | Emscripten's SDL2 port (`-sUSE_SDL=2`), e.g. `embuilder build sdl2` |
| `freetype6.a` | Emscripten's FreeType port, e.g. `embuilder build freetype` |
| `lua51.a` | Lua 5.1.5 compiled with `emcc` for wasm |
| `soft_oal.a` | a stub archive (`emcc -c` on an empty function) plus `wasm_sjlj_compat.o` from `OpenRA.Web/native/wasm_sjlj_compat.c` (setjmp/longjmp compatibility); browser audio uses Emscripten's OpenAL (`-lopenal`) |

Then, from the repository root:

```bash
dotnet publish OpenRA.Web/OpenRA.Web.csproj -c Release -o ../web-out -p:RunAOTCompilation=true -p:NpWeb=true
python3 OpenRA.Web/pack-data.py . ../web-out/wwwroot/data   # per-game data packs from git-tracked files only
cp OpenRA.Web/serve.py ../web-out/wwwroot/
cd ../web-out/wwwroot && python3 serve.py                  # open http://localhost:8080
```

`-p:NpWeb=true` selects the vendored browser Eluant. `OpenRA.Web/native/pub.sh` runs the same steps.
`serve.py` sends the COOP/COEP headers the build needs, provides a small `/proxy?url=` helper for
cross-origin downloads (mirror lists, news), and runs the content installer for RA/TD/D2K.
On a static host such as GitHub Pages there is no `serve.py`, so the hosted site uses a separate
Cloudflare Worker as the download proxy instead. More notes: `OpenRA.Web/README-web.txt`.

---

The upstream Android port's original README follows.

# OpenRA for Android (nOpenRA)

[English](#english) | [Polski](#polski)

---

<a name="english"></a>
## English

**OpenRA for Android** is an open-source mobile port of the [OpenRA](https://www.openra.net) Real-Time Strategy engine running natively on Android with touch-first ergonomics, hardware-accelerated OpenGL ES 3.0 graphics, and modern .NET runtime.

### 📸 Screenshots

| Main Menu | Skirmish Lobby | Base Expansion |
| :---: | :---: | :---: |
| <img src="store_screenshots/screenshot_1_ra_main_menu.png" width="280" /> | <img src="store_screenshots/screenshot_2_ra_skirmish_lobby.png" width="280" /> | <img src="store_screenshots/screenshot_3_ra_base_building.png" width="280" /> |

| Armored Strike Force | Base Defense (Tesla Coil) |
| :---: | :---: |
| <img src="store_screenshots/screenshot_4_ra_combat.png" width="280" /> | <img src="store_screenshots/screenshot_5_ra_tesla_defense.png" width="280" /> |

### 🎮 Supported Games & Mods
- **Command & Conquer: Red Alert** (`ra`)
- **Command & Conquer: Tiberian Dawn** (`cnc`)
- **Dune 2000** (`d2k`)
- **Command & Conquer: Tiberian Sun** (`ts`)
- **Custom & Community Mods**: Download and run external mods (`.zip` / `.oramod`) such as *Combined Arms*, *Romanov's Vengeance*, *Shattered Paradise*, and more.

### 📱 Key Mobile Features
- **Touch-First Controls**:
  - **Swipe / Drag**: Smooth battlefield scrolling with inertia.
  - **Tap**: Move, attack, deploy, and select units.
  - **Pinch to Zoom**: Natural two-finger camera zoom.
  - **Hold with Circular Timer**: Holding a finger triggers a radial sweep progress animation, seamlessly transitioning into rectangular box selection.
  - **Hold Duration Slider**: Configure hold delay (300ms - 2000ms) in Settings -> Input.
- **In-Game Action Bar**:
  - `ALL` button: Instantly select all own units visible on screen.
  - `X` button: Clear selection and reset active command mode.
  - Unit Group Buttons (`1` to `5`): Dynamic unit counters and quick selection/assignment.
- **In-Process Mod & Content Manager**:
  - Switch between Red Alert, Tiberian Dawn, Dune 2000, and Tiberian Sun directly within the game in seconds without restarting.
  - In-game mod downloader with preset links, progress reporting, and auto-extraction.
  - Custom data directory selection (e.g. `/storage/emulated/0/OpenRA`) bypassing Android 11+ scoped storage restrictions.
- **Multilingual & Localization**:
  - Dedicated Language & Translations tab in Settings with full support for English and Polish.

### 🛠️ Building & Packaging
#### Prerequisites:
- .NET 10 SDK with Android Workload (`dotnet workload install android`)
- Java Development Kit (JDK 17+)
- PowerShell (`pwsh`)
- Android SDK (API 34+)

#### Steps:
1. Clone the repository:
   ```bash
   git clone https://github.com/nurbsn/OpenRA.Android.git
   cd OpenRA.Android
   ```
2. Package game assets:
   ```bash
   pwsh -File OpenRA.Android/package-assets.ps1
   ```
3. Build the release APK:
   ```bash
   pwsh -File build-apk.ps1
   # or build directly with dotnet:
   dotnet publish OpenRA.Android/OpenRA.Android.csproj -f net10.0-android -c Release -p:AndroidPackageFormat=apk
   ```
4. Install on device or emulator:
   ```bash
   pwsh -File build-apk.ps1 -Install
   # or install directly via adb:
   adb install -r bin/net10.0-android/publish/eu.gfmm.nopenra-Signed.apk
   ```

### ⚖️ License & Disclaimer
OpenRA is distributed under the terms of the GNU General Public License v3.0 (GPLv3). See [COPYING](COPYING) for details.  
This project is an independent community port and is not affiliated with, endorsed, or sponsored by Electronic Arts Inc.

---

<a name="polski"></a>
## Polski

**OpenRA for Android** to otwartoźródłowy port silnika strategii czasu rzeczywistego [OpenRA](https://www.openra.net) dla systemu Android, działający natywnie na runtime .NET z akceleracją OpenGL ES 3.0 oraz dedykowanym, ergonomicznym sterowaniem dotykowym.

### 📸 Zrzuty ekranu

| Menu główne | Lobby potyczki | Rozbudowa bazy |
| :---: | :---: | :---: |
| <img src="store_screenshots/screenshot_1_ra_main_menu.png" width="280" /> | <img src="store_screenshots/screenshot_2_ra_skirmish_lobby.png" width="280" /> | <img src="store_screenshots/screenshot_3_ra_base_building.png" width="280" /> |

| Natarcie pancerne | Obrona bazy (Wieża Tesli) |
| :---: | :---: |
| <img src="store_screenshots/screenshot_4_ra_combat.png" width="280" /> | <img src="store_screenshots/screenshot_5_ra_tesla_defense.png" width="280" /> |

### 🎮 Obsługiwane gry i mody
- **Command & Conquer: Red Alert** (`ra`)
- **Command & Conquer: Tiberian Dawn** (`cnc`)
- **Dune 2000** (`d2k`)
- **Command & Conquer: Tiberian Sun** (`ts`)
- **Mody społeczności**: Możliwość pobierania i instalowania modów (`.zip` / `.oramod`) takich jak *Combined Arms*, *Romanov's Vengeance*, *Shattered Paradise* itp.

### 📱 Główne funkcje mobilne
- **Dedykowane sterowanie dotykowe**:
  - **Przesuwanie palcem (Swipe)**: Płynne przewijanie widoku pola bitwy.
  - **Pojedynczy tap**: Wydawanie rozkazów marszu, ataku oraz zaznaczanie jednostek.
  - **Pinch-to-zoom**: Zbliżanie i oddalanie kamery dwoma palcami.
  - **Przytrzymanie (Hold) z animacją kołową**: Przytrzymanie palca wyświetla zegarowy pierścień postępu, po czym aktywuje ramkę zaznaczania obszarowego.
  - **Konfiguracja czasu przytrzymania**: Suwak w Settings -> Input (300ms - 2000ms).
- **Lewy pasek akcji (Action Bar)**:
  - Przycisk `ALL`: Natychmiastowe zaznaczenie wszystkich własnych jednostek na ekranie.
  - Przycisk `X`: Odznaczenie jednostek i reset trybu rozkazu.
  - Przyciski grup (`1` - `5`): Dynamiczne liczniki jednostek w grupie oraz szybki wybór.
- **Menedżer Modów i Zawartości w grze**:
  - Przełączanie pomiędzy grami w locie bez konieczności restartu aplikacji.
  - Pobieranie modów z sieci z poziomu gry (pole URL, presety, pasek postępu, automatyczne rozpakowywanie).
  - Wybór własnego katalogu pamięci (np. `/storage/emulated/0/OpenRA`), omijający ograniczenia Androida 11+ (*Scoped Storage*).
- **Obsługa wielu języków (Język i Tłumaczenia)**:
  - Dedykowana zakładka w menu ustawień z pełnym wsparciem dla języka polskiego i angielskiego.

### 🛠️ Kompilacja i instalacja
#### Wymagania:
- .NET 10 SDK z pakietem Android (`dotnet workload install android`)
- JDK 17+
- PowerShell (`pwsh`)
- Android SDK (API 34+)

#### Instrukcja krok po kroku:
1. Sklonuj repozytorium:
   ```bash
   git clone https://github.com/nurbsn/OpenRA.Android.git
   cd OpenRA.Android
   ```
2. Spakuj zasoby gry:
   ```bash
   pwsh -File OpenRA.Android/package-assets.ps1
   ```
3. Zbuduj pakiet instalacyjny APK:
   ```bash
   pwsh -File build-apk.ps1
   # lub bezpośrednio przez dotnet:
   dotnet publish OpenRA.Android/OpenRA.Android.csproj -f net10.0-android -c Release -p:AndroidPackageFormat=apk
   ```
4. Zainstaluj na urządzeniu lub emulatorze:
   ```bash
   pwsh -File build-apk.ps1 -Install
   # lub bezpośrednio przez adb:
   adb install -r bin/net10.0-android/publish/eu.gfmm.nopenra-Signed.apk
   ```

### ⚖️ Licencja i oświadczenie
OpenRA jest projektem udostępnianym na warunkach licencji GNU General Public License v3.0 (GPLv3). Szczegóły w pliku [COPYING](COPYING).  
Projekt jest niezależnym przedsięwzięciem społecznościowym i nie jest powiązany z firmą Electronic Arts Inc., ani przez nią sponsorowany czy autoryzowany.
