#!/usr/bin/env bash
# Setup worker of the Linux launcher: builds Mega Man X7 (USA) on this PC from the player's own disc image, with the
# compiler, CMake, Ninja, Python and SDL2 of the system (the Windows worker, prepare_windows.ps1, downloads its own; a
# Linux system installs them from its packages). It prints "progress <0-1> <step>" lines between the tools' own output.
#
#   prepare_linux.sh --build-root <dir> (--image <file> | --reuse <folder>) [--patch <file>] [--built]
#
#   --image <file>      the player's .iso (first setup, or a new copy)
#   --reuse <folder>    build from the disc image an earlier installation kept, instead of --image
#   --patch <file>      a mod's xdelta patch: applied to the retail disc given by --image or --reuse, and the mod is built
#   --build-root <dir>  where the installation goes: <dir>/SLUS-20487 is made and filled
#   --built             the launcher found a finished build: return at once when the same image is given again
#   --check-tools       only check that the build's tools and libraries are installed
#
# The game may be the retail disc or a known mod of it (check_disc.py's EDITIONS): the "ready" marker's second line names
# the one built, so the launcher gives a mod its own memory card and saves.
# Steps: check that the image is the USA disc or a known mod's (check_disc.py), check the tools, copy the translator's source into the
# installation, link the image into it, then run build_game.sh there. The graphics library build_game.sh downloads
# (wgpu-native, checked against its SHA-256) is kept in ~/.cache/mega-man-x7-recomp for later builds.
if [ -z "${BASH_VERSION:-}" ] || [ "${BASH_VERSINFO:-0}" -lt 4 ]; then
  echo "Linux setup: this script needs bash 4 or newer" >&2; exit 1
fi
set -euo pipefail

Serial=SLUS-20487
Game=mmx7

say() { printf '%s\n' "$*"; }
step() { say "progress $1 $2"; }
failed=0
fail() { failed=1; say "Linux setup: $*"; exit 1; }
on_exit() {
  local code=$?
  [ "$code" = 0 ] || [ "$failed" = 1 ] || [ "$code" = 3 ] || say "Linux setup: The build stopped. The lines above say where."
}
trap on_exit EXIT

image= reuse= patch= build_root= built=0 check_tools=0
while [ $# -gt 0 ]; do
  case "$1" in
    --image) image="${2:?--image needs a file}"; shift ;;
    --reuse) reuse="${2:?--reuse needs a folder}"; shift ;;
    --patch) patch="${2:?--patch needs a file}"; shift ;;
    --build-root) build_root="${2:?--build-root needs a folder}"; shift ;;
    --built) built=1 ;;
    --check-tools) check_tools=1 ;;
    *) fail "unknown option $1" ;;
  esac
  shift
done

here="$(cd "$(dirname "$0")" && pwd)"
source_dir="$(dirname "$here")"
# The release archive keeps the translator beside the scripts (Source/ps2-native-recomp); a source checkout keeps it in src/.
translator="$source_dir/ps2-native-recomp"
[ -f "$translator/scripts/port.sh" ] || translator="$source_dir/src/ps2-native-recomp"
[ -f "$translator/scripts/port.sh" ] || fail "The launcher files are incomplete. Unpack the release archive again."

# The commands that install what is missing, for the package manager this system has.
install_hint() {
  if command -v apt-get > /dev/null; then
    say "  sudo apt install clang cmake ninja-build python3 libsdl2-dev pkg-config curl unzip libvulkan1 mesa-vulkan-drivers"
    say "  (Ubuntu 22.04 and Debian 12 ship a clang that is too old: add clang-18 and libc++-18-dev from apt.llvm.org)"
  elif command -v dnf > /dev/null; then
    say "  sudo dnf install clang cmake ninja-build python3 SDL2-devel pkgconf curl unzip vulkan-loader mesa-vulkan-drivers"
  elif command -v pacman > /dev/null; then
    say "  sudo pacman -S --needed clang cmake ninja python sdl2 pkgconf curl unzip vulkan-icd-loader"
  elif command -v zypper > /dev/null; then
    say "  sudo zypper install clang cmake ninja python3 SDL2-devel pkg-config curl unzip libvulkan1 Mesa-vulkan-device-select"
  else
    say "  clang 17 or newer, CMake 3.20 or newer, Ninja, Python 3, the SDL2 development files, curl and unzip"
  fi
}

