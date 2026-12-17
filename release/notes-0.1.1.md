# Mega Man X7 Recomp v0.1.1

Play the USA PlayStation 2 edition of *Mega Man X7* on Windows x64. The launcher builds a native game on your PC from your own disc.

> **USA PlayStation 2 disc required.** Use an `.iso` image of your own disc (`SLUS-20487`).

### Fixed in this release

- **Music and voices at the right speed.** From the title on, the music and the narration played too fast and skipped ahead. After the opening film the game clears a piece of sound memory where an unused voice was parked, and that voice ran on until it reached the music's buffer, where it set off the music's refill four times too often. Sound memory now starts with the silent loop the console's BIOS leaves behind, which holds the voice as on the console. The title and stage music now play at exactly the speed of their files.
- **A steady picture, and your frame rate in play.** The title and play shook up and down by a few pixels, and with a frame rate above 60 chosen they stayed at 60, as only the films followed it. The game drew every other picture half a line lower, for an interlaced TV. Both are now drawn at the same height, so the picture is steady and the frame rate you choose applies on the title and in play.
- **Film subtitles no longer flash.** The game draws each subtitle onto a film picture that is already on screen, which a TV's picture still caught in time. Shown whole, each film picture appeared for a moment without its subtitle. The subtitle is now drawn before the picture is shown.

The launcher builds the game again once from the disc image your installation kept: accept the update when it is offered, or click **Build & updates → Check for Updates…**. Saves and settings are kept.

### Download

- **Windows x64.** Open the standalone EXE, click **Choose ISO…**, choose Standard or Portable and select a writable folder. First setup needs internet and about 2 GB beyond your image. [Windows launcher](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.1/Mega-Man-X7-Recomp-Windows-x64.exe)
- **RecompLauncher.** Extract the ZIP to a library folder, keeping the EXE and `recomplauncher.json` together, then choose **Add a build**. [Windows x64 ZIP](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.1/Mega-Man-X7-Recomp-v0.1.1-Windows-x64.zip)
- **Linux (experimental).** [Linux x64 archive](https://github.com/desmou/MMX7Recomp/releases/download/v0.1.1/Mega-Man-X7-Recomp-v0.1.1-Linux-x64.tar.gz)
- **Source archives.** GitHub supplies the source for this tag. [Tagged source](https://github.com/desmou/MMX7Recomp/tree/v0.1.1)

### Known limitations

Tested so far: automated, muted runs from power-on into the intro stage and, opened with a test patch, the other stages, a boss fight, a character switch and the ride chaser; a memory card save loaded back in a new process; the music's speed measured against the disc's files. Sound by ear, a controller in the hand, a complete playthrough, AMD and Intel graphics cards, Windows 10 and HDR remain open. [Player guide](https://github.com/desmou/MMX7Recomp/blob/v0.1.1/README.md#known-limitations) · [Component notices](https://github.com/desmou/MMX7Recomp/blob/v0.1.1/THIRD_PARTY.md)
