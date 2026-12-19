"""scripts/check_disc.py against small synthetic ISO 9660 images. No test reads a real disc image."""
import hashlib
import importlib.util
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_disc", ROOT / "scripts/check_disc.py")
check_disc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_disc)
sys.path.insert(0, str(ROOT / "tests"))
import test_patch  # noqa: E402  (its hand-written patches)


def iso(boot=None, program=b""):
    """A small ISO 9660 image with SYSTEM.CNF and, when given, a boot program."""
    def record(name, sector, size, folder=False):
        ident = name.encode("ascii")
        body = (struct.pack("<I", sector) + struct.pack(">I", sector) + struct.pack("<I", size) + struct.pack(">I", size)
                + bytes(7) + bytes([2 if folder else 0, 0, 0]) + struct.pack("<H", 1) + struct.pack(">H", 1)
                + bytes([len(ident)]) + ident)
        body += bytes(len(body) % 2)
        return bytes([len(body) + 2, 0]) + body
    config = b"" if boot is None else f"BOOT2 = cdrom0:\\{boot};1\r\nVER = 1.00\r\nVMODE = NTSC\r\n".encode("ascii")
    folder = record("\0", 18, 2048, True) + record("\1", 18, 2048, True)
    if boot is not None:
        folder += record("SYSTEM.CNF;1", 19, len(config))
    if program:
        folder += record(f"{boot};1", 20, len(program))
    volume = bytearray(2048)
    volume[0:6] = b"\1CD001"
    volume[156:156 + 34] = record("\0", 18, 2048, True)
    image = bytes(16 * 2048) + bytes(volume) + bytes(2048) + folder.ljust(2048, b"\0") + config.ljust(2048, b"\0") + program
    return image + bytes(-len(image) % 2048)


class TestDiscIdentity(unittest.TestCase):
    def check(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "disc.iso"
            path.write_bytes(data)
            return check_disc.check(str(path))

    def test_wrong_images_are_refused_with_a_reason(self):
        cases = {
            "zeros": (bytes(64 * 2048), "not a PlayStation 2 disc image"),
            "short": (b"CD001", "not a PlayStation 2 disc image"),
            "no config": (iso(), "no SYSTEM.CNF"),
            "other game": (iso("SLUS_123.45"), "This disc is SLUS_123.45"),
            "no program": (iso("SLUS_204.87"), "differs from the USA retail disc"),
            "changed program": (iso("SLUS_204.87", bytes(check_disc.BOOT_SIZE)), "differs from the USA retail disc"),
        }
        for name, (data, reason) in cases.items():
            with self.subTest(name), self.assertRaisesRegex(check_disc.WrongDisc, reason):
                self.check(data)

    def test_retail_program_is_accepted_with_a_size_note(self):
        program = b"\x7fELF" + bytes(check_disc.BOOT_SIZE - 4)
        original = check_disc.BOOT_SHA256
        check_disc.BOOT_SHA256 = hashlib.sha256(program).hexdigest()
        try:
            self.assertIn("known good copy", self.check(iso("SLUS_204.87", program)))
        finally:
            check_disc.BOOT_SHA256 = original

    def test_a_known_mod_is_named_and_a_patch_makes_it(self):
        retail = b"\x7fELF" + bytes(check_disc.BOOT_SIZE - 4)
        mod = b"\x7fELF" + b"mod!" + bytes(check_disc.BOOT_SIZE - 8)
        retail_disc, mod_disc = iso("SLUS_204.87", retail), iso("SLUS_204.87", mod)
        saved = check_disc.BOOT_SHA256, dict(check_disc.EDITIONS)
        check_disc.BOOT_SHA256 = hashlib.sha256(retail).hexdigest()
        check_disc.EDITIONS.clear()
        check_disc.EDITIONS[hashlib.sha256(mod).hexdigest()] = ("test1", "Test Mod 1",
                                                                hashlib.sha256(mod_disc).hexdigest(), len(mod_disc))
        try:
            with tempfile.TemporaryDirectory() as folder:
                base, delta, out = (str(Path(folder, n)) for n in ("retail.iso", "mod.xdelta", "out.iso"))
                Path(base).write_bytes(retail_disc)
                self.assertEqual(check_disc.identify(base)[1:], ("retail", "Mega Man X7 (USA)"))
                # the patch: the retail disc up to the program's fifth byte, "mod!", then the rest of the retail disc
                at = mod_disc.index(b"mod!")
                Path(delta).write_bytes(test_patch.patch([(0, len(retail_disc), mod_disc, [
                    ("copy", at, 0), ("add", 4, b"mod!"), ("copy", len(mod_disc) - at - 4, at + 4)])]))
                self.assertEqual(check_disc.patch(base, delta, out), ("test1", "Test Mod 1"))
                self.assertEqual(Path(out).read_bytes(), mod_disc)
                self.assertEqual(check_disc.identify(out)[1:], ("test1", "Test Mod 1"))
                with self.assertRaisesRegex(check_disc.WrongDisc, "already a mod's"):
                    check_disc.patch(out, delta, out + "2")
                with self.assertRaisesRegex(check_disc.WrongDisc, "not an xdelta patch"):
                    check_disc.patch(base, base, out + "2")
                # a patch that makes another disc than the known one: refused, and nothing is left behind
                for other in (retail_disc[:-2048], mod_disc[:at] + b"bad!" + mod_disc[at + 4:]):
                    Path(delta).write_bytes(test_patch.patch([(0, len(retail_disc), other, [("add", len(other), other)])]))
                    with self.assertRaisesRegex(check_disc.WrongDisc, "setup does not know"):
                        check_disc.patch(base, delta, out + "2")
                with self.assertRaisesRegex(check_disc.WrongDisc, "setup does not know"):
                    check_disc.patch(base, delta, out + "2")
                self.assertFalse(Path(out + "2").exists() or Path(out + "2.part").exists())
        finally:
            check_disc.BOOT_SHA256 = saved[0]
            check_disc.EDITIONS.clear()
            check_disc.EDITIONS.update(saved[1])


if __name__ == "__main__":
    unittest.main()
