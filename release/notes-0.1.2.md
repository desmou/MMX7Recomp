# Mega Man X7 Recomp v0.1.2

Play the USA PlayStation 2 edition of *Mega Man X7* on Windows x64. The launcher builds a native game on your PC from your own disc.

> **USA PlayStation 2 disc required.** Use an `.iso` image of your own disc (`SLUS-20487`).

### Fixed in this release

- **Menus after a stage hold still in widescreen.** With widescreen on, the boxes of the menu after a stage (Retry, Stage Select, Save, End Game, and Alia's "Access from" window) and of the save screen jumped from side to side. These screens draw a few shapes into the picture the fight had used, and those shapes counted as 3D play, so the screen was treated as play on one frame and as a 2D screen on the next. Such shapes now count as 3D only in a frame with other 3D, and these screens are shown as steady 4:3 pictures, as with widescreen off.
- **Round boss portraits on the stage select.** With widescreen on, the boss portraits and the frame around the globe were stretched wide, because they were treated as part of the 3D. They now keep their shape like the rest of the 2D, and a little more of the base's console shows at the sides.

The launcher builds the game again once from the disc image your installation kept: accept the update when it is offered, or click **Build & updates → Check for Updates…**. Saves and settings are kept.

### Download

- **Windows x64.** Open the standalone EXE, click **Choose ISO…**, choose Standard or Portable and select a writable folder. First setup needs internet and about 2 GB beyond your image. [Windows launcher](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.2/Mega-Man-X7-Recomp-Windows-x64.exe)
- **RecompLauncher.** Extract the ZIP to a library folder, keeping the EXE and `recomplauncher.json` together, then choose **Add a build**. [Windows x64 ZIP](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.2/Mega-Man-X7-Recomp-v0.1.2-Windows-x64.zip)
- **Linux (experimental).** [Linux x64 archive](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.2/Mega-Man-X7-Recomp-v0.1.2-Linux-x64.tar.gz)
- **Source archives.** GitHub supplies the source for this tag. [Tagged source](https://github.com/desmou/MMX7Recomp/tree/v0.1.2)

### Known limitations

Tested so far: automated, muted runs from power-on into the intro stage and, opened with a test patch, the other stages, a boss fight, a character switch and the ride chaser; a memory card save loaded back in a new process; the music's speed measured against the disc's files; in widescreen, a run from a boss fight through the menu to the save screen. Sound by ear, a controller in the hand, a complete playthrough, AMD and Intel graphics cards, Windows 10 and HDR remain open. [Player guide](https://github.com/desmou/MMX7Recomp/blob/v0.1.2/README.md#known-limitations) · [Component notices](https://github.com/desmou/MMX7Recomp/blob/v0.1.2/THIRD_PARTY.md)
