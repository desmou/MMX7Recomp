"""The game's own parts of the public source: its build inputs and patches, its settings and its RecompLauncher entry,
with synthetic files only. What every game shares is checked by tests/test_shared_launcher.py."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "release"))
import package
import recomp_profile

WORKER = ROOT / "scripts/prepare_windows.ps1"


def constant(script, name):
    return re.search(rf"^\${name} = '?([^'\r\n]+)'?$", script, re.M)[1]


def values(name):
    """The values of a setting's choices, in the launchers' order (the settings table)."""
    (setting,) = [s for s in recomp_profile.settings() if s["name"] == name]
    return [c["value"] for c in setting["choices"]]


class AllowList(unittest.TestCase):
    def test_takes_the_build_sources(self):
        for name in ("CMakeLists.txt", "LICENSE", "scripts/port.sh", "scripts/portable.ps1", "runtime/src/system.cpp",
                     "runtime/src/gs/gpu/framegen.inc", "host/ps2run.rc", "cmake/toolchain.cmake", "tests/test_main.cpp"):
            self.assertTrue(package.allowed(name), name)

    def test_refuses_game_data_and_built_files(self):
        for name in ("games/mmx7/disc.iso", "games/mmx7/entries.txt", "generated/mmx7/unit_000.cpp",
                     "build/native-mmx7/ps2run.exe", "third_party/sdl2/SDL2.dll", "runtime/src/dump.bin",
                     "scripts/tool.exe", "host/shot.png", "../LICENSE", "/etc/passwd", ".git/config",
                     "runtime/.cache/x.cpp", "README.md", "docs/disc-boot.md", "assets/icon.ico", "scripts/SLUS_204.87",
                     "runtime/games/x.cpp", "tests/data/card.ps2", "host/movie.pss"):
            self.assertFalse(package.allowed(name), name)


class EmbeddedSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = package.approved_source(ROOT)
        cls.build, cls.version = package.release_version(cls.source)
        cls.icon = package.launcher_art(None)[0][0]
        cls.payload, cls.revision = package.support_payload(cls.source, cls.version, cls.icon)

    def test_entry_points_are_the_constructors(self):
        # The boot program's global constructors (its table at 0x45EBE0, called by the loop at 0x1008F0): the translator does not
        # find them by following calls.
        lines = (ROOT / "scripts/mmx7-entries.txt").read_text(encoding="ascii").split()
        self.assertEqual(len(lines), 26)
        self.assertEqual(lines, sorted(set(lines)))
        for line in lines:
            self.assertRegex(line, r"^45e[0-9a-f]{3}$")
        self.assertIn("mmx7-entries.txt", (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))

    def test_widescreen_toggle_is_the_horizontal_focal_length(self):
        # The camera setup's mtc1 v1, $f13 (the horizontal focal length, 1799.65): the factor it is scaled by comes from the runtime.
        lines = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-widescreen.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([fields for fields in lines if fields], [["0014D41C", "44836800", "widescreen_scale"]])
        # the translator scales an mtc1 by the picture shape, and the runtime gives the factor out and shows that shape
        translator = (ROOT / package.VENDORED / "recomp/main.cpp").read_text(encoding="utf-8")
        self.assertIn('condition == "widescreen_scale"', translator)
        system = (ROOT / package.VENDORED / "runtime/src/system.cpp").read_text(encoding="utf-8")
        for name in ("std::uint32_t widescreen_scale(std::uint32_t bits)", "constexpr float kWidest = 32.0f / 9.0f;"):
            self.assertIn(name, system)
        abi = (ROOT / package.VENDORED / "runtime/include/ps2/ee_live_abi.hpp").read_text(encoding="utf-8")
        self.assertIn("X(std::uint32_t, widescreen_scale", abi)
        self.assertIn('--toggles "$here/mmx7-widescreen.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))

    def test_picture_instructions(self):
        # Both fields drawn at one height (the field number Sony's sceGsSetHalfOffset and sceGsSetHalfOffset2 are given is 0), and
        # the film player's drawing naming the hidden buffer, so each subtitle is in its film picture before it is shown.
        lines = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-picture.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([fields for fields in lines if fields], [["002EDFB8", "0000382D", "always"], ["002EDFE4", "0000382D", "always"],
                                                                  ["0025B524", "34420110", "always"], ["0025B550", "34420188", "always"]])
        self.assertIn('--toggles "$here/mmx7-picture.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))
        translator = (ROOT / package.VENDORED / "recomp/main.cpp").read_text(encoding="utf-8")
        self.assertIn('condition == "always"', translator)

    def test_motion_blur_is_the_blend_of_half_height_pictures(self):
        # The game draws a half-height picture for each field: motion blur on blends each with the one before, off shows each as it
        # is. The game has no blur of its own to switch, so no toggles file does.
        gpu = (ROOT / package.VENDORED / "runtime/src/gs/gpu/gpu.cpp").read_text(encoding="utf-8")
        self.assertIn("const bool blend = src.halved && g_have_previous", gpu)
        self.assertIn("!ps2::motion_blur_off()", gpu)
        for name in ("mmx7-widescreen.txt", "mmx7-picture.txt"):
            self.assertNotIn("motion_blur_off", "".join(line.split("#")[0] for line in (ROOT / "scripts" / name).read_text(encoding="ascii").splitlines()))
        keymap = (ROOT / package.VENDORED / "host/keymap.cpp").read_text(encoding="utf-8")
        self.assertIn('name == "motionblur"', keymap)
        (blur,) = [s for s in recomp_profile.settings() if s["name"] == "motion_blur"]
        self.assertEqual((blur["label"], blur["page"], blur["store"], blur["default"]), ("Motion blur", "graphics", "keys", "on"))
        self.assertEqual(values("motion_blur"), ["on", "off"])
        self.assertIn("half-height picture", (ROOT / "scripts/keys.ini").read_text(encoding="utf-8"))
        setting = next(s for s in json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))["settings"] if s["id"] == "motion_blur")
        self.assertIn("half-height picture", setting["help"])

    def test_no_free_camera(self):
        # The game turns its own camera (Move Camera Right and Left, L1 and R1): the launchers offer no right-stick camera, and the
        # game has no look_at toggles for one.
        settings = [s["id"] for s in json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))["settings"]]
        self.assertNotIn("free_camera", settings)
        self.assertNotIn("free_camera", [s["name"] for s in recomp_profile.settings()])
        for name, text in (("game.h", recomp_profile.header().decode()), ("game_linux.h", recomp_profile.linux_header().decode()),
                           *((name, (ROOT / name).read_text(encoding="utf-8")) for name in ("scripts/keys.ini", "scripts/build_game.sh"))):
            self.assertNotIn("free_camera", text, name)
            self.assertNotIn("free-camera", text, name)
            self.assertNotIn("look_at", text, name)

    def test_button_icons_reach_the_game_folder(self):
        art = (ROOT / package.VENDORED / "runtime/src/gs/gpu/button_art.inc").read_text(encoding="utf-8")
        drawn = {(int(style), name) for style, name in re.findall(r'\{([0-9]), "([a-z_0-9]+)"', art)}
        icons = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-buttons.txt").read_text(encoding="ascii").splitlines()]
        icons = [fields for fields in icons if fields]
        self.assertEqual(len(icons), 8)
        for word, hash_, buttons, *how in icons:
            self.assertEqual(word, "icon")
            self.assertRegex(hash_, r"^[0-9a-f]{16}$")
            self.assertLessEqual(len(buttons.split("/")), 2)  # one button, or two one above the other
            for button in buttons.split("/"):
                for style in (2, 3, 4):  # PlayStation, Xbox and Nintendo Switch each have a picture of the button
                    self.assertIn((style, button), drawn)
            # the game tints its white face button symbols (red, blue, pink, green), not its shoulder buttons
            self.assertEqual(how, ["untinted"] if buttons in ("cross", "circle", "square", "triangle") else [])
        self.assertEqual(len({fields[1] for fields in icons}), len(icons))
        self.assertIn('"$here/mmx7-buttons.txt" > "$game/buttons.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))
        buttons_inc = (ROOT / package.VENDORED / "runtime/src/gs/gpu/buttons.inc").read_text(encoding="utf-8")
        self.assertIn('std::string(how) == "untinted"', buttons_inc)
        self.assertIn("if (icon.untinted) rec[12 + n] = (rec[12 + n] & 0xFF000000u) | 0x808080u;", buttons_inc)
        self.assertIn("Creative Commons Zero", art)

    def test_status_display_goes_to_the_edges(self):
        # The gauges' three pages, in the rows above the picture's top too (the gauges slide in from there as a stage starts); the
        # prompt that blinks at the bottom left; the untextured bar fills, drawn before the gauge frames (hud_fills, which then do not
        # make a frame a menu's); the effects drawn in the scene at its depth and the lock-on marks, kept where the game puts them;
        # the ride chaser's counters; and the navigator's messages and a boss's gauge, which keep their shape without deciding whether
        # a frame is one of play.
        lines = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-hud.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([fields for fields in lines if fields], [["hud_page", "2220", "tbw", "4", "rows", "-100", "60"],
                                                                  ["hud_page", "2260", "tbw", "4", "rows", "-100", "60"],
                                                                  ["hud_page", "22E0", "tbw", "4", "rows", "-100", "60"],
                                                                  ["hud_page", "22E0", "tbw", "4", "rows", "140", "224"],
                                                                  ["hud_fills"], ["depth_tested_is_3d_below", "8000"],
                                                                  ["scene_page", "2360", "tbw", "1"], ["label_page", "1E40"], ["label_page", "1F60"],
                                                                  ["hud_page", "37C0", "tbw", "4", "rows", "160", "230", "cols", "250", "530"],
                                                                  ["label_page", "2220", "tbw", "4", "rows", "160", "230"],
                                                                  ["label_page", "22A0", "tbw", "4", "rows", "160", "230"],
                                                                  ["label_page", "2260", "tbw", "4", "rows", "160", "230"]])
        self.assertIn('"$here/mmx7-hud.txt" > "$game/hud.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))
        gs = (ROOT / package.VENDORED / "runtime/src/gs/gs.cpp").read_text(encoding="utf-8")
        self.assertIn('std::string(flag) == "hud_fills"', gs)
        self.assertIn('words[0] != "scene_page"', gs)
        # 2D drawn depth tested into a buffer with no 3D scene (the title, option and briefing screens) stays 2D
        self.assertIn("hud::g_depth_world_below && prim != 0 && scene_buffer(fbp)", gs)
        self.assertIn("const bool fill = !textured && hud::g_fills && hud::in_rows(top / 16, bottom / 16);", gs)
        self.assertIn("if (hud::g_frame < 0 && !label && !fill) {", gs)
        self.assertIn('" depth_tested_is_3d_below %x"', gs)

    def test_vector_programs_come_from_the_boot_program(self):
        # Setup builds the VU1 programs from SLUS_204.87 (positions and digests in mmx7-vu-layouts.txt) and runs no test run.
        build = (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8")
        self.assertIn('"$py" -I "$here/mmx7_vectors.py" "$image" "$game"', build)
        self.assertIn("explore=0\n", build)
        self.assertIn("--explore) explore=1 ;;", build)
        self.assertLess(build.index("mmx7_vectors.py"), build.index("bash scripts/port.sh"))
        vectors = (ROOT / "scripts/mmx7_vectors.py").read_text(encoding="utf-8")
        self.assertIn('SHA256 = "d19dd2e618fa62ed81aa6534d9d3d34155c2866cc0f9a4e31849d63f97deab53"', vectors)
        layouts = [line.split() for line in (ROOT / "scripts/mmx7-vu-layouts.txt").read_text(encoding="ascii").splitlines()
                   if line.strip() and not line.startswith("#")]
        kinds = [fields[0] for fields in layouts]
        self.assertTrue(kinds)
        self.assertEqual(kinds[1::2], ["entries"] * (len(kinds) // 2))  # each image is followed by the programs it holds
        self.assertLessEqual(set(kinds[::2]), {"vu0", "vu1"})
        names = [name for fields in layouts if fields[0] == "entries" for name in fields[1:]]
        self.assertGreaterEqual(len(names), 28)
        self.assertEqual(len(set(names)), len(names))
        for fields in layouts:
            if fields[0] in ("vu0", "vu1"):
                self.assertRegex(fields[1], r"^[0-9a-f]{64}$")
                for span in fields[2:]:
                    target, offset, size = (int(part, 16) for part in span.split(":"))
                    self.assertLessEqual(target + size, 4096 if fields[0] == "vu0" else 16384)
                    self.assertLessEqual(offset + size, 3553328)
            else:
                for name in fields[1:]:
                    self.assertRegex(name, r"^[0-9A-F]{16}_[0-9A-F]{4}$")

    def test_vector_programs_are_checked(self):
        # A synthetic boot program and layout: the image is built from its ranges, and a wrong digest or range stops it.
        spec = importlib.util.spec_from_file_location("mmx7_vectors", ROOT / "scripts/mmx7_vectors.py")
        vectors = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vectors)
        elf = bytes(range(256)) * 8
        image = bytearray(16384)
        image[0x10:0x30] = elf[0x100:0x120]
        image[0x800:0x808] = elf[0x8:0x10]
        digest = hashlib.sha256(image).hexdigest()
        text = f"# test\nvu1 {digest} 10:100:20 800:8:8\nentries 0123456789ABCDEF_0010 FEDCBA9876543210_0800\n"
        programs = vectors.images(elf, text)
        self.assertEqual(sorted(programs), [("vu1", "0123456789ABCDEF_0010"), ("vu1", "FEDCBA9876543210_0800")])
        self.assertEqual(programs[("vu1", "0123456789ABCDEF_0010")], bytes(image))
        for bad in (text.replace("10:100:20", "10:101:20"), text.replace("800:8:8", "3ffc:8:8"),
                    text.replace("_0010", "_0011"), text.replace("entries", "#")):
            with self.assertRaises(ValueError):
                vectors.images(elf, bad)

class Manifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))
        cls.worker = WORKER.read_text(encoding="utf-8")

    def test_disc_matches_the_worker(self):
        (game,) = self.profile["inputs"]
        self.assertEqual(game["id"], "game")
        self.assertEqual(game["check"], {"ids": [constant(self.worker, "Serial")], "iso9660": constant(self.worker, "BootName")})
        self.assertEqual(game["dumps"], [{"name": "USA", "size": int(constant(self.worker, "DiscSize")), "crc32": "f072e2c9"}])
        self.assertEqual(game["formats"], [{"type": "file", "extensions": ["iso"]}])
        self.assertEqual(constant(self.worker, "Serial"), package.SERIAL)

    def test_saves_and_settings(self):
        # N's Edition (release/game.json's editions) keeps its own card, and its keys.ini in its own folder.
        self.assertEqual(self.profile["saves"], ["{data}/Memory Cards/mmx7.ps2", "{data}/keys.ini",
                                                 "{data}/Memory Cards/mmx7_ns.ps2", "{data}/N's Edition/keys.ini"])
        self.assertEqual(package.GAME["memory_card"], "mmx7.ps2")
        self.assertEqual(package.GAME["editions"], [{"id": "ns152", "name": "N's Edition 1.5.2", "folder": "N's Edition",
                                                     "memory_card": "mmx7_ns.ps2"}])
        # RecompLauncher offers every setting the launchers have.
        self.assertEqual([s["id"] for s in self.profile["settings"]],
                         ["window", "aspect", "scale", "fps", "vsync", "motion_blur", "look", "sharp_2d", "fps_counter", "hdr",
                          "hdr_paper_white", "hdr_peak", "button_prompts", "stick_deadzone"])
        self.assertEqual({s["id"] for s in self.profile["settings"]}, {s["name"] for s in recomp_profile.settings()})

    def test_setting_words_are_the_games(self):
        keymap = (ROOT / package.VENDORED / "host/keymap.cpp").read_text(encoding="utf-8")
        self.assertEqual(sorted(values("look")),
                         sorted(re.findall(r'"([a-z_]+)"', re.search(r"words\[kLookCount\] = \{([^}]+)\}", keymap)[1])))
        self.assertEqual(values("sharp_2d"),
                         re.findall(r'"([a-z_]+)"', re.search(r"kWords\[\] = \{([^}]+)\}", keymap)[1]))
        # the button prompts words, in the order of the game's setting (0 automatic ... 4 Nintendo Switch)
        self.assertEqual(values("button_prompts"),
                         re.findall(r'"([a-z_]+)"', re.search(r"button_prompts_word\(int prompts\) \{[^{]*\{([^}]+)\}", keymap)[1]))
        # The template the launcher starts keys.ini from only has names the game reads.
        for line in (ROOT / "scripts/keys.ini").read_text(encoding="utf-8").splitlines():
            if line and line[0] != "#":
                name = line.split("=")[0].strip()
                squashed = name.replace("_", "")
                self.assertTrue(f'{{"{name}"' in keymap or f'name == "{squashed}"' in keymap, name)


class LauncherSources(unittest.TestCase):
    def test_names(self):
        files = {"game.h": recomp_profile.header().decode(), "game_linux.h": recomp_profile.linux_header().decode(),
                 "game_settings.h": recomp_profile.settings_header().decode(),
                 "game_commands.h": recomp_profile.commands_header().decode(), WORKER.name: WORKER.read_text(encoding="utf-8")}
        for name, source in files.items():
            for other in ("Galerians", "galerians", "GARecomp", "SLUS-20560", "SLUS_205.60", "Rion", "Command Mission", "MMXCM", "dolphin"):
                self.assertNotIn(other, source, f"{name}: {other}")
        self.assertIn("scripts/prepare_windows.ps1", package.SCRIPTS)
        self.assertIn("scripts/prepare_linux.sh", package.LINUX_SCRIPTS)

    def test_profile_is_this_games(self):
        profile = package.GAME
        self.assertEqual((profile["app"], profile["serial"], profile["files"], profile["id"]),
                         ("Mega Man X7 Recomp", "SLUS-20487", "Mega-Man-X7-Recomp", "mega-man-x7-recomp"))
        self.assertEqual((profile["game_dir"], profile["build_dir"]), ("games/mmx7", "build/native-mmx7"))
        # Updates come from this game's own releases.
        self.assertEqual(profile["repository"], "desmou/MMX7Recomp")
        # One picture is half of an interlaced TV picture: 224 lines.
        self.assertEqual(profile["picture"]["lines"], 224)
        self.assertEqual([o["name"] for o in profile["options"]], ["motion_blur"])

    def test_default_keys_describe_the_newer_settings(self):
        text = (ROOT / "scripts/keys.ini").read_text(encoding="utf-8")
        lines = {line.split("=")[0].strip().lstrip("# ") for line in text.splitlines() if "=" in line}
        for name in ("vsync", "show_fps", "stick_deadzone", "widescreen"):
            self.assertIn(name, lines)
        self.assertIn("\nstick_deadzone = 0\n", text)
        # The first start writes scale and fps over the commented lines of the game's own keys.ini.
        self.assertIn("# scale = 1", text.splitlines())
        self.assertIn("# fps = off", text.splitlines())

    def test_version(self):
        build, version = package.release_version({"release/version.txt": (ROOT / "release/version.txt").read_bytes()})
        self.assertGreaterEqual(build, 1)
        self.assertTrue((ROOT / f"release/notes-{version}.md").is_file())
        self.assertIn(f"v{version}", (ROOT / "README.md").read_text(encoding="utf-8"))
        notices = (ROOT / "THIRD_PARTY.md").read_text(encoding="utf-8")
        self.assertIn(package.LLVM_MINGW[0].split("/")[-2], notices)


if __name__ == "__main__":
    unittest.main()
