#!/usr/bin/env python3
"""Checks that a disc image is Mega Man X7 (USA), with its retail game program or with a known mod's.

    check_disc.py <image.iso>
    check_disc.py --patch <retail.iso> <patch.xdelta> <out.iso>

The first form names the disc it found on its last line: "edition <id> <name>" (retail, or a mod of EDITIONS). The second
applies a mod's xdelta3 patch (vcdiff.py) to the player's retail disc, writes the result to <out.iso> and checks that it
is a known mod's disc, whole. Exit code 0: the disc is right (a note about an unusual size may be printed). Exit code 3:
the file is the wrong disc or patch, and the reason is printed on stderr. Exit code 1: a file could not be read or
written.
"""
import hashlib
import mmap
import os
from pathlib import Path
import re
import struct
import sys

SERIAL = "SLUS-20487"
BOOT_NAME = "SLUS_204.87"
BOOT_SIZE = 3553328
BOOT_SHA256 = "d19dd2e618fa62ed81aa6534d9d3d34155c2866cc0f9a4e31849d63f97deab53"
DISC_SIZE = 1273069568
DISC_CRC32 = "f072e2c9"
SECTOR = 2048
RETAIL = "retail"
# Mods that change the game program, each known by its program's SHA-256: id, name, and the SHA-256 and size of the whole
# disc its xdelta3 patch makes from the retail disc (a disc patched elsewhere is checked by its program only).
EDITIONS = {
    "67402532661a6d2cf0492b4ebd29d7427b68c68f1473457c902fedfe39f560ee":
        ("ns152", "N's Edition 1.5.2", "54b2423f9c0fdd5b9b56409254dd5263546c736a0ff0725239d192bd9b1024f7", 1273069568),
}
KNOWN = "Mega Man X7 (USA) or Mega Man X7 N's Edition 1.5.2"

NOT_ISO = "This file is not a PlayStation 2 disc image in .iso form. Convert a CHD or CSO copy of your disc to ISO first."
MODIFIED = (f"The game program on this disc differs from the USA retail disc ({SERIAL}) and from every mod setup knows. "
            f"Use an image made from your own disc: {KNOWN}.")
NOT_RETAIL = ("A patch goes on the unmodified USA retail disc, and this image is already a mod's. "
              f"Select the image made from your own {SERIAL} disc.")


class WrongDisc(Exception):
    pass


def read(stream, offset, count):
    stream.seek(offset)
    data = stream.read(count)
    if len(data) != count:
        raise WrongDisc("The disc image ends early. Make a complete image of your disc.")
    return data


