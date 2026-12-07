"""Read mod keys and compare bindings in invented folders."""

from __future__ import annotations

import contextlib
import errno
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple
from unittest import mock

import tld_example_save as example
import tld_settings as settings
from test_tld_settings import KEYBOARD, MOUSE, button, device
from tld_keys import KEY_CODES
from tld_save_codec import DecodedSave, JsonValue, encode_save

EXAMPLE_TABLE = """Settings files: 5 in Mods, and tld_hotkeys.json in UserData.
Mod                  | Setting            | Key             | DLL
CampLantern          | lightKey           | L               | CampLantern.dll
CampLantern          | aimButton          | Mouse0          | CampLantern.dll
HotkeyMod            | hotkey for 2 items | F1              | HotkeyMod.dll
HotkeyMod            | hotkey for 1 item  | F2              | HotkeyMod.dll
QuickHands           | bulkKey            | LeftShift       | QuickHands.dll
QuickHands           | dropKey            | Q               | QuickHands.dll
QuickHands           | backButton         | Mouse4          | QuickHands.dll
QuickHandsContainers | openAllKey         | Q               | none of this name
Snapshot Saver       | saveKey            | F5              | Snapshot.Saver.dll
Snapshot Saver       | loadKey            | F9              | Snapshot.Saver.dll
Snapshot Saver       | padSaveButton      | JoystickButton3 | Snapshot.Saver.dll
TrailMarker          | markKey            | L               | TrailMarker.dllBAK, turned off
TrailMarker          | eraseKey           | Q               | TrailMarker.dllBAK, turned off
On more than one setting
Q: QuickHands dropKey, QuickHandsContainers openAllKey""".splitlines()
GAME = "Also on a key or button of the game"
NOGAME = "No key of a mod is on a key or button of the game."
HINT = "Use --settings SETTINGS to compare the keys with a settings file of the game."
LAST = "Keys that a mod sets in its own code are not shown. No settings file holds them."
ONE_PAD = ("1 key is a button of a game pad. A settings file holds no pad map, "
           "so it is not compared with the game.")
ONE_MOUSE = ("1 key is a mouse button that the game's mouse map has no element for, "
             "so it is not compared with the game.")


def command(main: Callable[[Sequence[str]], int], args: Sequence[str]) -> Tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


def rows(lines: Sequence[str]) -> List[Tuple[str, ...]]:
    return [tuple(cell.strip() for cell in line.split("|")) for line in lines
            if " | " in line and not line.startswith("Mod ")]


def contents(root: Path) -> Dict[Path, Optional[Tuple[bytes, int]]]:
    return {p.relative_to(root): (p.read_bytes(), p.stat().st_mtime_ns) if p.is_file() else None
            for p in root.rglob("*")}


class ModKeysTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game = self.root / "Game"
        self.mods = self.game / "Mods"
        self.mods.mkdir(parents=True)
        self.userdata = self.game / "UserData"
        self.userdata.mkdir()
        self.settings = self.root / "settings_survival.281"
        self.settings.write_bytes(example.example_settings())

    def call(self, *args: str, game: Optional[Path] = None) -> Tuple[int, str, str]:
        import tld_mod_keys
        return command(tld_mod_keys.main, ["keys", str(game or self.game), *args])

    def listing(self, compare: bool = False) -> List[str]:
        args = ["--settings", str(self.settings)] if compare else []
        code, out, err = self.call(*args)
        self.assertEqual((code, err), (0, ""), err)
        return out.splitlines()

    def put(self, name: str, value: object, bom: bool = False) -> None:
        (self.mods / name).write_bytes(json.dumps(value).encode("utf-8-sig" if bom else "utf-8"))

    def maps(self, keyboard: List[JsonValue], mouse: List[JsonValue]) -> None:
        self.settings.write_bytes(encode_save(DecodedSave({KEYBOARD: keyboard, MOUSE: mouse, "m_Dict": {}})))

    def test_invented_game_line_for_line_in_both_views(self) -> None:
        folder = self.root / "example"
        example.write_example(folder)
        self.game = folder / "TheLongDark"
        self.settings = folder / "settings_survival.189457"
        off = "2 settings of a mod that is turned off are listed, and no check counts them."
        self.assertEqual(self.listing(), EXAMPLE_TABLE + [HINT, off, LAST])
        self.assertEqual(self.listing(True), EXAMPLE_TABLE + [
            GAME, "F5: Snapshot Saver saveKey; the game: F5 for QuickSave",
            "LeftShift: QuickHands bulkKey; the game: LeftShift for Sprint",
            "Mouse0: CampLantern aimButton; the game: Left Mouse Button for Fire, Interact",
            off, ONE_PAD, LAST])

    def test_only_top_level_files_and_exact_text_values_count(self) -> None:
        self.put("Pine.Arc.JsOn", {"plain": "Backspace", "unused": "None", "case": "f5", "number": 286,
                                   "count": True, "blank": None, "mode": "AlwaysOn",
                                   "pouch": ["Space", {"strap": ["Q", "LeftCurlyBracket"]}, [], " q "],
                                   "weather": "Clear"}, bom=True)
        self.put("Ridge.json", {"turn": "Mouse2", "spare": "None"})
        self.put("Pine.json.off", {"leak": "K"})
        nested = self.mods / "data.json"
        nested.mkdir()
        (nested / "Pine.json").write_text('{"leak":"K"}', encoding="utf-8")
        (self.userdata / "Other.json").write_text('{"F2":[]}', encoding="utf-8")
        (self.userdata / "MelonPreferences.cfg").write_bytes(b"F2")
        lines = self.listing()
        self.assertEqual(lines[0], "Settings files: 2 in Mods. UserData holds no tld_hotkeys.json.")
        self.assertEqual([row[:3] for row in rows(lines)], [
            ("Pine.Arc", "plain", "Backspace"), ("Pine.Arc", "pouch[0]", "Space"),
            ("Pine.Arc", "pouch[1] > strap[0]", "Q"), ("Pine.Arc", "pouch[1] > strap[1]", "LeftCurlyBracket"),
            ("Pine.Arc", "weather", "Clear"), ("Ridge", "turn", "Mouse2")])
        self.assertEqual(lines[-3:], ["No key is on more than one setting.", HINT, LAST])

    def test_all_key_names_and_bounds_including_aliases(self) -> None:
        names = [name for name in KEY_CODES.values() if name != "None"]
        names.extend("Percent LeftCurlyBracket Pipe RightCurlyBracket Tilde LeftApple LeftMeta "
                     "RightApple RightMeta".split())
        names.extend(f"Mouse{i}" for i in range(7))
        names.extend(f"Joystick{pad}Button{i}" for pad in ("", *map(str, range(1, 9))) for i in range(20))
        bad = ["None", " Keypad0", "mouse0", "Mouse7", "JoystickButton20", "Joystick0Button0",
               "Joystick9Button19", "Joystick1Button02", "Leftmeta", "RightApple ", "F16"]
        self.put("Pebble.json", {f"cell{i}": name for i, name in enumerate(names + bad)})
        self.assertEqual([row[2] for row in rows(self.listing())], names)

    def test_dll_names_order_and_disabled_rows(self) -> None:
        self.put("Bird's Nest.json", {"dial": "F9", "extra": "F10"})
        self.put("Kit2.json", {"second": "J"})
        self.put("Kit10.json", {"first": "J"})
        self.put("Kit3.json", {"switch": "F9"})
        self.put("Kit10Tins.json", {"latch": "F9"})
        for name in ("Bird.s.Nest.DLL", "Bird_s_Nest.dll", "Bird's Nest.dllBAK", "Kit2.DlL.disabled",
                     "Kit2.dllBAK", "Kit10.dllBAK", "Kit3.dllBAK", "Kit3.Dll", "Kit10Tins.zz"):
            (self.mods / name).write_bytes(b"")
        lines = self.listing(True)
        self.assertEqual([(r[0], r[3]) for r in rows(lines)], [
            ("Bird's Nest", "Bird.s.Nest.DLL"), ("Bird's Nest", "Bird.s.Nest.DLL"),
            ("Kit2", "Kit2.DlL.disabled, turned off"), ("Kit3", "Kit3.Dll"),
            ("Kit10", "Kit10.dllBAK, turned off"), ("Kit10Tins", "none of this name")])
        self.assertIn("F9: Bird's Nest dial, Kit3 switch, Kit10Tins latch", lines)
        self.assertIn(NOGAME, lines)
        self.assertIn("2 settings of a mod that is turned off are listed, and no check counts them.", lines)
        self.assertFalse(any(line.startswith("J:") for line in lines))

    def test_shared_keys_use_canonical_names_device_order_and_row_order(self) -> None:
        self.put("Gate10.json", {"a": "LeftCommand", "b": "F10", "c": "F9",
                                 "d": "Mouse2", "e": "JoystickButton12"})
        self.put("gate2.json", {"b": "F10", "a": "F9", "first": "LeftMeta", "second": "LeftApple",
                                "again": "F9", "pad": "JoystickButton12", "mouse": "Mouse2"})
        lines = self.listing()
        self.assertEqual(lines[lines.index("On more than one setting") + 1:-2], [
            "F9: gate2 a, gate2 again, Gate10 c", "F10: gate2 b, Gate10 b",
            "LeftCommand: gate2 first, gate2 second, Gate10 a",
            "Mouse2: gate2 mouse, Gate10 d", "JoystickButton12: gate2 pad, Gate10 e"])

    def test_hotkeys_validate_each_member_and_keep_readable_neighbors(self) -> None:
        (self.userdata / "tld_hotkeys.json").write_bytes(json.dumps({
            "F3": ["Q", "Mouse0"], "F5": [], "Torch": [], "f7": ["stone"], "None": ["stone"],
            "F8": "stone", "F9": ["stone", 4], "F2": ["stick"]}).encode("utf-8-sig"))
        (self.mods / "HotkeyMod.dll.disabled").write_bytes(b"")
        lines = self.listing(True)
        self.assertEqual(lines[0], "Settings files: 0 in Mods, and tld_hotkeys.json in UserData.")
        self.assertEqual([(r[1], r[2]) for r in rows(lines)], [
            ("hotkey for 2 items", "F3"), ("hotkey for 0 items", "F5"), ("hotkey for 1 item", "F2")])
        self.assertTrue(all(r[0] == "HotkeyMod" and r[3] == "HotkeyMod.dll.disabled, turned off"
                            for r in rows(lines)))
        self.assertIn(NOGAME, lines)
        prefix = r"UserData\tld_hotkeys.json: the field "
        self.assertEqual(lines[lines.index("Not read") + 1:], [
            prefix + "Torch is not the name of a key", prefix + "f7 is not the name of a key",
            prefix + "None is not the name of a key", prefix + "F8 does not hold a list of item names",
            prefix + "F9 does not hold a list of item names",
            "The keys of what was not read are missing above.", LAST])

    def test_file_diagnostics_keep_good_rows_in_natural_file_order(self) -> None:
        for name, value in (("List.json", []), ("Root2.json", "F3"), ("Root10.json", 14.5),
                            ("Root3.json", False), ("Zero.json", None), ("Good.json", {"dial": "H"})):
            self.put(name, value)
        (self.mods / "Broken.json").write_bytes(b"{")
        (self.mods / "Latin.json").write_bytes(b'{"key":"\xff"}')
        locked = self.mods / "Locked.json"
        locked.write_bytes(b"{}")
        (self.userdata / "tld_hotkeys.json").write_bytes(b"[]")
        read = Path.read_bytes

        def read_bytes(path: Path) -> bytes:
            if path == locked:
                raise PermissionError(errno.EACCES, "locked for this test", str(path))
            return read(path)

        with mock.patch.object(Path, "read_bytes", read_bytes):
            lines = self.listing()
        self.assertEqual(lines[0], "Settings files: 9 in Mods, and tld_hotkeys.json in UserData.")
        self.assertEqual(rows(lines), [("Good", "dial", "H", "none of this name")])
        with self.assertRaises(json.JSONDecodeError) as malformed:
            json.loads("{")
        self.assertEqual(lines[lines.index("Not read") + 1:], [
            rf"Mods\Broken.json: not JSON: {malformed.exception}", r"Mods\Latin.json: not UTF-8",
            r"Mods\List.json: it holds a list, not an object",
            r"Mods\Locked.json: cannot be opened: locked for this test",
            r"Mods\Root2.json: it holds text, not an object",
            r"Mods\Root3.json: it holds true or false, not an object",
            r"Mods\Root10.json: it holds a number, not an object",
            r"Mods\Zero.json: it holds null, not an object",
            r"UserData\tld_hotkeys.json: it holds a list, not an object",
            "The keys of what was not read are missing above.", LAST])

    def test_game_controls_marks_unread_bindings_and_notes(self) -> None:
        self.put("Wick.json", {"open": "J", "hook": "LeftApple", "press": "Mouse0"})
        self.put("Old.json", {"spare": "J"})
        (self.mods / "Old.dllBAK").write_bytes(b"")
        chords = button("16", key="106", modifierKey1="1") + button("82", key="106", modifierKey1="1",
                                                                    invert="true", enabled="false")
        keys = button("83", key="106") + button("18", key="310") + chords
        keyboard = device("Keyboard", keys, enabled="false")
        self.maps([keyboard, device("Keyboard", button("x", key="115"))],
                  [device("Mouse", button("45", "3", "0") + button("6", "3", "0", enabled="false"))])
        lines = self.listing(True)
        self.assertEqual(lines[lines.index(GAME):], [
            GAME, "J: Wick open; the game: Control+J for Clothing (off) (inverted), Inventory; J for Journal",
            "LeftCommand: Wick hook; the game: LeftCommand for Escape",
            "Mouse0: Wick press; the game: Left Mouse Button for Fire, Interact (off)",
            "Not read", "Keyboard map 2, binding 1: actionId must be a whole number.",
            "Keyboard list holds 2 maps.", "Keyboard map 1 is disabled.",
            "1 setting of a mod that is turned off is listed, and no check counts it.", LAST])

    def test_all_mouse_pairs_axes_and_distinct_uncompared_buttons(self) -> None:
        self.put("Rook.json", {**{f"k{i}": f"Mouse{i}" for i in range(7)}, "extra": "Mouse5",
                               "j": "JoystickButton3", "same": "JoystickButton3", "k": "Joystick8Button19"})
        self.maps([], [device("Mouse", "".join(button("45", str(i), "0") for i in range(10)))])
        lines = self.listing(True)
        expected = ["Left Mouse Button", "Right Mouse Button", "Mouse Button 3",
                    "Mouse Button 4", "Mouse Button 5"]
        self.assertEqual(lines[lines.index(GAME) + 1:lines.index("Keyboard list holds 0 maps.")],
                         [f"Mouse{i}: Rook k{i}; the game: {name} for Fire" for i, name in enumerate(expected)])
        self.assertEqual(lines[-3:], [
            "2 keys are buttons of a game pad. A settings file holds no pad map, "
            "so they are not compared with the game.",
            "2 keys are mouse buttons that the game's mouse map has no element for, "
            "so they are not compared with the game.",
            LAST])
        self.put("Rook.json", {"one": "Mouse6", "also": "Mouse6",
                               "j": "JoystickButton0", "j2": "JoystickButton0"})
        self.assertEqual(self.listing(True)[-3:], [ONE_PAD, ONE_MOUSE, LAST])
        self.assertEqual(self.listing()[-2:], [HINT, LAST])

    def test_no_rows_missing_userdata_and_no_game_overlap(self) -> None:
        self.userdata.rmdir()
        self.put("Chalk.json", {"a": "None", "b": "AlwaysOn", "c": 97})
        self.assertEqual(self.listing(True), [
            "Settings files: 1 in Mods. UserData holds no tld_hotkeys.json.",
            "No settings file of a mod holds a key.", "No key is on more than one setting.", NOGAME, LAST])

    def test_game_folder_refusals(self) -> None:
        no_mods = self.root / "Elsewhere"
        no_mods.mkdir()
        (no_mods / "Mods").write_bytes(b"file")
        above = self.root / "mOdS"
        above.mkdir()
        for path, words in ((self.root / "Missing", ("folder",)), (self.settings, ("folder",)),
                            (no_mods, ("MelonLoader", "Mods", "game's folder", "Steam", "TheLongDark")),
                            (above, ("folder above",))):
            with self.subTest(path=path.name):
                code, out, err = self.call(game=path)
                self.assertEqual((code, out), (1, ""))
                self.assertTrue(err.startswith("Refused: "), err)
                for word in words:
                    self.assertIn(word, err)

    def test_settings_refusals_and_disk_errors_match_keys_exactly(self) -> None:
        self.put("Wick.json", {"open": "J"})
        for data in (b"broken", example.example_profile(), example.example_saves()["sandbox1"],
                     encode_save(DecodedSave({"m_Dict": {}})),
                     encode_save(DecodedSave({KEYBOARD: [None], "m_Dict": {}})),
                     encode_save(DecodedSave({KEYBOARD: ["<KeyboardMap>"], "m_Dict": {}})),
                     encode_save(DecodedSave({KEYBOARD: [], MOUSE: ["<Other/>"], "m_Dict": {}}))):
            self.settings.write_bytes(data)
            expected = command(settings.main, ["keys", str(self.settings)])
            self.assertEqual(expected[0:2], (1, ""))
            self.assertEqual(self.call("--settings", str(self.settings)), expected)
        for path in (self.root / "missing", self.userdata):
            expected = command(settings.main, ["keys", str(path)])
            self.assertEqual(expected[0:2], (2, ""))
            self.assertEqual(self.call("--settings", str(path)), expected)

    def test_reading_opens_only_settings_files_and_writes_nothing(self) -> None:
        self.put("Sleet.json", {"key": "F5"})
        (self.mods / "Sleet.dll").write_bytes(b"leave these bytes alone")
        (self.userdata / "tld_hotkeys.json").write_bytes(b'{"Q":[]}')
        before = contents(self.root)
        allowed = {self.mods / "Sleet.json", self.userdata / "tld_hotkeys.json", self.settings}
        opened: List[Path] = []
        read = Path.read_bytes

        def read_bytes(path: Path) -> bytes:
            opened.append(path)
            self.assertIn(path, allowed)
            return read(path)

        with mock.patch.object(Path, "read_bytes", read_bytes):
            self.listing(True)
        self.assertEqual(set(opened), allowed)
        self.assertEqual(contents(self.root), before)


if __name__ == "__main__":
    unittest.main()
