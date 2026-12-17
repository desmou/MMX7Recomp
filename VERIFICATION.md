# Windows player verification

## Reproduce

Extract the RecompLauncher ZIP into an empty folder. From PowerShell in this project, set `$package` to that folder and run the following. The data folder below is local to the test. The SDL dummy audio device keeps the test muted while the sound chip continues to produce PCM.

```powershell
$package = (Resolve-Path '.\player-package').Path
$exe = Join-Path $package 'Mega-Man-X7-Recomp-Windows-x64.exe'
$iso = (Get-Item -LiteralPath '.\Mega Man X7 (USA).iso').FullName
$env:RECOMPLAUNCHER_DATA = Join-Path $package 'recompdata'
$env:MMX7_NO_AUDIO = '1'
$env:SDL_AUDIODRIVER = 'dummy'
& $exe --prepare-content "--game=$iso" | Out-Host
if ($LASTEXITCODE) { throw 'Disc setup failed. See recompdata\logs\setup.log.' }
$region = Get-ChildItem (Join-Path $env:RECOMPLAUNCHER_DATA 'Installations') -Directory |
    ForEach-Object { Join-Path $_.FullName 'SLUS-20487' } |
    Where-Object { Test-Path (Join-Path $_ 'ready') } | Select-Object -First 1
python -B tests/verify_player.py $region
& $exe --play --windowed --scale=1 --aspect=4:3 --fps=off | Out-Host
```

`verify_player.py` starts the installed game five times, each a new muted process with the clock fixed. It plays from power-on through the title into the intro stage and makes a quick save there by the path F5 takes. A second process loads it by the path F8 takes, and the picture 300 fields later must equal the one of the run that never stopped. A test patch then starts the new game in Tornado Tonion's room and holds Axl's health full. Plain presses beat the boss, and after the results the game's own Save formats a fresh card and saves to its first slot. A last process boots with that card, loads the slot from Continue and must arrive at the stage select. Every run must reach its last field with no missing native code. Each invocation creates its own folder under `work/verification`, and the test patch is written there: it is not part of any build. The runner can also be started directly in the installed region with `build\native-mmx7\ps2run.exe --disc games/mmx7/disc.iso --game-dir games/mmx7 --window`.

## Recorded results

| Area | Observation |
| --- | --- |
| Disc | USA ISO, 1,273,069,568 bytes, CRC32 `f072e2c9`. Redump could not be reached, so these values have not been compared with its entry. The image boots `SLUS_204.87`, SHA-256 `d19dd2e618fa62ed81aa6534d9d3d34155c2866cc0f9a4e31849d63f97deab53`, one load segment at `0x100000` and no code loaded later. Synthetic images in the unit tests produce the messages for a file that is not a PlayStation 2 image, a missing `SYSTEM.CNF`, another game's serial and a changed boot program. |
| Local setup | From empty folders, the release package built the game from the ISO with no test run, both through RecompLauncher's commands (`--prepare-content --game=` with `RECOMPLAUNCHER_DATA` set) and as a Portable install (`--install Portable`, then `--prepare`). The two were run at the same time and took 2.8 and 3.0 minutes, each including 283.5 MB of tool downloads; the managed one alone took 2 minutes. `--play` opened the game in a window at 59.7 fps and the launcher closed with it. `verify_player.py` passed against both installations. Standard installation, shortcuts and an earlier install's detection are covered by `tests/windows_install.ps1` with an isolated registry and Start menu. |
| Native execution | The translator wrote 207 units of 16 KiB from the boot program. Setup writes 33 VU1 program images from the boot program, using the positions recorded in `scripts/mmx7-vu-layouts.txt` from power-on through the intro stage, at the starts of stages 4, 5 and 9, in the boss fight and on the stage select, and the build compiles 38 VU1 programs, five of them jump targets. The game uses no VU0 program. No run below reported missing native code. A vector program the build does not know is compiled while the game runs. |
| Scenes, from power-on | Presses alone reached the memory card notice, the Capcom logo, the opening film (`OP_60_E.PSS`), the attract film (`MOVIE_60.PSS`), the title, Game Start, the new game's film and narration, and the intro stage with Axl: the side view, the 3D corridor and the final security door. The door's puzzle (hit the orb while it is red) was not solved by the automated runs, so the stages after it were not reached in play. |
| Scenes, with a test patch | A patch that writes the game's stage byte (`0xE430D1`) while the new game starts opened the highway and the eight Maverick stages. Stage 4 (Tornado Tonion) is in 3D and stage 5 (Splash Warfly) is a side view, and both were played into their first areas. Stage 9 starts on Ride Boarski's ride chaser. In stage 3, L2 changed Axl for Zero. With the area byte (`0xE430D2`) as well, stage 4 started in the boss's room: his introduction, the WARNING, the fight to the end with Axl's health held full by a second patch, the results with the Hunter rank, and the menu after it, whose Stage Select and Save were both used. |
| Widescreen | Sixteen scenes were logged in 16:9, frame by frame. The side view, the corridor, the security door with its lock-on marks, the navigator's message, stages 1, 3, 4 and 5, the ride chaser and the stage select were 16:9 in every frame, with the status display at the screen's edges; the boss fight was too, apart from 57 frames with no 3D in them, which stay 4:3. The title, options, status screen, stage 2's briefing and the results stayed 4:3 as intended. Ultrawide was looked at in 32:9 (side view, corridor, ride chaser) and 21:9 (stage 3, the boss fight). At 32:9 the side view shows black beyond the stage's scenery at its far left. |
| 4:3 identity | A build with the widescreen toggle and one without it were compared in 4:3 over 386 captures: 140 from power-on to field 14,000, 30 in the 3D corridor, 32 each in stages 4 and 5 and on the ride chaser, 60 in the boss fight, 20 each at the character switch, the stage select and the results. All 386 pairs were byte-identical. |
| Storage | The game's Save formatted an 8,650,752-byte card and saved to its first slot, with 1,618 page writes. A new process read the card (81 page reads), loaded the slot from Continue and arrived at the stage select. A quick save in the intro stage (the F5 path), loaded in a new process (the F8 path), gave a picture byte-identical to the uninterrupted run's 300 fields later. |
| Shared runtime | The runtime changes made for this game were built into Galerians: Ash and Mega Man X8 and compared with builds of the runtime tag before them, with the same presses and a fixed clock. Galerians: Ash gave identical captures over 6,000 fields in 4:3 and 16:9 (120 of 120 each). Mega Man X8 booted and gave identical captures through field 7,700 with identical widescreen decisions; from field 7,800, two runs of the same build already differ from each other, with the older runtime too. |
| Display | Windows build 26300, Core i9-12900K, GeForce RTX 5080, D3D12. Every run above was headless at 1×. |

Not tested: sound by ear, play by hand, a physical controller, the launcher's window and pages, a game window or fullscreen, the higher resolutions, the 120/180/240 frame rates, HDR, updates through the launcher, Linux, Windows 10 and AMD or Intel graphics. No long session was tried: the longest chain of runs reached about 36,000 fields (ten minutes) of game time. The intro stage's door, the stages reached in the game's own order, a ride armor and a complete playthrough remain unverified. Button prompts were checked on the Button Settings screen only. Disc images, translated code, states, cards and captures stay outside the packages.
