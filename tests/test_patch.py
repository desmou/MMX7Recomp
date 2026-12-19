"""scripts/vcdiff.py and check_disc.py's mods, against small patches written here by hand. No test reads a real disc or patch."""
import hashlib
import importlib.util
import io
import json
import lzma
from pathlib import Path
import re
import sys
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("vcdiff", ROOT / "scripts/vcdiff.py")
vcdiff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vcdiff)
spec = importlib.util.spec_from_file_location("check_disc", ROOT / "scripts/check_disc.py")
check_disc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_disc)


def number(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append(0x80 | (n & 0x7F))
        n >>= 7
    return bytes(reversed(out))


def patch(windows, compress=False):
    """A VCDIFF file. Each window: (source position, source length, target bytes, [(kind, size, payload)]), where kind is
    "add" (payload: bytes), "run" (payload: one byte) or "copy" (payload: address, mode 0)."""
    out = bytearray(b"\xd6\xc3\xc4\x00" + bytes([1 if compress else 0]) + (bytes([2]) if compress else b""))
    for position, length, target, instructions in windows:
        data, inst, addr = bytearray(), bytearray(), bytearray()
        for kind, size, payload in instructions:
            if kind == "add":
                inst += bytes([1]) + number(size)        # ADD, size 0: the size follows
                data += payload
            elif kind == "run":
                inst += bytes([0]) + number(size)        # RUN
                data += payload
            else:
                inst += bytes([19]) + number(size)       # COPY mode 0, size 0
                addr += number(payload)
        sections = [bytes(data), bytes(inst), bytes(addr)]
        delta = 0
        if compress:
            sections = [number(len(s)) + lzma.compress(s, format=lzma.FORMAT_XZ, check=lzma.CHECK_NONE) for s in sections]
            delta = 7
        body = (number(len(target)) + bytes([delta]) + b"".join(number(len(s)) for s in sections)
                + zlib.adler32(target).to_bytes(4, "big") + b"".join(sections))
        out += bytes([1 | 4]) + number(length) + number(position) + number(len(body)) + body
    return bytes(out)


SOURCE = bytes(range(256)) * 16


class Patch(unittest.TestCase):
    def apply(self, data, source=SOURCE):
        out = io.BytesIO()
        vcdiff.apply(source, data, out)
        return out.getvalue()

    def test_add_run_and_copy_make_the_target(self):
        target = b"new!" + SOURCE[100:300] + b"\x07" * 50 + SOURCE[0:10]
        windows = [(0, len(SOURCE), target, [("add", 4, b"new!"), ("copy", 200, 100), ("run", 50, b"\x07"), ("copy", 10, 0)])]
        self.assertEqual(self.apply(patch(windows)), target)
        self.assertEqual(self.apply(patch(windows, compress=True)), target)

    def test_a_copy_from_the_window_itself_repeats_what_it_wrote(self):
        target = b"ab" * 20
        # the target window's addresses follow the source segment: 16 is the window's first byte
        windows = [(0, 16, target, [("add", 2, b"ab"), ("copy", 38, 16)])]
        self.assertEqual(self.apply(patch(windows)), target)

    def test_windows_follow_one_another(self):
        first, second = SOURCE[:64], b"tail" + SOURCE[64:128]
        windows = [(0, 64, first, [("copy", 64, 0)]), (64, 64, second, [("add", 4, b"tail"), ("copy", 64, 0)])]
        self.assertEqual(self.apply(patch(windows)), first + second)

    def test_a_patch_for_another_file_is_refused(self):
        target = SOURCE[:100]
        windows = [(0, len(SOURCE), target, [("copy", 100, 0)])]
        other = bytes(len(SOURCE))
        with self.assertRaisesRegex(vcdiff.BadPatch, "checksum"):
            self.apply(patch(windows), other)
        with self.assertRaisesRegex(vcdiff.BadPatch, "another file"):
            self.apply(patch(windows), SOURCE[:100])

    def test_damaged_and_foreign_files_are_refused(self):
        windows = [(0, len(SOURCE), SOURCE[:100], [("copy", 100, 0)])]
        good = patch(windows)
        for name, data in {"not a patch": b"PK\x03\x04" + good[4:], "cut short": good[:-3],
                           "own code table": good[:4] + b"\x02" + good[5:]}.items():
            with self.subTest(name), self.assertRaises(vcdiff.BadPatch):
                self.apply(data)

    def test_the_command_writes_the_target_or_nothing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as work:
            source, delta, out = Path(work, "s"), Path(work, "p"), Path(work, "t")
            source.write_bytes(SOURCE)
            delta.write_bytes(patch([(0, len(SOURCE), SOURCE[5:50], [("copy", 45, 5)])]))
            self.assertEqual(vcdiff.main(["vcdiff.py", str(source), str(delta), str(out)]), 0)
            self.assertEqual(out.read_bytes(), SOURCE[5:50])
            out.unlink()
            source.write_bytes(bytes(len(SOURCE)))
            self.assertEqual(vcdiff.main(["vcdiff.py", str(source), str(delta), str(out)]), 3)
            self.assertEqual(sorted(p.name for p in Path(work).iterdir()), ["p", "s"])


class Editions(unittest.TestCase):
    def test_every_place_knows_the_same_mods(self):
        programs = set(check_disc.EDITIONS)
        ids = {e[0] for e in check_disc.EDITIONS.values()}
        windows = (ROOT / "scripts/prepare_windows.ps1").read_text(encoding="utf-8")
        listed = dict(re.findall(r"'([0-9a-f]{64})' = @\('([a-z0-9]+)'", windows))
        self.assertEqual(listed, {k: v[0] for k, v in check_disc.EDITIONS.items()})
        vectors = (ROOT / "scripts/mmx7_vectors.py").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r'MODS = \{([^}]*)\}', vectors)[0].replace('"', "").replace(",", " ").split()), programs)
        profile = json.loads((ROOT / "release/game.json").read_text(encoding="utf-8"))
        self.assertEqual({e["id"] for e in profile["editions"]}, ids)
        for edition in profile["editions"]:
            self.assertEqual(edition["name"], next(v[1] for v in check_disc.EDITIONS.values() if v[0] == edition["id"]))
        self.assertIn("scripts/vcdiff.py", profile["scripts"])

    def test_the_edition_is_named_in_the_ready_marker(self):
        for worker, line in (("prepare_windows.ps1", '"$Serial`n$($edition[0])`n"'),
                             ("prepare_linux.sh", '"$Serial" "${edition:-retail}"')):
            self.assertIn(line, (ROOT / "scripts" / worker).read_text(encoding="utf-8"))

    def test_a_build_from_a_kept_disc_forgets_the_last_image(self):
        # else choosing the retail image again after a patch built on the kept disc would find it "already built"
        self.assertIn("elseif ([IO.File]::Exists($stampFile)) { [IO.File]::Delete($stampFile) }",
                      (ROOT / "scripts/prepare_windows.ps1").read_text(encoding="utf-8"))
        self.assertIn('else rm -f "$stamp_file"; fi', (ROOT / "scripts/prepare_linux.sh").read_text(encoding="utf-8"))

    def test_digests_are_well_formed(self):
        for program, (edition, name, disc, size) in check_disc.EDITIONS.items():
            self.assertRegex(program, r"^[0-9a-f]{64}$")
            self.assertRegex(disc, r"^[0-9a-f]{64}$")
            self.assertRegex(edition, r"^[a-z0-9]+$")
            self.assertNotEqual(program, check_disc.BOOT_SHA256)
            self.assertGreater(size, 0)
            self.assertTrue(name)


if __name__ == "__main__":
    unittest.main()
