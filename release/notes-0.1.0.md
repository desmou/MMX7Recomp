# Mega Man X7 Recomp v0.1.0 — First Windows Preview

Play the USA PlayStation 2 edition of *Mega Man X7* on Windows x64. The launcher builds a native game on your PC from your own disc.

> **USA PlayStation 2 disc required.** Use an `.iso` image of your own disc (`SLUS-20487`).

### In this first release

- The game is translated to native code and drawn through Direct3D 12 at 1 to 6 times the console's resolution, up to 4K and beyond.
- The vector programs that draw its 3D are taken from the disc's boot program, so setup builds the game without playing it first.
- **Widescreen** shows more of each stage at the sides, in its side-view and its 3D parts, and **Ultrawide** fills the window up to 32:9; text and menus keep their shape, the gauges move to the screen's edges, and films and the title stay 4:3.
- **Motion blur**: the game draws a half-height picture for each half of a TV picture. On, by default, blends each with the one before, as a TV showed them; off shows each as it is.
- **Button prompts** shows the buttons of Options > Button Settings as PlayStation, Xbox or Nintendo Switch buttons, following your controller.
- Six picture looks, HDR, quick saves on **F5** and **F8**, and a quick menu on **F1** for the settings and keys.
- Keyboard, mouse and controller input, with every binding in `keys.ini`.
- The launcher updates itself: it checks once a day, and accepts only releases signed with the project's key.

### Download

- **Windows x64.** Open the standalone EXE, click **Choose ISO…**, choose Standard or Portable and select a writable folder. First setup needs internet and about 2 GB beyond your image. [Windows launcher](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.0/Mega-Man-X7-Recomp-Windows-x64.exe)
- **RecompLauncher.** Extract the ZIP to a library folder, keeping the EXE and `recomplauncher.json` together, then choose **Add a build**. [Windows x64 ZIP](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.0/Mega-Man-X7-Recomp-v0.1.0-Windows-x64.zip)
- **Linux (experimental).** [Linux x64 archive](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.0/Mega-Man-X7-Recomp-v0.1.0-Linux-x64.tar.gz)
- **Source archives.** GitHub supplies the source for this tag. [Tagged source](https://github.com/desmou/MMX7Recomp/tree/v0.1.0)

### Known limitations

Tested so far: automated, muted runs only, from power-on into the intro stage and, opened with a test patch, the other stages, a boss fight, a character switch and the ride chaser; a memory card save loaded back in a new process. Sound, a controller in the hand, a complete playthrough, AMD and Intel graphics cards, Windows 10 and HDR remain open. [Player guide](https://github.com/desmou/MMX7Recomp/blob/v0.1.0/README.md#known-limitations) · [Component notices](https://github.com/desmou/MMX7Recomp/blob/v0.1.0/THIRD_PARTY.md)
