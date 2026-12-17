#!/usr/bin/env bash
# Builds Mega Man X7 (USA) in one copy of ps2-native-recomp, from the disc image at games/mmx7/disc.iso (or the image
# given as the second argument, which port.sh links or copies there).
#
#   build_game.sh <tree> [<disc.iso>] [--explore]
#
# The game's vector programs are built from the disc's boot program (mmx7_vectors.py), so there is no test run.
# --explore      also play the opening and the intro stage headless first, recording any vector program or entry point
#                that is still missing (for maintainers; about 5 minutes). --no-explore, the default, is still accepted.
#
# Between the tools' own output it prints "progress <0-1> <step>" lines, as the MMX8 and Contra launchers expect.
set -euo pipefail
exec 2>&1

tree="${1:?usage: build_game.sh <tree> [<disc.iso>] [--explore]}"
shift
image=
explore=0
for option in "$@"; do
  case "$option" in
    --no-explore) explore=0 ;;
    --explore) explore=1 ;;
    -*) echo "build_game.sh: unknown option $option"; exit 2 ;;
    *) image="$(cd "$(dirname "$option")" && pwd)/$(basename "$option")" ;;
  esac
done
here="$(cd "$(dirname "$0")" && pwd)"
cd "$tree"
name=mmx7
game="games/$name"
runner="build/native-$name/ps2run"
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) runner="$runner.exe" ;; esac
py=python3; command -v python3 > /dev/null && python3 -c '' 2> /dev/null || py=python

say() { echo "progress $1 $2"; }

# The build never plays sound: the test run and the check at the end open no audio device.
export SDL_AUDIODRIVER=dummy

mkdir -p "$game"
[ -n "$image" ] || image="$game/disc.iso"
[ -e "$image" ] || { echo "No disc image: give one, or place it at $tree/$game/disc.iso"; exit 1; }
"$py" -I "$here/check_disc.py" "$image"

# Entry points the translator cannot find by reading the program alone: the program's global constructors, which its start-up
# code calls through a table at 0x45EBE0. They are addresses only; the code at them comes from the player's disc.
touch "$game/entries.txt"
sort -u "$here/mmx7-entries.txt" "$game/entries.txt" | tr -d '\r' | grep -v '^$' > "$game/entries.new" || true
mv -f "$game/entries.new" "$game/entries.txt"

# In widescreen the status display goes to the sides of the screen: the game folder's hud.txt names its texture pages
# (mmx7-hud.txt).
tr -d '\r' < "$here/mmx7-hud.txt" > "$game/hud.txt"
# The button prompts setting draws the game's button icons as another controller's: buttons.txt names them (mmx7-buttons.txt).
tr -d '\r' < "$here/mmx7-buttons.txt" > "$game/buttons.txt"
# The vector programs, from the boot program on the disc (mmx7_vectors.py, mmx7-vu-layouts.txt).
"$py" -I "$here/mmx7_vectors.py" "$image" "$game"

say 0.16 "Fetching the graphics and window libraries"
bash scripts/setup.sh --native-only

# With --explore, a test run waits through the opening film and the attract scenes to the title (about frame 9700), presses
# Start and Game Start, skips the new game's film and narration with Start, then plays the intro stage: right (and up, which
# is forward where the camera is behind the player), shooting and jumping. Start is not pressed in play: it opens the status
# screen.
# In 16:9 the camera's horizontal focal length is scaled by 3/4, so the 3D shows more at the sides (mmx7-widescreen.txt). Both
# halves of the interlaced picture are drawn at the same height (mmx7-picture.txt).
options=(--native-only --toggles "$here/mmx7-widescreen.txt" --toggles "$here/mmx7-picture.txt")
frames=30000
if [ "$explore" = 1 ]; then
  rm -rf "$game/shots"
  options+=(--frames "$frames" --press 9700:start --press 9900:cross --press 10400:start --press 10700:start)
  for ((f = 11000; f < frames; f += 120)); do options+=(--press "$f:up+right:110"); done
  for ((f = 11005; f < frames; f += 10)); do options+=(--press "$f:square"); done
  for ((f = 11030; f < frames; f += 50)); do options+=(--press "$f:cross:25"); done
else
  options+=(--no-explore)
fi

bash scripts/port.sh "$name" "$image" "${options[@]}" | while IFS= read -r line; do
  case "$explore:$line" in
    *":== [1/6]"*) say 0.20 "Reading the disc" ;;
    *":== [3/6]"*) say 0.21 "Translating the game's code" ;;
    1":== [4/6]"*) say 0.22 "Compiling the game" ;;
    1":[port] testing round"*) say 0.40 "Test run: recording the game's vector programs (the longest step)" ;;
    1":== [5/6]"*) say 0.90 "Translating the vector programs" ;;
    0":== [5/6]"*) say 0.24 "Translating the vector programs" ;;
    1":== [6/6]"*) say 0.92 "Compiling the finished game" ;;
    0":== [6/6]"*) say 0.25 "Compiling the game (the longest step)" ;;
  esac
  printf '%s\n' "$line"
done

[ -f "$runner" ] || { echo "The build ended without $runner."; exit 1; }

say 0.97 "Testing the finished game"
log="$game/check.log"
code=0
SDL_AUDIODRIVER=dummy "$runner" --disc "$game/disc.iso" --game-dir "$game" --frames 600 > "$log" 2>&1 || code=$?
if [ "$code" != 0 ] || ! grep -q 'frame limit reached' "$log"; then
  tail -n 15 "$log"
  echo "The finished game did not run its first 600 pictures (exit code $code). The whole output is in $tree/$log"
  exit 1
fi
echo "The game ran its first 600 pictures."
