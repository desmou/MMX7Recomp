# Mega Man X7 Recomp

[![Windows preview 0.1.5](https://img.shields.io/badge/Windows_preview-v0.1.5-blue)](https://github.com/desmou/MMX7Recomp/releases/tag/v0.1.5)
[![GPL-3.0-only](https://img.shields.io/badge/license-GPL--3.0--only-blue)](LICENSE)

**Mega Man X7** for PlayStation 2 runs natively on PC using a copy you build from your own disc, at up to 4K and 240 frames per second, with optional widescreen and HDR. Windows x64 is the supported platform for this preview; an experimental [Linux version](#linux) builds the game with your distribution's own compiler. [Download the Windows launcher](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.5/Mega-Man-X7-Recomp-Windows-x64.exe) · [Linux archive](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.5/Mega-Man-X7-Recomp-v0.1.5-Linux-x64.tar.gz) · [0.1.5 release notes](release/notes-0.1.5.md)

> **USA PlayStation 2 disc required.** Use an `.iso` image of your own disc, serial `SLUS-20487`. Convert a CHD or CSO copy to ISO first. The launcher contains no game data.

## What you need

An Intel or AMD x64 PC with Windows 10 or 11, a graphics card with a Direct3D 12 driver, a writable install folder and about 2 GB free beyond your disc image. First setup needs internet: the launcher downloads its own compiler and build tools (about 350 MB) and compiles the game on your PC. Nothing else has to be installed.

## Set it up

### 1. Install the game

1. Open **Mega-Man-X7-Recomp-Windows-x64.exe** and click **Choose ISO…** when you’re ready to select your disc image.
2. Choose **Standard** for a Start menu shortcut and account-based saves, or **Portable** to keep the game and saves together. Select a writable folder and click **Install**.
3. Let the launcher check the disc and build the game. The status line names the current step, and **Build & updates → Open Log** shows the details. The small programs the game draws its 3D with (its vector programs) are taken from the boot program on your disc, so the build does not have to play the game; compiling the game is the longest step.

The installation keeps your disc image available to the game: as a link that takes no extra space when the image is on the same drive, or as a copy (another 1.3 GB) when it is on a different one.

**Using RecompLauncher.** Extract the Windows x64 ZIP to a library folder, keeping the EXE and `recomplauncher.json` together. In RecompLauncher, enable **Settings → Developers → Developer tools**, then choose **Add a build** and select that folder. In Easy Setup, choose your USA disc image and start the build. Play opens the game directly, including offline after setup. The game page offers window mode, resolution, frame rate and picture settings.

Managed saves and settings live under `recompdata` in that library folder. For a local **Add a build** entry, copy `recompdata/Memory Cards/mmx7.ps2` and `recompdata/keys.ini` to back them up. The disc image has 1,273,069,568 bytes and CRC32 `f072e2c9`. An image of another size is accepted when the game program on it is the retail one.

### 2. Check the installation

The Home button changes to **Play** when the game is ready. After playing and saving, a Portable installation contains these files.

```text
Mega Man X7 Recomp.exe
portable.txt               Marks the folder as Portable
Data/
  Installations/           Built game
  Tools/                   Compiler and build tools
  Source/                  The launcher's own files, unpacked from it
  Memory Cards/mmx7.ps2    Memory card
  keys.ini                 Keys and graphics settings
  launcher.ini             The launcher's window setting
  states/                  Quick saves
  logs/                    The launcher's and the game's logs
```

### 3. Play

Press **Play**. The installed game can run offline. Save to the memory card from the game's own menus as on the console, or press **F5** for a quick save of the whole game and **F8** to load it.

### N's Edition

*Mega Man X7 N's Edition* is a fan mod by Normal Man (N) that reworks the game's balance and fixes many of its problems. The launcher also builds version **1.5.2** of it. The mod is not included: get it from its author, then do one of these.

- **The mod's patch.** Click **Build & updates → Set up from disc or patch…** (or **Choose ISO…** before your first setup) and select `Mega Man X7 N's Edition (1.5.2).xdelta`. Setup applies it to the USA disc image your installation kept, or asks you for that image first, and checks the result before building. The patched image is kept in the installation (another 1.3 GB).
- **A disc image already patched.** Select the `.iso` you made with the patch, as you would the original disc.

Setup accepts only version 1.5.2 of the mod, made from the USA disc; any other patch or modified image is refused with the reason. Home names the edition that is installed. N's Edition keeps its own memory card (`Memory Cards/mmx7_ns.ps2`) and its own `N's Edition` folder for quick saves and `keys.ini`, which starts as a copy of your settings, so the original game's saves are never mixed with the mod's. To go back, set up from your original disc image again: each change builds the game again (a few minutes), and both games' saves stay. On Linux, run `./mega-man-x7-recomp setup "Mega Man X7 N's Edition (1.5.2).xdelta"` (add your disc image after it on a first setup).

Report problems that happen only in N's Edition here too; problems of the mod itself belong with its author.

### If something goes wrong

- If the disc is rejected, the launcher says what it found. It accepts the USA disc `SLUS-20487` with its original game program, or with the program of [N's Edition 1.5.2](#ns-edition), in `.iso` form.
- If the build stops, open **Build & updates → Open Log**; the reason is at the end. Choose the image again to retry. Tools already downloaded are kept.
- If a download fails, check the connection and any security software that blocks downloads from GitHub, python.org or frippery.org, then retry.
- If setup says a folder’s path is too long, move the game folder nearer the drive root, such as `C:\Games`, and set it up again.
- If a scene stutters the first time you see it, the game met a vector program that setup did not know and compiled it on the spot. It is kept for the next time; **Build & updates → Rebuild game** builds everything recorded so far into the game.
- If the picture cannot keep up, press **F1** and choose a lower resolution, or set **Frame rate** to Original.
- If something looks or sounds wrong, press **F9**. It saves a problem report in the `reports` folder beside your saves. Reports contain game data: keep them private and describe the problem in words when you report it.

### Linux

The Linux version is experimental. Its launcher is one program with the same pages and settings as the Windows launcher, which also answers commands in a terminal. It needs an x64 PC with glibc 2.35 or newer, an X11 desktop (or Wayland with XWayland), a Vulkan graphics driver, about 2 GB free beyond your disc image, and these packages for building the game:

| Distribution | Install command |
| --- | --- |
| Ubuntu 24.04, Debian 13 | `sudo apt install clang cmake ninja-build python3 libsdl2-dev pkg-config curl unzip libvulkan1 mesa-vulkan-drivers` |
| Fedora | `sudo dnf install clang cmake ninja-build python3 SDL2-devel pkgconf curl unzip vulkan-loader mesa-vulkan-drivers` |
| Arch | `sudo pacman -S --needed clang cmake ninja python sdl2 pkgconf curl unzip vulkan-icd-loader` |

The compiler must be clang 17 or newer; Ubuntu 22.04 and Debian 12 need clang-18 and libc++-18-dev from apt.llvm.org. Then unpack **Mega-Man-X7-Recomp-vX.Y.Z-Linux-x64.tar.gz** and open **mega-man-x7-recomp** in the unpacked folder. Choose your disc image, then **Install** (the launcher goes to `~/.local/bin` and the applications menu, the game and saves to `~/.local/share/mega-man-x7-recomp`) or **Keep it here** (a `Data` folder beside the launcher). In a terminal the same is:

```sh
./mega-man-x7-recomp setup ~/Games/Mega-Man-X7-USA.iso      # add --portable to keep it here
./mega-man-x7-recomp play
```

Setup checks the disc as on Windows, lists any missing package with the command that installs it and builds the game. `./mega-man-x7-recomp help` lists the other commands. The Linux version has only been tried in WSL on Windows 11, with its software Vulkan driver. HDR is not available on Linux.

### Updating

The standalone launcher updates itself. It checks once a day, or when you click **Build & updates → Check for Updates…**, shows the release notes, and downloads and installs the new launcher after verifying it against the project's update key. If the new version changes the game itself, it rebuilds the game from the disc image your installation kept. Your memory card, quick saves and settings stay. Clear **Check for launcher updates automatically** to turn the daily check off.

The first start after an update from 0.1.4 or earlier tidies a Standard installation in the default folder: the built game and its tools move from `%LOCALAPPDATA%\Programs\Mega Man X7 Recomp\Data` to `%LOCALAPPDATA%\Mega Man X7 Recomp`, and a link is left in their place for the earlier launcher. Your saves do not move. The launcher says once where things went, and `logs\moved.log` lists each step.

## Saves and removal

| Mode | Player data folder | Built game, tools and logs |
| --- | --- | --- |
| Standard | `%APPDATA%\Mega Man X7 Recomp\` | `%LOCALAPPDATA%\Mega Man X7 Recomp\` (or `Data\` in a folder you chose) |
| Portable | `Data\` inside the chosen installation folder | the same |
| RecompLauncher | `recompdata\` in the library folder | the same |
| Linux | `~/.local/share/mega-man-x7-recomp/`, or `Data/` beside a portable launcher | the same |

With the game and launcher closed, back up `Memory Cards\mmx7.ps2`, `keys.ini` and `states` (for N's Edition also `Memory Cards\mmx7_ns.ps2` and the `N's Edition` folder). To move a Portable installation, move the whole folder and reopen **Mega Man X7 Recomp.exe**. To uninstall it, back up `Data` outside that folder first, then delete the folder. For Standard, delete the installation folder (`%LOCALAPPDATA%\Programs\Mega Man X7 Recomp` unless you chose another), `%LOCALAPPDATA%\Mega Man X7 Recomp` and the Start menu shortcut. Your account retains the player data.

## Display and graphics

Choose the settings in the launcher's **Display**, **Graphics** and **Interface** pages, or press **F1** during play to open the quick menu over the paused game. Both write the same lines of `keys.ini`.

**Display**: how the picture reaches your screen.

- **Window mode** opens the game in a window or fullscreen. **F11** or **Alt+Enter** switches during play.
- **Frame rate** shows pictures made between the game's own 60 a second, for 120, 180 or 240 pictures a second on a screen that refreshes that fast. The game itself runs at its original speed. Original turns this off.
- **Aspect ratio** chooses the console's 4:3 picture, **Widescreen (16:9)** or **Ultrawide**, which fills the window or screen up to 32:9. See [Widescreen](#widescreen) below. **F1** switches it during play.
- **VSync** sets how pictures wait for the screen. **Fast** shows the newest picture at each refresh, with no tearing and no waiting. **On** makes every picture wait for a refresh. **Off** shows each picture at once, and a tear line can show.
- **HDR** shows the game on an HDR screen. It needs **Use HDR** turned on for the screen in Windows (**Settings → System → Display**). **HDR paper white** is how bright ordinary white is, and **HDR highlights** lets the brightest parts of the picture, such as shots, flashes and glows, rise above it.

**Graphics**: how the game's picture is made.

- **Internal resolution** draws the game at 1 to 6 times the console's own resolution. The game draws 224 lines a picture, half of an interlaced TV picture, so 2× has all 448 lines the console shows, 4× suits a 720p screen, 5× a 1080p screen and 6× a 1440p screen or larger. The launcher picks the one that fits your screen when it first sets up the game.
- **Scaling filter** chooses how the picture is enlarged to the window: sharp, crisp or soft, each with or without smoothed edges. **F2** switches to the next filter during play, going round all six.
- **Text and menus** sets how sharply the 2D parts are drawn above 1×.
- **Motion blur**: the game draws a half-height picture for each half of an interlaced TV picture. On, the default, blends each with the one before, as a TV showed them, which leaves a faint trail behind whatever moves. Off shows each as it is, so whatever moves stays sharp. **F1** switches it during play.

**Interface**: what is drawn over the picture.

- **FPS counter** shows two rates in the top left corner: the pictures shown on the screen (amber) and the game's own frames (green). **Rates and frame times** adds a graph of the time between the last pictures.
- **Button prompts** chooses the icons of the game's Button Settings screen; see [Controls](#controls).

### Widescreen

Widescreen is off when you first install. With it on, the game's 3D view is widened so each stage shows more at the sides, and nothing is stretched. It switches without rebuilding the game.

- The status display moves out to the sides, each part the same distance from its edge of the screen as in 4:3: your life and weapon gauges on the left, the character and 3D/2D mark on the right.
- Text, menus and the navigator's messages keep their own shape, in the middle of the wider picture, and the lock-on marks stay on their target.
- The title, the option screens, the status screen, the briefings and the results stay 4:3, as do the films, with black bars at the sides.

The widened view comes from nemesis2000's widescreen patch in PCSX2's community collection, built into the game as an instruction that scales the camera's view to the picture's shape (`scripts/mmx7-widescreen.txt`). With **Original (4:3)** the game draws exactly as without it.

## Controls

A controller works as soon as it is plugged in; its buttons are those of the PlayStation pad in the same places. If a stick drifts, raise **Controls → Stick dead zone** in the launcher, or **Stick dead zone** in the quick menu.

**Button prompts** chooses the button icons of the game's Button Settings screen: **PlayStation** (Cross, Circle, Square, Triangle), **Xbox** (A, B, X, Y), **Nintendo Switch** (B, A, Y, X, in the same places as the Xbox letters' buttons) or **The game's own**. **Automatic**, the default, follows the controller in port 1 and keeps the game's own icons with a keyboard. The icons are drawn sharply at the game's resolution from Kenney's Input Prompts (CC0). Set it in the launcher's **Interface** page or the quick menu.

The keyboard and mouse stand for the pad's buttons as follows.

| PlayStation button | Default keys |
| --- | --- |
| D-pad | Arrow keys |
| Left stick | W, A, S, D |
| Right stick | I, J, K, L |
| Cross | Space, Enter |
| Circle | E, middle mouse button |
| Square | Left mouse button |
| Triangle | Right mouse button |
| L1 / R1 | Left Shift / F |
| L2 / R2 | Q / R |
| Start | Esc |
| Select | Tab, Backspace |

Press **F1** and choose **Keys** to see or change them during play, or use **Controls → Edit keys…** in the launcher to open `keys.ini`. The function keys belong to the program: **F1** quick menu, **F2** next scaling filter, **F5** quick save, **F8** quick load, **F9** problem report, **F11** or **Alt+Enter** fullscreen. On a controller, hold Select and press Start for the quick menu.

## Known limitations

This is a first preview. Testing so far covered building from the disc and automated, muted runs on one Windows 11 PC with an Nvidia card: from power-on through the opening film, the title and a new game into the intro stage; the highway, the eight Maverick stages, a boss fight, a character switch and the ride chaser, opened with a test patch; and a memory card save loaded back in a new process. [VERIFICATION.md](VERIFICATION.md) lists what was run. Sound by ear (the music's speed was measured against the disc's files), play by hand, controllers, a complete playthrough, a ride armor, AMD and Intel graphics cards, Windows 10, HDR and Linux remain open. A vector program that setup does not know compiles the first time the game uses it, which can stutter once. Button prompts were checked on the Button Settings screen; an icon the game shows elsewhere keeps its original look until it is added to `scripts/mmx7-buttons.txt`. At 32:9 the intro stage's side view shows black beyond the scenery at its far left. The launcher is unsigned, so Windows SmartScreen may ask before opening it.

## Building from source

From a tagged source archive or a clean checkout, run the following in the folder containing `release/` with Python 3.11 or newer on Windows.

```powershell
python release/package.py --fetch-windows-tools
```

The packager verifies the pinned compiler download and writes the launcher, the RecompLauncher ZIP, the Linux archive and `SHA256SUMS` under `dist/`. The launcher embeds the translator's source from `src/` and the build scripts only. The launcher itself, its installer, the Linux launcher and the release tools are the shared launcher in `src/recomp-launcher` (the version `src/recomp-launcher.txt` names), with this game's names, settings and artwork from `release/game.json`. `python3 release/package.py --linux-only` writes just the Linux archive. `python release/check_release.py dist/<release folder>` checks a release before it is uploaded. `python release/update_tools.py sign dist/<release folder>` signs a release with the maintainer's private key and writes the `appcast.xml` that is uploaded with it. The private key never leaves the maintainer's PC.

## Contributing

Report the launcher version, install mode, Windows version, GPU and driver, the stage or menu, and steps to reproduce the issue. Keep disc images, generated game code, problem reports, saves and captures private. Remove personal paths from log excerpts.

Submit original or appropriately licensed source with its notices and use synthetic test fixtures. Update the corresponding SHA-256 entries in `release/public-files.sha256` in the same commit; `python release/package.py --write-manifest` writes them from a reviewed working tree.

```powershell
python -m unittest discover -s tests -p "test_*.py"
python release/check_history.py
python release/package.py --check
```

## License

Copyright © 2026 Mega Man X7 Recomp contributors. The project’s original code and documentation are licensed under the GNU General Public License, version 3 only (`GPL-3.0-only`). Third-party components retain their own licenses. [Project license](LICENSE) · [Upstream authors and component licenses](THIRD_PARTY.md)

The game and its trademarks belong to their respective owners. This is an independent project unaffiliated with Capcom or Sony Interactive Entertainment.
