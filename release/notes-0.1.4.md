# Mega Man X7 Recomp v0.1.4

Play the USA PlayStation 2 edition of *Mega Man X7* on Windows x64. The launcher builds a native game on your PC from your own disc.

> **USA PlayStation 2 disc required.** Use an `.iso` image of your own disc (`SLUS-20487`).

### New in this release

- **N's Edition 1.5.2.** The launcher can also build *Mega Man X7 N's Edition*, the fan mod by Normal Man (N) that reworks the game's balance and fixes many of its problems. Select the mod's `.xdelta` patch with **Build & updates → Set up from disc or patch…** and setup applies it to your disc image itself, or select a disc image you have already patched. The mod keeps its own memory card, quick saves and settings, and Home names the edition installed. The mod is not included: get version 1.5.2 from its author. [How it works](https://github.com/desmou/MMX7Recomp/blob/v0.1.4/README.md#ns-edition)
- **Settings in the usual places.** The launcher's settings now sit in the tabs most PC games use: **Gameplay**, **Controls**, **Display** (window, frame rate, aspect ratio, VSync, HDR), **Graphics** (internal resolution, scaling filter, text and menus, motion blur) and **Interface** (FPS counter, button prompts). *Picture look* is now called **Scaling filter**, and **F2** switches to the next one during play.

This version builds the game again from the disc image your installation kept, which takes a few minutes. Saves and settings are kept. Accept the update when it is offered, or click **Build & updates → Check for Updates…**.

### Download

- **Windows x64.** Open the standalone EXE, click **Choose ISO…**, choose Standard or Portable and select a writable folder. First setup needs internet and about 2 GB beyond your image. [Windows launcher](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.4/Mega-Man-X7-Recomp-Windows-x64.exe)
- **RecompLauncher.** Extract the ZIP to a library folder, keeping the EXE and `recomplauncher.json` together, then choose **Add a build**. [Windows x64 ZIP](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.4/Mega-Man-X7-Recomp-v0.1.4-Windows-x64.zip)
- **Linux (experimental).** [Linux x64 archive](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.4/Mega-Man-X7-Recomp-v0.1.4-Linux-x64.tar.gz)
- **Source archives.** GitHub supplies the source for this tag. [Tagged source](https://github.com/desmou/MMX7Recomp/tree/v0.1.4)

### Known limitations

Tested so far: automated, muted runs from power-on into the intro stage and, opened with a test patch, the other stages, a boss fight, a character switch and the ride chaser; a memory card save loaded back in a new process; the music's speed measured against the disc's files; in widescreen, a run from a boss fight through the menu to the save screen; for N's Edition, automated runs through its opening, title and intro stage in 4:3 and 16:9. Sound by ear, a controller in the hand, a complete playthrough of either edition, AMD and Intel graphics cards, Windows 10 and HDR remain open. [Player guide](https://github.com/desmou/MMX7Recomp/blob/v0.1.4/README.md#known-limitations) · [Component notices](https://github.com/desmou/MMX7Recomp/blob/v0.1.4/THIRD_PARTY.md)
