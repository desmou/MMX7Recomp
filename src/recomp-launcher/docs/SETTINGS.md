# Settings: the tabs, where each setting goes, and rebuilds

Read this before adding, moving, renaming or removing a setting, in the launcher or in a game's `release/game.json`. It
holds for every game on the shared launcher. `tests/test_profile.py` checks that the tab table below matches the launcher.

## The tabs

The sidebar is always, in this order: **Home**, the settings tabs, **Build & updates**. The settings tabs are the ones
most PC games use, in the same order in every game:

| Tab | What it is for | The launcher's own | A game's own setting goes here when it changes | Room for a game's own |
| --- | --- | --- | --- | --- |
| Gameplay | How the game behaves and plays | The saves note, Open saves folder, the during-play keys line | Difficulty, speed, skips, the camera's behaviour, a fix or enhancement that changes play | 2 |
| Controls | How the player operates the game | The keyboard and controller cards, Stick dead zone, Edit keys… | How input behaves: hold or toggle, inversion, vibration | 2 |
| Display | How the picture reaches the screen | Window mode, Frame rate, Aspect ratio, VSync, HDR, HDR paper white, HDR highlights; the `display_hint` note | (full: nothing more goes here) | 0 |
| Graphics | How the picture is made | Internal resolution, Scaling filter, Text and menus; the `graphics_hint` note | Motion blur, filters, effects, rendering choices | 3 |
| Audio | Sound | (none) | Music, voices, output | 6 |
| Interface | What is drawn over the picture | FPS counter, Button prompts | The status display, prompts, notices | 4 |
| Accessibility | Accommodations for different players | (none) | Colours, contrast, flashing, text size, input assistance | 6 |

- A tab with nothing on it for a game is left out of that game's sidebar. Today that means Audio and Accessibility, which
  show only when a game puts one of its own settings there.
- Never give a game a tab of its own, rename a tab or change the order. A new kind of setting fits one of these tabs.
- When it is not clear where a setting goes, put it where a player would look for it first, whichever part of the
  program carries it out. The three easily confused tabs: **Display** decides how the game's image reaches the screen,
  **Graphics** how that image is made, **Interface** what information is drawn over it.

| Setting | Tab | Why |
| --- | --- | --- |
| Aspect ratio, widescreen | Display | The image's shape on the screen |
| Frame rate, VSync | Display | How pictures are shown on the screen |
| HDR | Display | The screen's brightness range |
| Internal resolution | Graphics | The size the game draws at, not the screen's resolution |
| Scaling filter | Graphics | How the drawn picture is enlarged |
| Motion blur | Graphics | How the picture is made |
| FPS counter | Interface | Drawn over the picture |
| Button prompts | Interface | Information drawn by the game |
| Stick dead zone | Controls | Input |
| A free camera | Gameplay | The camera counts as gameplay |
| Saves, quick save and load | Gameplay | Playing the game |

**Room.** The last column is `PAGES` in `tools/recomp_profile.py`: how many of a game's own settings fit below the
launcher's on that tab. `recomp_profile.check` refuses a game's setting on a tab that is full, or on a name that is not a
tab. If a setting belongs on a full tab, lay that page out again in `windows/LauncherWin.cpp` and raise the number.
Don't put the setting on a wrong tab to save room. Then check the page in pictures (below).

## Names

- Use the words players know from PC games, and avoid TV words: "Internal resolution", "Scaling filter", "Aspect ratio",
  "VSync", not "Picture", "Picture look" or "Picture shape".
- A setting's label says what it changes. Its choices say the result, and "Original (…)" or "The game's own" marks the
  console's behaviour.
- The same name everywhere the setting appears: the launcher, the in-game quick menu (F1), the message a key shows,
  `keys.ini` and its comments, the game's README and `recomplauncher.json`. A key that steps through the choices is
  named for the step: "F2 next scaling filter". (The runtime's quick menu and messages still say "Picture look",
  "Resolution" and "Picture shape" until the runtime takes the new words.)

## Adding a setting

**A game's own on/off setting.** This is an entry in `options` in the game's `release/game.json`: `name` (the keys.ini
line and the `--name=on|off` Play option), `label`, `page` (its tab), `default`, `choices` and an optional `menu` word
for the Linux help. The game's runtime must read `name = on|off` from keys.ini and switch it as the game runs. Also add it
to `recomplauncher.json`'s settings and to the game's README, in the README section for its tab.

**A setting for every game.** Add it to `windows/LauncherWin.cpp` (its field on its tab, the `Settings` it reads and
writes in keys.ini, its Play option), `linux/launcher_linux.sh` (the Play option and `set_key`), the runtime (keys.ini,
the quick menu) and the README's table here.

**Check it in pictures.** Capture each changed tab with PrintWindow on the launcher's own window, never with a screen
capture. Capture it before setup (the "unlock after disc setup" notes) and with a game installed. Nothing may overlap or
run past the frame, and the sidebar must stay above the status line.

## Settings that need a rebuild

The game is compiled from the player's disc on the player's PC, so some changes seem to need a new build. The rules:

1. **A setting never needs a rebuild.** Everything on a settings tab, in the quick menu, in keys.ini or in
   `recomplauncher.json` takes effect at once or at the next start of the game.
2. **A change to the game's code is built in once and switched while the game runs.** The runtime fork's toggle files
   translate a change into the game beside the original code, and the runtime chooses between them as the game runs. A
   widescreen patch works so: it is in every build, and Aspect ratio switches it during play. A fix, a restoration of
   the original behaviour or an enhancement written so becomes an ordinary setting on its tab. An `always` toggle is a
   permanent fix of the port, not a setting.
3. **What only a new build can give is an installation choice, not a setting.** Today that is a different game
   program: a mod's patched disc, another edition. It goes on **Build & updates** (Set up from disc or patch…, from the
   profile's `editions`), never on a settings tab. Home names what is installed, and the build records it (the edition
   on the `ready` marker's second line). If it changes what the saves hold, it has its own memory card and folder.
4. **When such a choice is offered:**
   - Say what it costs before it starts (the profile's `build_time`).
   - Keep the current build playable until the new one is ready (each build goes into a new folder).
   - Keep the choice with the build, never in keys.ini.
   - Never offer it in the quick menu or in `recomplauncher.json`'s settings, since neither can rebuild. RecompLauncher
     gets it through `--prepare-content --game=<file>`.

**Rebuild game** on Build & updates is not a setting: it compiles the vector programs recorded during play, which only
makes scenes faster.