check_tools() {
  local missing=()
  [ "$(uname -s)" = Linux ] || fail "This setup is for Linux. On Windows use the Windows launcher."
  case "$(uname -m)" in x86_64|amd64) ;; *) fail "The build needs an x64 (Intel or AMD) PC; this one is $(uname -m)." ;; esac
  command -v python3 > /dev/null && python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2> /dev/null || missing+=("Python 3.8 or newer (python3)")
  if command -v cmake > /dev/null; then
    local cmake_version
    cmake_version="$(cmake --version | head -n 1 | grep -oE '[0-9]+\.[0-9]+' | head -n 1)"
    [ "$(printf '%s\n3.20\n' "$cmake_version" | sort -V | head -n 1)" = 3.20 ] || missing+=("CMake 3.20 or newer (this one is $cmake_version)")
  else
    missing+=("CMake (cmake)")
  fi
  command -v ninja > /dev/null || command -v ninja-build > /dev/null || missing+=("Ninja (ninja)")
  # clang++ or clang++-NN, as cxx.sh looks for them (not WSL's view of a Windows clang++.exe on the PATH)
  local compilers
  compilers="$(compgen -c clang++ || true)"
  if [ -z "${CXX:-}" ] && ! grep -qxE 'clang\+\+(-[0-9]+)?' <<< "$compilers"; then missing+=("the clang C++ compiler (clang++)"); fi
  if ! { command -v pkg-config > /dev/null && pkg-config --exists sdl2; } && ! command -v sdl2-config > /dev/null; then
    missing+=("the SDL2 development files (libsdl2-dev, SDL2-devel or sdl2)")
  fi
  command -v curl > /dev/null || missing+=("curl")
  command -v unzip > /dev/null || missing+=("unzip")
  if [ ${#missing[@]} -gt 0 ]; then
    say "The build needs these, which are not installed:"
    for item in "${missing[@]}"; do say "  - $item"; done
    say "Install them with your package manager, for example:"
    install_hint
    fail "Install the missing tools, then run setup again."
  fi
  # Ninja under its Fedora name only: CMake and port.sh call "ninja".
  if ! command -v ninja > /dev/null; then
    mkdir -p "$tool_bin"
    ln -sf "$(command -v ninja-build)" "$tool_bin/ninja"
    export PATH="$tool_bin:$PATH"
  fi
  local libraries
  libraries="$(ldconfig -p 2> /dev/null || true)"
  if [[ "$libraries" != *libvulkan.so.1* ]] && ! ls /usr/lib*/libvulkan.so.1 /usr/lib/*/libvulkan.so.1 > /dev/null 2>&1; then
    say "Note: no Vulkan loader (libvulkan.so.1) was found. The game draws with Vulkan: install your graphics driver's Vulkan support."
  fi
}

free_kib() { df -Pk "$1" | awk 'NR == 2 { print $4 }'; }

# The game reads its data from the image while it runs, so the installation keeps one: a hard link (no extra space, and it
# stays when the player's own file is moved or deleted), or a copy when the image is on another file system.
set_disc_image() {
  local from="$1" to="$2"
  [ "$(realpath "$from")" != "$(realpath -m "$to")" ] || return 0
  mkdir -p "$(dirname "$to")"
  rm -f "$to.part"
  if ! ln "$from" "$to.part" 2> /dev/null; then
    local needed free
    needed=$(( $(stat -c %s "$from") / 1024 + 3 * 1024 * 1024 ))
    free=$(free_kib "$(dirname "$to")")
    if [ "$free" -lt "$needed" ]; then
      fail "Not enough free space to keep a copy of the disc image: $((free / 1048576)) GB free, about $((needed / 1048576)) GB needed. Free some space, or put the image on the same drive as the game folder."
    fi
    say "Copying the disc image into the game folder (it is on another drive)"
    cp --reflink=auto "$from" "$to.part"
  fi
  mv -f "$to.part" "$to"
}

cache="${MMX7_TOOL_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/mega-man-x7-recomp}"
tool_bin="$cache/bin"
if [ "$check_tools" = 1 ]; then check_tools; say "The build's tools are installed."; exit 0; fi
[ -n "$build_root" ] || fail "Give the folder for the installation (--build-root)."
[ -n "$image" ] || [ -n "$reuse" ] || fail "Give the disc image (--image) or an installation to build from (--reuse)."
# The disc is checked first, so a wrong file is named before anything is installed or built; that needs Python alone.
command -v python3 > /dev/null || { say "The build needs Python 3. Install it with your package manager, for example:"; install_hint; fail "Install Python 3, then run setup again."; }

root="$(realpath -m "$build_root")"
region="$root/$Serial"
game_folder="$region/games/$Game"
disc="$game_folder/disc.iso"
marker="$region/ready"
stamp_file="$region/verified-input.txt"

step 0.02 "Checking the disc image ($Serial)"
stamp=
if [ -n "$image" ]; then
  [ -f "$image" ] || fail "The disc image is not there: $image"
  image="$(realpath "$image")"
  stamp="$image|$(stat -c '%s|%Y' "$image")"
  if [ -n "$patch" ]; then
    [ -f "$patch" ] || fail "The patch is not there: $patch"
    patch="$(realpath "$patch")"
    stamp="$stamp|$patch|$(stat -c '%s|%Y' "$patch")"
  fi
  if [ "$built" = 1 ] && [ -f "$marker" ] && [ "$(cat "$stamp_file" 2> /dev/null)" = "$stamp" ]; then step 1 "Already built"; exit 0; fi
  checked="$image"
else
  checked="$(realpath "$reuse")/games/$Game/disc.iso"
  [ -f "$checked" ] || fail "That installation no longer has its disc image. Select your disc image again."
fi
wrong() { failed=1; say "wrong-input game $1"; say "Linux setup: $1"; exit 3; }
if [ -n "$patch" ]; then
  [ -f "$patch" ] || fail "The patch is not there: $patch"
  patch="$(realpath "$patch")"
  [ "$(head -c 4 "$patch" | od -An -tx1 | tr -d ' \n')" = d6c3c400 ] || wrong "This file is not an xdelta patch. Select the mod's .xdelta file, or a disc image."
fi
code=0
reason_file="$(mktemp)"
identified="$(python3 -I "$here/check_disc.py" "$checked" 2> "$reason_file")" || code=$?
reason="$(cat "$reason_file")"
rm -f "$reason_file"
if [ "$code" = 3 ]; then wrong "$reason"; fi
[ "$code" = 0 ] || fail "${reason:-The disc image could not be checked.}"
printf '%s\n' "$identified" | grep -v '^edition ' || true
edition="$(printf '%s\n' "$identified" | sed -n 's/^edition \([^ ]*\).*/\1/p')"
if [ -n "$patch" ] && [ "$edition" != retail ]; then
  wrong "A patch goes on the unmodified USA retail disc, and this image is already a mod's. Select the image made from your own $Serial disc."
fi
check_tools

mkdir -p "$region"
exec 9> "$region/build.lock"
if command -v flock > /dev/null && ! flock -n 9; then fail "Another setup is building this installation. Wait for it to finish."; fi
rm -f "$marker"
free=$(free_kib "$region")
needed=$((1024 * 1024))
[ -z "$patch" ] || needed=$((needed + $(stat -c %s "$checked") / 1024))  # a patched disc is a new file in the installation
[ "$free" -ge "$needed" ] || fail "Not enough free space for the game's build: $((free / 1024)) MB free, about $((needed / 1024)) MB needed."

step 0.03 "Preparing the game folder"
cp -R "$translator/." "$region/"
if [ -n "$patch" ]; then
  step 0.05 "Applying the patch to your disc"
  mkdir -p "$game_folder"
  code=0
  reason_file="$(mktemp)"
  applied="$(python3 -I "$here/check_disc.py" --patch "$checked" "$patch" "$disc" 2> "$reason_file")" || code=$?
  reason="$(cat "$reason_file")"
  rm -f "$reason_file"
  if [ "$code" = 3 ]; then wrong "$reason"; fi
  [ "$code" = 0 ] || fail "${reason:-The patch could not be applied.}"
  printf '%s\n' "$applied" | grep -v '^edition ' || true
  edition="$(printf '%s\n' "$applied" | sed -n 's/^edition \([^ ]*\).*/\1/p')"
fi
if [ -n "$patch" ]; then
  :
elif [ -n "$image" ]; then
  set_disc_image "$image" "$disc"
else
  earlier="$(realpath "$reuse")/games/$Game"
  set_disc_image "$earlier/disc.iso" "$disc"
  # Vector programs recorded while the earlier build was played are compiled into this one.
  if [ "$earlier" != "$game_folder" ]; then
    for unit in vu1 vu0; do
      if [ -d "$earlier/$unit" ]; then mkdir -p "$game_folder/$unit"; cp -R "$earlier/$unit/." "$game_folder/$unit/"; fi
    done
  fi
fi

# Files saved by hand, for a PC without internet: the library downloads under their own names.
downloads="$region/downloads"
if [ -n "${MMX7_TOOL_ARCHIVES:-}" ]; then mkdir -p "$downloads"; cp -f "$MMX7_TOOL_ARCHIVES"/* "$downloads/"; fi
# The graphics library is fetched once and kept for later builds, under the digest of the script that pins it.
mkdir -p "$cache"
libraries="$cache/libraries-$(cat "$region/scripts/fetch_wgpu.sh" | sha256sum | cut -c1-16)"
third_party="$region/third_party"
if [ -d "$libraries" ] && [ ! -d "$third_party" ]; then cp -R "$libraries" "$third_party"; fi

options=()
if compgen -G "$game_folder/vu1/*.bin" > /dev/null; then options+=(--no-explore); fi
bash "$here/build_game.sh" "$region" "${options[@]}" || fail "The build stopped. The lines above say where."

for needed in "build/native-$Game/ps2run" "games/$Game/disc.iso"; do
  [ -f "$region/$needed" ] || fail "The build ended without $needed."
done
# CMake builds the program without its window when it finds no SDL2: such a game runs, but shows nothing.
# (The output goes into a variable: "grep -q" ends a pipe early, and under pipefail the writer's SIGPIPE fails the check.)
linked="$(ldd "$region/build/native-$Game/ps2run" 2> /dev/null || true)"
if command -v ldd > /dev/null && [[ "$linked" != *libSDL2* ]]; then
  fail "The game was built without its window, because CMake did not find SDL2. Install the SDL2 development files, then run setup again."
fi
if [ ! -d "$libraries" ] && [ -d "$third_party" ]; then
  pending="$libraries.$$.tmp"
  { cp -R "$third_party" "$pending" && mv "$pending" "$libraries"; } || rm -rf "$pending"
fi
rm -rf "$downloads"

printf '%s\n%s\n' "$Serial" "${edition:-retail}" > "$marker.tmp"
# A build from a kept disc (a rebuild, or a patch on it) leaves no stamp, so choosing the image of an earlier build
# again builds it again instead of finding it built.
if [ -n "$stamp" ]; then printf '%s' "$stamp" > "$stamp_file"; else rm -f "$stamp_file"; fi
mv -f "$marker.tmp" "$marker"
step 1 "Ready to play"
