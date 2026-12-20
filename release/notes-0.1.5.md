# Mega Man X7 Recomp v0.1.5

Play the USA PlayStation 2 edition of *Mega Man X7* on Windows x64. The launcher builds a native game on your PC from your own disc.

> **USA PlayStation 2 disc required.** Use an `.iso` image of your own disc (`SLUS-20487`).

### Changed in this release

- **The launcher's version 2.** Its pages and settings are the same. Underneath, setup, updates and the folders it keeps are now one program for this project's recompilations on every console, so a fix to one reaches all of them.
- **Tidier Standard installations.** The first start after this update moves the built game and its tools from `%LOCALAPPDATA%\Programs\Mega Man X7 Recomp\Data` to `%LOCALAPPDATA%\Mega Man X7 Recomp`, and leaves a link in their place. Your memory cards, quick saves and settings stay where they are, in `%APPDATA%\Mega Man X7 Recomp`. The launcher says once where things went, and `logs\moved.log` lists each step. Portable installations and RecompLauncher's are left as they are.
- **A Linux launcher with a window.** On Linux the launcher is now one program with the same pages and settings as the Windows launcher, instead of a script for the terminal. It still answers the same commands in a terminal (`help` lists them).

This version changes only the launcher: the game is not built again, and saves and settings are kept. Accept the update when it is offered, or click **Build & updates → Check for Updates…**.

### Download

- **Windows x64.** Open the standalone EXE, click **Choose ISO…**, choose Standard or Portable and select a writable folder. First setup needs internet and about 2 GB beyond your image. [Windows launcher](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.5/Mega-Man-X7-Recomp-Windows-x64.exe)
- **RecompLauncher.** Extract the ZIP to a library folder, keeping the EXE and `recomplauncher.json` together, then choose **Add a build**. [Windows x64 ZIP](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.5/Mega-Man-X7-Recomp-v0.1.5-Windows-x64.zip)
- **Linux (experimental).** [Linux x64 archive](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.5/Mega-Man-X7-Recomp-v0.1.5-Linux-x64.tar.gz)
- **Source archives.** GitHub supplies the source for this tag. [Tagged source](https://github.com/desmou/MMX7Recomp/tree/v0.1.5)

### Known limitations

Tested so far: automated, muted runs from power-on into the intro stage and, opened with a test patch, the other stages, a boss fight, a character switch and the ride chaser; a memory card save loaded back in a new process; for N's Edition, automated runs through its opening, title and intro stage; updates from real 0.1.4 installations. Sound by ear, a controller in the hand, a complete playthrough of either edition, AMD and Intel graphics cards, Windows 10, HDR and the Linux launcher on a real Linux PC remain open. [Player guide](https://github.com/desmou/MMX7Recomp/blob/v0.1.5/README.md#known-limitations) · [Component notices](https://github.com/desmou/MMX7Recomp/blob/v0.1.5/THIRD_PARTY.md)