def root_files(stream, size):
    """The files in the top folder of an ISO 9660 image: name -> (sector, size)."""
    if size < 20 * SECTOR:
        raise WrongDisc(NOT_ISO)
    volume = read(stream, 16 * SECTOR, SECTOR)
    if volume[0] != 1 or volume[1:6] != b"CD001":
        raise WrongDisc(NOT_ISO)
    root_sector, = struct.unpack_from("<I", volume, 158)
    root_bytes, = struct.unpack_from("<I", volume, 166)
    if root_bytes == 0 or root_bytes > 1 << 20:
        raise WrongDisc(NOT_ISO)
    folder = read(stream, root_sector * SECTOR, root_bytes)
    files = {}
    at = 0
    while at < len(folder):
        length = folder[at]
        if length == 0:  # records never cross a sector
            at = (at // SECTOR + 1) * SECTOR
            continue
        if at + 33 + folder[at + 32] > len(folder):
            break
        if not folder[at + 25] & 2:
            name = folder[at + 33:at + 33 + folder[at + 32]].decode("ascii", "replace").upper().split(";")[0]
            files[name] = struct.unpack_from("<I", folder, at + 2)[0], struct.unpack_from("<I", folder, at + 10)[0]
        at += length
    return files


def check(path):
    """Raises WrongDisc with the player's reason; returns a note, or an empty string, when the disc is right."""
    return identify(path)[0]


def identify(path):
    """(note, edition id, edition name); raises WrongDisc with the player's reason."""
    with open(path, "rb") as stream:
        stream.seek(0, 2)
        size = stream.tell()
        files = root_files(stream, size)
        if "SYSTEM.CNF" not in files or files["SYSTEM.CNF"][1] > 4096:
            raise WrongDisc("This image has no SYSTEM.CNF, so it is not a PlayStation 2 game disc.")
        config = read(stream, files["SYSTEM.CNF"][0] * SECTOR, files["SYSTEM.CNF"][1]).decode("ascii", "replace")
        match = re.search(r"^\s*BOOT2\s*=\s*cdrom0:\\+([^;\s]+)", config, re.IGNORECASE | re.MULTILINE)
        boot = match[1].upper() if match else ""
        if boot != BOOT_NAME:
            raise WrongDisc(f"This disc is {boot or 'another disc'}. Select your Mega Man X7 (USA) disc, {SERIAL}.")
        if BOOT_NAME not in files or files[BOOT_NAME][1] != BOOT_SIZE:
            raise WrongDisc(MODIFIED)
        digest = hashlib.sha256(read(stream, files[BOOT_NAME][0] * SECTOR, BOOT_SIZE)).hexdigest()
    if digest == BOOT_SHA256:
        edition, name, expected = RETAIL, "Mega Man X7 (USA)", DISC_SIZE
    elif digest in EDITIONS:
        edition, name, _, expected = EDITIONS[digest]
    else:
        raise WrongDisc(MODIFIED)
    note = ""
    if size != expected:
        note = (f"Note: this image is {size} bytes; the known good copy of the disc is {expected}. "
                "The game program matches, so setup goes on.")
    return note, edition, name


def patch(base, delta, out):
    """Applies a mod's patch to the retail disc `base`; returns (edition id, name) of the disc written to `out`."""
    if identify(base)[1] != RETAIL:
        raise WrongDisc(NOT_RETAIL)
    with open(delta, "rb") as stream:
        if stream.read(4) != b"\xd6\xc3\xc4\x00":
            raise WrongDisc("This file is not an xdelta patch. Select the mod's .xdelta file, or a disc image.")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import vcdiff
    part = out + ".part"
    try:
        with open(base, "rb") as source, open(delta, "rb") as changes, \
                mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as src, \
                mmap.mmap(changes.fileno(), 0, access=mmap.ACCESS_READ) as dif:
            whole = Hashing(open(part, "wb"))
            try:
                vcdiff.apply(src, dif, whole)
            except vcdiff.BadPatch as error:
                raise WrongDisc(f"This patch does not fit your retail disc: {error}. Use a patch of {KNOWN}.") from None
            finally:
                whole.close()
        # The source is closed here, so the result may replace it (setup patches the copy an installation kept).
        unknown = WrongDisc(f"This patch makes a disc setup does not know. Use a patch of {KNOWN}.")
        try:
            note, edition, name = identify(part)
        except WrongDisc:
            raise unknown from None
        known = next((e for e in EDITIONS.values() if e[0] == edition), None)
        if not known or (whole.digest(), whole.size) != (known[2], known[3]):
            raise unknown
        os.replace(part, out)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return edition, name


class Hashing:
    """A file that keeps the SHA-256 and size of what is written to it."""
    def __init__(self, stream):
        self.stream, self.sha, self.size = stream, hashlib.sha256(), 0

    def write(self, data):
        self.sha.update(data)
        self.size += len(data)
        return self.stream.write(data)

    def close(self):
        self.stream.close()

    def digest(self):
        return self.sha.hexdigest()


def main(argv):
    if len(argv) == 5 and argv[1] == "--patch":
        try:
            edition, name = patch(argv[2], argv[3], argv[4])
        except WrongDisc as exc:
            print(exc, file=sys.stderr)
            return 3
        except OSError as exc:
            print(f"The patch could not be applied: {exc.strerror or exc}", file=sys.stderr)
            return 1
        print(f"Applied the patch: {name}")
        print(f"edition {edition} {name}")
        return 0
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        note, edition, name = identify(argv[1])
    except WrongDisc as exc:
        print(exc, file=sys.stderr)
        return 3
    except OSError as exc:
        print(f"The disc image cannot be read: {exc.strerror or exc}", file=sys.stderr)
        return 1
    if note:
        print(note)
    print(f"Identified {SERIAL}, {name}")
    print(f"edition {edition} {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
