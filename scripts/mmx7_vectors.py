#!/usr/bin/env python3
"""Places the vector programs of Mega Man X7 (USA), or of a known mod of it, where the translator takes them.

    mmx7_vectors.py <disc.iso> <game folder>

The game draws its 3D with VU1 programs, which it copies into the vector unit from its boot program SLUS_204.87 as it
runs. The translator cannot tell them from data by reading the program, so other games' setups play the game for a while
and record each program as it starts. mmx7-vu-layouts.txt holds, instead, where each program's bytes lie in the boot
program, the SHA-256 of the whole program and the names it is recorded under (positions and digests only, no code).
This builds them from the player's own disc, checks each against its digest and writes
<game folder>/vu1 (and vu0)/<key>_<address>.bin, as a test run would have recorded them.
"""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

FILE = "SLUS_204.87"
SIZE = 3553328
SHA256 = "d19dd2e618fa62ed81aa6534d9d3d34155c2866cc0f9a4e31849d63f97deab53"
# The known mods' programs (check_disc.py's EDITIONS) keep the retail disc's vector programs: each is still checked against
# its digest below.
MODS = {"67402532661a6d2cf0492b4ebd29d7427b68c68f1473457c902fedfe39f560ee"}
LAYOUTS = Path(__file__).with_name("mmx7-vu-layouts.txt")
MEMORY = {"vu0": 4096, "vu1": 16384}
# The files are given one fixed time, so the translator (which builds the earliest recorded copy of a program first) writes
# the same files on every PC; a program recorded later while playing is newer than all of these.
STAMP = 946684800  # 2000-01-01


def images(elf, text):
    """{(unit, name): bytes} from the layout text and the boot program; ValueError when anything does not match."""
    result = {}
    unit = image = None
    for number, line in enumerate(text.splitlines(), 1):
        fields = line.split()
        if not fields or fields[0].startswith("#"):
            continue
        if fields[0] in MEMORY:
            if image is not None:
                raise ValueError(f"line {number}: a layout without entries")
            if len(fields) < 3 or not re.fullmatch(r"[0-9a-f]{64}", fields[1]):
                raise ValueError(f"line {number}: expected a unit, a SHA-256 and ranges")
            unit, digest = fields[0], fields[1]
            image = bytearray(MEMORY[unit])
            for span in fields[2:]:
                parts = span.split(":")
                if len(parts) != 3 or not all(re.fullmatch(r"[0-9a-f]+", p) for p in parts):
                    raise ValueError(f"line {number}: a range is target:offset:size in hex")
                target, offset, size = (int(p, 16) for p in parts)
                if size == 0 or target + size > len(image) or offset + size > len(elf):
                    raise ValueError(f"line {number}: a range lies outside the vector memory or the boot program")
                image[target:target + size] = elf[offset:offset + size]
            if hashlib.sha256(image).hexdigest() != digest:
                raise ValueError(f"line {number}: the boot program gives another {unit} program than the retail disc")
        elif fields[0] == "entries" and image is not None:
            limit = MEMORY[unit]
            for name in fields[1:]:
                match = re.fullmatch(r"[0-9A-F]{16}_([0-9A-F]{4})", name)
                if not match or int(match[1], 16) >= limit or int(match[1], 16) % 8:
                    raise ValueError(f"line {number}: {name} is not a program name (<key>_<address>)")
                result[(unit, name)] = bytes(image)
            image = None
        else:
            raise ValueError(f"line {number}: expected vu0, vu1 or entries")
    if image is not None:
        raise ValueError("the last layout has no entries")
    return result


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__.strip())
    iso, game = Path(argv[1]), Path(argv[2])
    disc_py = Path(__file__).resolve().parents[1] / "ps2-native-recomp/scripts/disc.py"
    if not disc_py.is_file():  # the launcher's layout: the translator beside this scripts folder's parent
        disc_py = Path(game).resolve().parents[1] / "scripts/disc.py"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-I", str(disc_py), "extract", str(iso), tmp, FILE], check=True,
                       stdout=subprocess.DEVNULL)
        elf = (Path(tmp) / FILE).read_bytes()
    if len(elf) != SIZE or hashlib.sha256(elf).hexdigest() not in {SHA256, *MODS}:
        sys.exit(f"{FILE} on this disc differs from the USA retail disc and from the mods setup knows.")
    try:
        programs = images(elf, LAYOUTS.read_text(encoding="ascii"))
    except ValueError as error:
        sys.exit(f"{LAYOUTS.name}: {error}")
    written = 0
    for (unit, name), image in sorted(programs.items()):
        folder = game / unit
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / (name + ".bin")
        if target.is_file() and target.read_bytes() == image:
            continue
        part = target.with_suffix(".part")
        part.write_bytes(image)
        os.utime(part, (STAMP, STAMP))
        os.replace(part, target)
        written += 1
    count = len({image for image in programs.values()})
    print(f"vector programs: {count} built from {FILE}, {len(programs)} entries ({written} files written)")


if __name__ == "__main__":
    main(sys.argv)
