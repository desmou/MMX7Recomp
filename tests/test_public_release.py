"""Release-boundary regressions, using entirely synthetic files, and checks of the committed public source."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "release"))
import package
from check_history import check_history

WORKER = ROOT / "scripts/prepare_windows.ps1"


def constant(script, name):
    return re.search(rf"^\${name} = '?([^'\r\n]+)'?$", script, re.M)[1]


def words(source, name):
    return re.findall(r'"([a-z_0-9]+)"', re.search(rf"{name}\[\] = \{{([^}}]+)\}}", source)[1])


class ReleaseBoundary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / "release").mkdir()
        self.code = b"print('fixture')\n"
        (self.root / "main.py").write_bytes(self.code)
        self.listing = self.root / package.MANIFEST
        self.pin("main.py", self.code)

    def pin(self, name, data):
        line = f"{hashlib.sha256(data).hexdigest()}  {name}\n"
        self.listing.write_bytes(line.encode("ascii"))

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, *args], check=True, capture_output=True)

    def test_private_files_never_enter_archive(self):
        for name in ("own-disc.iso", "ps2run", "secret.cpp", "card.ps2"):
            (self.root / name).write_text("synthetic private data")
        source = package.approved_source(self.root)
        archive = self.root / "candidate.zip"
        package.write_archive(archive, "Source", source)
        with zipfile.ZipFile(archive) as result:
            self.assertEqual(set(result.namelist()), {"Source/main.py", "Source/" + package.MANIFEST})
            self.assertEqual(result.read("Source/main.py"), self.code)

    def test_changed_data_disguised_binary_and_links_fail(self):
        path = self.root / "main.py"
        path.write_text("changed")
        with self.assertRaisesRegex(ValueError, "digest"):
            package.approved_source(self.root)
        data = b"fake\0payload"
        path.write_bytes(data)
        self.pin("main.py", data)
        with self.assertRaisesRegex(ValueError, "Binary"):
            package.approved_source(self.root)
        path.rename(self.root / "original")
        try:
            path.symlink_to("original")
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                return  # Windows can reserve symbolic links for Developer Mode.
            raise
        with self.assertRaisesRegex(ValueError, "regular"):
            package.approved_source(self.root)

    def test_private_names_and_traversal_fail(self):
        for name in ("secret.iso", "assets.dat", "../main.py", "build/a.cpp", ".git/config.py",
                     "src/ps2-native-recomp/games/mmx7/entries.txt", "src/ps2-native-recomp/generated/a.cpp",
                     "src/other/a.cpp", "release//main.py"):
            self.pin(name, b"fixture")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Disallowed"):
                package.approved_source(self.root)

    def test_git_reads_only_named_blobs_at_one_commit(self):
        self.git("init", "-q")
        self.git("add", "main.py", package.MANIFEST)
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
                 "commit", "-qm", "fixture")
        (self.root / "main.py").write_text("uncommitted changes")
        (self.root / "secret.iso").write_text("synthetic private file")
        self.git("add", "main.py", "secret.iso")
        source = package.approved_source(self.root)
        self.assertEqual(source, {"main.py": self.code, package.MANIFEST: self.listing.read_bytes()})

    def test_history_finds_a_deleted_file_on_another_branch(self):
        self.git("init", "-qb", "main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@localhost")
        self.git("add", "main.py", package.MANIFEST)
        self.git("commit", "-qm", "reviewed source")
        self.assertEqual(check_history(self.root), 1)
        self.git("checkout", "-qb", "other")
        extra = self.root / "fake-disc.iso"
        extra.write_text("synthetic fixture")
        self.git("add", extra.name)
        self.git("commit", "-qm", "fixture extra")
        self.git("rm", extra.name)
        self.git("commit", "-qm", "remove extra")
        self.git("checkout", "-q", "main")
        with self.assertRaisesRegex(ValueError, "fake-disc.iso"):
            check_history(self.root)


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

    def test_only_text_and_the_icon(self):
        icon = f"Source/{package.TRANSLATOR}/assets/icon.ico"
        self.assertEqual(self.payload[icon], self.icon)
        for name, data in self.payload.items():
            parts = Path(name).parts
            self.assertIn(parts[0], ("Source", "Notices"), name)
            self.assertFalse(package.PRIVATE_PARTS.intersection(parts), name)
            self.assertLess(len(data), 2_000_000, name)
            if name == icon:
                continue
            self.assertNotIn(Path(name).suffix.lower(), package.PRIVATE_SUFFIXES, name)
            self.assertNotIn(b"\0", data, name)
            self.assertNotIn(b"\r\n", data, name)
            data.decode("utf-8")
        self.assertLess(sum(map(len, self.payload.values())), 12_000_000)

    def test_has_what_setup_runs(self):
        for name in ("LLVM.txt", "MinGW-runtime.txt", "Winpthreads.txt"):
            self.assertIn("Notices/" + name, self.payload)
        for name in ("scripts/prepare_windows.ps1", "scripts/build_game.sh", "scripts/mmx7-entries.txt",
                     "scripts/check_disc.py", "scripts/mmx7_overlay.py", "scripts/mmx7-widescreen.txt",
                     "scripts/mmx7_vectors.py", "scripts/mmx7-vu-layouts.txt",
                     "scripts/mmx7-picture.txt", "scripts/mmx7-camera.txt", "scripts/mmx7-hud.txt", "scripts/mmx7-buttons.txt", "scripts/keys.ini",
                     "ps2-native-recomp/scripts/port.sh", "ps2-native-recomp/scripts/setup.sh",
                     "ps2-native-recomp/scripts/portable.ps1", "ps2-native-recomp/CMakeLists.txt",
                     "ps2-native-recomp/LICENSE", "LICENSE", "README.md", "THIRD_PARTY.md",
                     f"release/notes-{self.version}.md"):
            self.assertIn("Source/" + name, self.payload)

    def test_entry_points_are_addresses_or_overlay_offsets(self):
        lines = (ROOT / "scripts/mmx7-entries.txt").read_text(encoding="ascii").split()
        self.assertTrue(lines)
        self.assertEqual(lines, sorted(set(lines)))
        for line in lines:
            self.assertRegex(line, r"^([0-9a-f]{6}|002E7000_E61845B4:[0-9a-f]+)$")

    def test_widescreen_toggle_is_the_projection_factor(self):
        # The addresses and the game's own instructions there (mtc1 at, $f22: the projection factor; mtc1 at, $f1: the screen width the
        # game culls by): the factor they are scaled by comes from the runtime.
        lines = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-widescreen.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([fields for fields in lines if fields], [["001E0104", "4481B000", "widescreen_scale"], ["001E0180", "44810800", "widescreen_widen"]])
        # the translator scales an mtc1 or lwc1 by the picture shape (or divides by it), and the runtime gives the factor out and shows
        # that shape
        translator = (ROOT / package.VENDORED / "recomp/main.cpp").read_text(encoding="utf-8")
        for condition in ('condition == "widescreen_scale"', 'condition == "widescreen_widen"'):
            self.assertIn(condition, translator)
        self.assertIn('"widescreen_scale" : "widescreen_widen"', (ROOT / package.VENDORED / "recomp/codegen.cpp").read_text(encoding="utf-8"))
        system = (ROOT / package.VENDORED / "runtime/src/system.cpp").read_text(encoding="utf-8")
        for name in ("std::uint32_t widescreen_scale(std::uint32_t bits)", "std::uint32_t widescreen_widen(std::uint32_t bits)",
                     "constexpr float kWidest = 32.0f / 9.0f;"):
            self.assertIn(name, system)
        abi = (ROOT / package.VENDORED / "runtime/include/ps2/ee_live_abi.hpp").read_text(encoding="utf-8")
        for name in ("X(std::uint32_t, widescreen_scale", "X(std::uint32_t, widescreen_widen"):
            self.assertIn(name, abi)
        self.assertIn('--toggles "$here/mmx7-widescreen.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))

    def test_free_camera_hooks_the_view_build(self):
        # The right stick moves the eye (s2) around the target (s3) just before 0x1E4390 calls 0x1E0228, no lower than 1250 under it, and
        # the eye is put back after the copies to 0x29F240 (the game's own instructions there are kept). The game tells the free camera
        # its mode (5 and B: play), hides its own look test and R3 from itself while the free camera has them, turns its move yaw (two
        # ways of moving, stick and d-pad) and says when the sticks are swapped.
        lines = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-camera.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([fields for fields in lines if fields], [
            ["001E43B8", "C62C0054", "look_at", "s2", "s3", "1250"],
            ["001E43F0", "C6200054", "look_at_end"],
            ["00113470", "8E232E60", "look_play", "v1", "5", "B"],
            ["00115A8C", "DFBF0000", "look_hide", "v0"],
            ["001E5150", "00621827", "look_key", "v1", "400"],
            ["00116A14", "C78130AC", "look_yaw", "f1"],
            ["00116AF4", "C78130AC", "look_yaw", "f1"],
            ["00117420", "C78130AC", "look_yaw", "f1"],
            ["00117578", "C78130AC", "look_yaw", "f1"],
            ["00115A64", "8F82304C", "look_stick", "v0"],
        ])
        self.assertIn('--toggles "$here/mmx7-camera.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))
        translator = (ROOT / package.VENDORED / "recomp/main.cpp").read_text(encoding="utf-8")
        for condition in ('condition == "look_at"', 'condition == "look_at_end"', 'condition == "look_play"', 'condition == "look_hide"',
                          'condition == "look_key"', 'condition == "look_yaw"', 'condition == "look_stick"'):
            self.assertIn(condition, translator)
        system = (ROOT / package.VENDORED / "runtime/src/system.cpp").read_text(encoding="utf-8")
        for name in ("void look_at(std::uint32_t eye, std::uint32_t target, std::uint32_t below)", "void look_at_end()", "void look_play(bool play)",
                     "bool look_hide()", "bool look_key()", "std::uint32_t look_yaw(std::uint32_t bits)", "void look_stick(bool left)"):
            self.assertIn(name, system)
        abi = (ROOT / package.VENDORED / "runtime/include/ps2/ee_live_abi.hpp").read_text(encoding="utf-8")
        for name in ("X(void, look_at,", "X(void, look_at_end,", "X(void, look_play,", "X(bool, look_hide,", "X(bool, look_key,",
                     "X(std::uint32_t, look_yaw,", "X(void, look_stick,"):
            self.assertIn(name, abi)

    def test_free_camera_is_a_setting(self):
        # free_camera in keys.ini, the quick menu and the launcher; off leaves the game's camera alone.
        system = (ROOT / package.VENDORED / "runtime/src/system.cpp").read_text(encoding="utf-8")
        self.assertIn("if (!g_options.free_camera.load(std::memory_order_relaxed))", system)
        keymap = (ROOT / package.VENDORED / "host/keymap.cpp").read_text(encoding="utf-8")
        self.assertIn('name == "freecamera"', keymap)
        self.assertIn('"freecamera", std::string("free_camera = ")', keymap)
        for name in ("host/quickmenu.cpp", "host/window.cpp"):
            self.assertIn("case Command::free_camera:", (ROOT / package.VENDORED / name).read_text(encoding="utf-8"))
        launcher = (ROOT / "release/LauncherWin.cpp").read_text(encoding="utf-8")
        self.assertIn('"freecamera", now.camera ? "free_camera = on" : "free_camera = off"', launcher)
        self.assertIn('free_camera = view::field(Page::Controls, L"Free camera (experimental)"', launcher)
        # It is experimental, and says so wherever it can be switched and in the player's guide and release notes.
        quickmenu = (ROOT / package.VENDORED / "host/quickmenu.cpp").read_text(encoding="utf-8")
        self.assertIn('"Free camera (experimental):  < "', quickmenu)
        setting = next(s for s in json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))["settings"] if s["id"] == "free_camera")
        self.assertEqual(setting["label"], "Free camera (experimental)")
        self.assertIn("### Free camera (experimental)", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn("**Free camera (experimental)**", (ROOT / "release/notes-0.1.0.md").read_text(encoding="utf-8"))
        # Being experimental, it is off until the player turns it on: in the runtime, the window's keys.ini, and the launcher.
        options = (ROOT / package.VENDORED / "runtime/include/ps2/system.hpp").read_text(encoding="utf-8")
        self.assertIn("std::atomic<bool> free_camera{false};", options)
        window = (ROOT / package.VENDORED / "host/window.cpp").read_text(encoding="utf-8")
        self.assertIn("!ps2::g_options.free_camera_off && g_keys.free_camera == 1) ps2::g_options.free_camera = true;", window)
        self.assertIn("int camera = 0;", launcher)
        self.assertIn('if (camera == "on" || camera == "1" || camera == "yes") s.camera = 1;', launcher)

    def test_replays_give_the_free_camera_the_recorded_stick(self):
        # A recording holds the pad only where it changed. The game keeps what it was last given, and the free camera reads the frame's
        # own pad state: a replay gives it the recording's in every frame, or a run that turned the camera does not replay.
        quick = (ROOT / package.VENDORED / "runtime/src/quick_keys.inc").read_text(encoding="utf-8")
        self.assertIn("if (g_rep.have[p]) pads[p] = g_rep.held[p];", quick)

    def test_controls_page_starts_below_the_device_cards(self):
        # The Controls page draws a keyboard card and a controller card at the top; its fields start below them.
        launcher = (ROOT / "release/LauncherWin.cpp").read_text(encoding="utf-8")
        self.assertIn("constexpr int controls_top = view::device_cards_bottom + 16;", launcher)
        placed = [s for s in launcher.split(";") if "view::" in s and "(Page::Controls," in s]
        self.assertEqual(len(placed), 6)
        for statement in placed:
            self.assertIn("controls_top", statement)
        view = (ROOT / "release/LauncherView.cpp").read_text(encoding="utf-8")
        self.assertIn("270, device_cards_bottom - 132);", view)

    def test_picture_instructions(self):
        # Both fields drawn at one height (always), and the motion blur strength read as 0 while the player has it off.
        lines = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-picture.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([fields for fields in lines if fields], [["001F0D5C", "30420000", "always"], ["001F112C", "00000000", "always"],
                                                                  ["00100148", "24030000", "motion_blur_off"]])
        self.assertIn('--toggles "$here/mmx7-picture.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))
        translator = (ROOT / package.VENDORED / "recomp/main.cpp").read_text(encoding="utf-8")
        for condition in ('condition == "always"', 'condition == "motion_blur_off"'):
            self.assertIn(condition, translator)
        keymap = (ROOT / package.VENDORED / "host/keymap.cpp").read_text(encoding="utf-8")
        self.assertIn('name == "motionblur"', keymap)
        launcher = (ROOT / "release/LauncherWin.cpp").read_text(encoding="utf-8")
        self.assertIn('"motionblur", now.blur ? "motion_blur = on" : "motion_blur = off"', launcher)

    def test_large_texture_coordinates_are_numbers(self):
        # The game's last draw of a 3D frame and its film subtitles use S, T and Q with an exponent of 255 (no NaN on the GS).
        gs = (ROOT / package.VENDORED / "runtime/src/gs/gs.cpp").read_text(encoding="utf-8")
        self.assertEqual(gs.count("set_stq(v, sbits, tbits, qbits);"), 2)
        self.assertNotIn("std::memcpy(&v.s, &sbits, 4);\n    std::memcpy(&v.t, &tbits, 4);\n    v.u", gs)

    def test_boot_screens_stay_4_3(self):
        # The boot screens draw 12 to 14 shapes in perspective, the title 90 and more: hud.txt's min_3d sits between.
        lines = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-hud.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([fields for fields in lines if fields][0], ["min_3d", "50"])
        self.assertIn('"$here/mmx7-hud.txt" > "$game/hud.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))
        gs = (ROOT / package.VENDORED / "runtime/src/gs/gs.cpp").read_text(encoding="utf-8")
        self.assertIn('" min_3d %u"', gs)
        self.assertIn("g_3d >= hud::g_min_3d", gs)

    def test_button_icons_reach_the_game_folder(self):
        art = (ROOT / package.VENDORED / "runtime/src/gs/gpu/button_art.inc").read_text(encoding="utf-8")
        drawn = {(int(style), name) for style, name in re.findall(r'\{([0-9]), "([a-z_0-9]+)"', art)}
        icons = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-buttons.txt").read_text(encoding="ascii").splitlines()]
        icons = [fields for fields in icons if fields]
        self.assertTrue(icons)
        for word, hash_, buttons in icons:
            self.assertEqual(word, "icon")
            self.assertRegex(hash_, r"^[0-9a-f]{16}$")
            self.assertLessEqual(len(buttons.split("/")), 2)  # one button, or two one above the other
            for button in buttons.split("/"):
                for style in (2, 3, 4):  # PlayStation, Xbox and Nintendo Switch each have a picture of the button
                    self.assertIn((style, button), drawn)
        self.assertEqual(len({fields[1] for fields in icons}), len(icons))
        self.assertIn('"$here/mmx7-buttons.txt" > "$game/buttons.txt"', (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8"))
        self.assertIn("upper.find('/')", (ROOT / package.VENDORED / "runtime/src/gs/gpu/buttons.inc").read_text(encoding="utf-8"))
        self.assertIn("Creative Commons Zero", art)

    def test_status_display_goes_to_the_right_edge(self):
        # Its sprites' three pages, held to the rows it lies in; the numbers R3 shows beside the bars, from a font page's lower rows,
        # drawn after the bars (follows: before them the same digits are damage numbers); the labels the game puts in the scene before
        # the status display (damage numbers and picked-up items from that font page, item and room names below it), which must not
        # make a frame a menu's; its untextured bar fills with them (hud_fills); and the markers around the enemy it faces, 2D at the
        # enemy's depth placed with the widened projection, kept where the game puts them (depth_tested_is_3d_below). Each label or
        # marker drawn first made its frame a menu's and put the status display back in the middle while it showed.
        lines = [line.split("#")[0].split() for line in (ROOT / "scripts/mmx7-hud.txt").read_text(encoding="ascii").splitlines()]
        self.assertEqual([fields for fields in lines if fields][1:], [["hud_page", "3D40", "tbw", "2", "rows", "8", "72"],
                                                                     ["hud_page", "3D80", "tbw", "2", "rows", "8", "72"],
                                                                     ["hud_page", "3DC0", "tbw", "4", "rows", "8", "72"],
                                                                     ["hud_page", "3E00", "tbw", "2", "rows", "40", "72", "texels", "96", "127",
                                                                      "follows"],
                                                                     ["label_page", "3E00", "tbw", "2"], ["labels_outside_hud_rows"],
                                                                     ["hud_fills"], ["depth_tested_is_3d_below", "FF0000"]])
        gs = (ROOT / package.VENDORED / "runtime/src/gs/gs.cpp").read_text(encoding="utf-8")
        self.assertIn('std::string(flag) == "hud_fills"', gs)
        self.assertIn("hud::holds(", gs)
        self.assertIn('" depth_tested_is_3d_below %x"', gs)
        self.assertIn("world = s.queue[i].z < hud::g_depth_world_below;", gs)
        self.assertIn('else if (key == "texels" && is_number(i + 2)) r.vtop = num(i + 1), r.vbottom = num(i + 2)', gs)  # rows of the texture
        self.assertIn('else if (key == "follows" && word == "hud_page") r.follows = true, ++i;', gs)
        self.assertIn("(!r.follows || g_frame == 1))\n            return true;", gs)
        self.assertIn('std::string(flag) == "labels_outside_hud_rows"', gs)
        self.assertIn("if (hud::g_frame < 0 && !label) {", gs)
        # Frame generation records a 2D shape where the widescreen picture draws it, not where the game put it.
        self.assertIn("if (q != s.queue) fg::placed(q, needed);", gs)

    def test_overlay_image_is_named_as_the_translator_names_it(self):
        # mmx7_overlay.py writes games/mmx7/overlays/<base>_<crc>.bin; the entry tokens use that name.
        overlay = (ROOT / "scripts/mmx7_overlay.py").read_text(encoding="utf-8")
        self.assertIn("BASE = 0x002E7000", overlay)
        self.assertIn('"%08X_%08X.bin"', overlay)
        build = (ROOT / "scripts/build_game.sh").read_text(encoding="utf-8")
        self.assertIn("mmx7_overlay.py", build)
        port = (ROOT / package.VENDORED / "scripts/port.sh").read_text(encoding="utf-8")
        self.assertIn('overlays=(--overlays "$game/overlays")', port)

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
        self.assertEqual([fields[0] for fields in layouts], ["vu1", "entries"] * 3 + ["vu0", "entries"])
        names = [name for fields in layouts if fields[0] == "entries" for name in fields[1:]]
        self.assertEqual(len(names), 41)
        self.assertEqual(len(set(names)), 41)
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

    def test_documents_do_not_rename_the_build_folder(self):
        runtime = package.runtime_files(self.source, self.icon)
        self.assertEqual(package.runtime_revision(runtime), self.revision)
        self.assertFalse([name for name in runtime if name.endswith(".md")])
        changed = dict(runtime, **{"scripts/build_game.sh": runtime["scripts/build_game.sh"] + b"\n"})
        self.assertNotEqual(package.runtime_revision(changed), self.revision)

    def test_manifest_names_this_runtime(self):
        package.check_profile(json.loads(self.source["recomplauncher.json"]), self.revision)

    def test_every_vendored_file_is_build_source(self):
        vendored = [name for name in self.source if name.startswith("src/")]
        self.assertGreater(len(vendored), 250)
        for name in vendored:
            self.assertTrue(name.startswith(package.VENDORED + "/") and package.allowed(name[len(package.VENDORED) + 1:]), name)


class Manifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))
        cls.launcher = (ROOT / "release/LauncherWin.cpp").read_text(encoding="utf-8")
        cls.worker = WORKER.read_text(encoding="utf-8")

    def test_disc_matches_the_worker(self):
        (game,) = self.profile["inputs"]
        self.assertEqual(game["id"], "game")
        self.assertEqual(game["check"], {"ids": [constant(self.worker, "Serial")], "iso9660": constant(self.worker, "BootName")})
        self.assertEqual(game["dumps"], [{"name": "USA", "size": int(constant(self.worker, "DiscSize")), "crc32": "f072e2c9"}])
        self.assertEqual(game["formats"], [{"type": "file", "extensions": ["iso"]}])
        self.assertEqual(constant(self.worker, "Serial"), package.SERIAL)

    def test_commands(self):
        self.assertEqual(self.profile["format"], 1)
        # RecompLauncher runs the first program made for the player's system: the EXE on Windows, the script on Linux.
        self.assertEqual(self.profile["start"], {"program": [package.WINDOWS_EXE, package.LINUX_LAUNCHER], "args": ["--play"]})
        prepare = self.profile["prepare"]
        self.assertEqual(prepare["program"], [package.WINDOWS_EXE, package.LINUX_LAUNCHER])
        self.assertEqual(prepare["args"], ["--prepare-content", "--game={input:game}"])
        self.assertIs(prepare["keeps_copy"], True)
        for path in prepare["done"]:
            self.assertRegex(path, r"^\{data\}/Installations/[0-9a-f]{16}/SLUS-20487/")
        # One list serves both systems, so it names only what both launchers' ready() look for.
        self.assertEqual([path.split("/SLUS-20487/")[1] for path in prepare["done"]], ["ready", "games/mmx7/disc.iso"])
        linux = (ROOT / "release/launcher_linux.sh").read_text(encoding="utf-8")
        for name in ("ready", "games/mmx7/disc.iso"):
            self.assertIn(name, re.search(r"^ready\(\) \{.*\}$", linux, re.M)[0])
        self.assertIn('L"games/mmx7/disc.iso"', self.launcher)
        self.assertIn('region / L"ready"', self.launcher)
        # The Linux launcher answers RecompLauncher's commands, with the data folder RecompLauncher gives it.
        for text in ("--prepare-content) managed_prepare", "--play) play", "RECOMPLAUNCHER_DATA", "--game=*)"):
            self.assertIn(text, linux)

    def test_folders_are_the_launchers(self):
        self.assertEqual(self.profile["folders"], {"game": [{"path": "{data}/Installations"}],
                                                   "saves": [{"path": "{data}/Memory Cards"}],
                                                   "logs": [{"path": "{data}/logs"}]})
        self.assertEqual(self.profile["saves"], ["{data}/Memory Cards/mmx7.ps2", "{data}/keys.ini"])
        for text in ('L"Memory Cards/mmx7.ps2"', 'L"keys.ini"', 'data / L"logs"', 'data / L"Installations"'):
            self.assertIn(text, self.launcher)

    def test_every_setting_is_an_option_the_launcher_reads(self):
        accepted = {"--windowed", "--fullscreen", "--fps=off", "--fps=120", "--fps=180", "--fps=240"}
        accepted |= {f"--scale={n}" for n in range(1, 7)}
        accepted |= {"--look=" + word for word in words(self.launcher, "look_words")}
        accepted |= {"--sharp-2d=" + word for word in words(self.launcher, "sharp_words")}
        accepted |= {"--vsync=" + word for word in words(self.launcher, "sync_words")}
        accepted |= {"--fps-counter=" + word for word in words(self.launcher, "counter_words")}
        zones = re.search(r"const int zones\[\] = \{([0-9, ]+)\};", self.launcher).group(1)
        accepted |= {"--stick-deadzone=" + zone.strip() for zone in zones.split(",")}
        accepted |= {"--hdr=off", "--hdr=on"}
        for name, option, zero in (("papers", "--hdr-paper-white=", "windows"), ("peaks", "--hdr-peak=", "off")):
            values = re.search(r"const int " + name + r"\[\] = \{([0-9, ]+)\};", self.launcher).group(1)
            accepted |= {option + (n.strip() if n.strip() != "0" else zero) for n in values.split(",")}
        accepted |= {"--aspect=4:3", "--aspect=16:9", "--aspect=ultrawide", "--motion-blur=on", "--motion-blur=off"}
        accepted |= {"--free-camera=on", "--free-camera=off"}
        accepted |= {"--button-prompts=" + word for word in words(self.launcher, "prompt_words")}
        for option in ("--aspect=4:3", "--aspect=16:9", "--aspect=ultrawide", "--hdr=off", "--hdr=on", "--motion-blur=on", "--motion-blur=off",
                       "--free-camera=on", "--free-camera=off"):
            self.assertIn(f'L"{option}"', self.launcher)
        seen = set()
        for setting in self.profile["settings"]:
            self.assertEqual(setting["in"], "args")
            self.assertEqual(setting["choices"][0]["args"], [], setting["id"])
            for choice in setting["choices"]:
                self.assertLessEqual(set(choice["args"]), accepted, choice["label"])
                seen.update(choice["args"])
        self.assertEqual(seen, accepted)
        for option in ("--windowed", "--fullscreen", "--scale=", "--fps=", "--look=", "--sharp-2d=", "--vsync=",
                       "--fps-counter=", "--stick-deadzone=", "--hdr-paper-white=", "--hdr-peak=", "--button-prompts="):
            self.assertIn(f'L"{option}', self.launcher)

    def test_setting_words_are_the_games(self):
        keymap = (ROOT / package.VENDORED / "host/keymap.cpp").read_text(encoding="utf-8")
        self.assertEqual(words(self.launcher, "look_words"),
                         re.findall(r'"([a-z_]+)"', re.search(r"words\[kLookCount\] = \{([^}]+)\}", keymap)[1]))
        self.assertEqual(words(self.launcher, "sharp_words"),
                         re.findall(r'"([a-z_]+)"', re.search(r"kWords\[\] = \{([^}]+)\}", keymap)[1]))
        # the button prompts words, in the order of the game's setting (0 automatic ... 4 Nintendo Switch)
        self.assertEqual(words(self.launcher, "prompt_words"),
                         re.findall(r'"([a-z_]+)"', re.search(r"button_prompts_word\(int prompts\) \{[^{]*\{([^}]+)\}", keymap)[1]))
        # The template the launcher starts keys.ini from only has names the game reads.
        for line in (ROOT / "scripts/keys.ini").read_text(encoding="utf-8").splitlines():
            if line and line[0] != "#":
                name = line.split("=")[0].strip()
                squashed = name.replace("_", "")
                self.assertTrue(f'{{"{name}"' in keymap or f'name == "{squashed}"' in keymap, name)


class LauncherSources(unittest.TestCase):
    def test_names(self):
        files = [ROOT / "release" / name for name in package.LAUNCHER + ("install_windows.ps1",)] + [WORKER]
        for path in files:
            source = path.read_text(encoding="utf-8")
            for other in ("Command Mission", "MMXCM", "mmxcm", "GXRP08", "CommandMission", "dolphin", "Dolphin"):
                self.assertNotIn(other, source, f"{path.name}: {other}")
        installer = (ROOT / "release/install_windows.ps1").read_text(encoding="utf-8")
        self.assertIn(r"Source\scripts\prepare_windows.ps1", installer)
        self.assertIn("scripts/prepare_windows.ps1", package.SCRIPTS)

    def test_version(self):
        build, version = package.release_version({"release/version.txt": (ROOT / "release/version.txt").read_bytes()})
        self.assertGreaterEqual(build, 1)
        self.assertTrue((ROOT / f"release/notes-{version}.md").is_file())
        self.assertIn(f"v{version}", (ROOT / "README.md").read_text(encoding="utf-8"))
        notices = (ROOT / "THIRD_PARTY.md").read_text(encoding="utf-8")
        self.assertIn(package.LLVM_MINGW[0].split("/")[-2], notices)


if __name__ == "__main__":
    unittest.main()
