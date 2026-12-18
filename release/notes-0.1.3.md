# Mega Man X7 Recomp v0.1.3

Play the USA PlayStation 2 edition of *Mega Man X7* on Windows x64. The launcher builds a native game on your PC from your own disc.

> **USA PlayStation 2 disc required.** Use an `.iso` image of your own disc (`SLUS-20487`).

### Changed in this release

- **The downloaded launcher finds your installation.** Opening a newly downloaded launcher on a PC with a Standard installation used to offer Choose ISO… as if the game had never been set up. It now opens your installed launcher straight away, or, if your installation is older, asks whether to update it. Choose No to set up a separate installation instead.
- **Old builds no longer pile up.** Each version that changes the game builds it again and kept every earlier build, about 315 MB each. Once a new build is ready, an installation now keeps it and the one before it, so the previous version still opens from its own launcher, and removes anything older. Saves and settings are never touched.

This version changes only the launcher: the game is not built again, and saves and settings are kept. Accept the update when it is offered, or click **Build & updates → Check for Updates…**.

### Download

- **Windows x64.** Open the standalone EXE, click **Choose ISO…**, choose Standard or Portable and select a writable folder. First setup needs internet and about 2 GB beyond your image. [Windows launcher](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.3/Mega-Man-X7-Recomp-Windows-x64.exe)
- **RecompLauncher.** Extract the ZIP to a library folder, keeping the EXE and `recomplauncher.json` together, then choose **Add a build**. [Windows x64 ZIP](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.3/Mega-Man-X7-Recomp-v0.1.3-Windows-x64.zip)
- **Linux (experimental).** [Linux x64 archive](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.3/Mega-Man-X7-Recomp-v0.1.3-Linux-x64.tar.gz)
- **Source archives.** GitHub supplies the source for this tag. [Tagged source](https://github.com/desmou/MMX7Recomp/tree/v0.1.3)

### Known limitations

Tested so far: automated, muted runs from power-on into the intro stage and, opened with a test patch, the other stages, a boss fight, a character switch and the ride chaser; a memory card save loaded back in a new process; the music's speed measured against the disc's files; in widescreen, a run from a boss fight through the menu to the save screen; the launcher's handover and removal of old builds, in test folders. Sound by ear, a controller in the hand, a complete playthrough, AMD and Intel graphics cards, Windows 10 and HDR remain open. [Player guide](https://github.com/desmou/MMX7Recomp/blob/v0.1.3/README.md#known-limitations) · [Component notices](https://github.com/desmou/MMX7Recomp/blob/v0.1.3/THIRD_PARTY.md)
