"""Read mod keys and compare bindings in invented folders."""

from __future__ import annotations

import contextlib
import errno
import io
import json
import os
import tempfile
import unittest
from dataclasses import FrozenInstanceError, is_dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple
from unittest import mock

import tld_example_save as example
import tld_mod_keys as mod_keys
import tld_settings as settings
from test_tld_settings import KEYBOARD, MOUSE, button, device
from tld_keys import FIXED_KEYS, KEY_CODES
from tld_save_codec import DecodedSave, JsonValue, encode_save
from tld_save_edit import EditError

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
NUMPAD: List[str] = [f"Keypad{i}" for i in range(10)] + [
    "KeypadPeriod", "KeypadDivide", "KeypadMultiply", "KeypadMinus", "KeypadPlus", "KeypadEnter",
    "KeypadEquals"]
FUNCTION_KEYS: List[str] = [f"F{i}" for i in range(1, 16)]
FIXED = "Never free: F8, F9, F10. The game reads them in its own code."
SHOTS = {key: f"the game: {key} for {label}, fixed in its code" for key, label in FIXED_KEYS.items()}


def command(main: Callable[[Sequence[str]], int], args: Sequence[str]) -> Tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


def rows(lines: Sequence[str]) -> List[Tuple[str, ...]]:
    table = [tuple(cell.strip() for cell in line.split("|")) for line in lines if " | " in line]
    return table[1:]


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
        self.layout = self.root / "keypad.json"

    def call(self, *args: str, game: Optional[Path] = None) -> Tuple[int, str, str]:
        return command(mod_keys.main, ["keys", str(game or self.game), *args])

    def listing(self, compare: bool = False) -> List[str]:
        args = ["--settings", str(self.settings)] if compare else []
        code, out, err = self.call(*args)
        self.assertEqual((code, err), (0, ""), err)
        return out.splitlines()

    def put(self, name: str, value: object, bom: bool = False) -> None:
        (self.mods / name).write_bytes(json.dumps(value).encode("utf-8-sig" if bom else "utf-8"))

    def maps(self, keyboard: List[JsonValue], mouse: List[JsonValue]) -> None:
        self.settings.write_bytes(encode_save(DecodedSave({KEYBOARD: keyboard, MOUSE: mouse, "m_Dict": {}})))

    def call_layout(self, game: Optional[Path] = None,
                    settings_file: Optional[Path] = None) -> Tuple[int, str, str]:
        return command(mod_keys.main, ["layout", str(self.layout), str(game or self.game),
                                       "--settings", str(settings_file or self.settings)])

    def layout_lines(self) -> List[str]:
        code, out, err = self.call_layout()
        self.assertEqual((code, err), (0, ""), err)
        return out.splitlines()

    def set_buttons(self, *keys: str) -> None:
        buttons = [{"button": str(i), "key": key} for i, key in enumerate(keys, 1)]
        self.layout.write_bytes(json.dumps({"buttons": buttons}).encode("utf-8"))

    def test_invented_game_line_for_line_in_both_views(self) -> None:
        folder = self.root / "example"
        example.write_example(folder)
        self.game = folder / "TheLongDark"
        self.settings = folder / "settings_survival.189457"
        off = "2 settings of a mod that is turned off are listed, and no check counts them."
        self.assertEqual(self.listing(), EXAMPLE_TABLE + [HINT, off, LAST])
        self.assertEqual(self.listing(True), EXAMPLE_TABLE + [
            GAME, "F5: Snapshot Saver saveKey; the game: F5 for QuickSave",
            "F9: Snapshot Saver loadKey; the game: F9 for Screenshot, fixed in its code",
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
        self.put("Bird's Nest.json", {"dial": "F11", "extra": "F12"})
        self.put("Kit2.json", {"second": "J"})
        self.put("Kit10.json", {"first": "J"})
        self.put("Kit3.json", {"switch": "F11"})
        self.put("Kit10Tins.json", {"latch": "F11"})
        for name in ("Bird.s.Nest.DLL", "Bird_s_Nest.dll", "Bird's Nest.dllBAK", "Kit2.DlL.disabled",
                     "Kit2.dllBAK", "Kit10.dllBAK", "Kit3.dllBAK", "Kit3.Dll", "Kit10Tins.zz"):
            (self.mods / name).write_bytes(b"")
        lines = self.listing(True)
        self.assertEqual([(r[0], r[3]) for r in rows(lines)], [
            ("Bird's Nest", "Bird.s.Nest.DLL"), ("Bird's Nest", "Bird.s.Nest.DLL"),
            ("Kit2", "Kit2.DlL.disabled, turned off"), ("Kit3", "Kit3.Dll"),
            ("Kit10", "Kit10.dllBAK, turned off"), ("Kit10Tins", "none of this name")])
        self.assertIn("F11: Bird's Nest dial, Kit3 switch, Kit10Tins latch", lines)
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

    def test_layout_of_the_invented_keypad_line_for_line(self) -> None:
        folder = self.root / "example"
        example.write_example(folder)
        self.game = folder / "TheLongDark"
        self.settings = folder / "settings_survival.189457"
        self.layout = folder / "keypad.json"
        self.assertEqual(self.layout_lines(), [
            "Layout: Example Keypad, 5 buttons.", EXAMPLE_TABLE[0],
            "Button | Key     | For            | Used by",
            "1      | F5      | save           | Snapshot Saver saveKey; the game: F5 for QuickSave",
            "2      | F9      | load           | Snapshot Saver loadKey; " + SHOTS["F9"],
            "3      | L       | lantern        | CampLantern lightKey",
            "4      | Keypad5 | spare          | nothing",
            "5      | F5      | save on page 2 | Snapshot Saver saveKey; the game: F5 for QuickSave",
            "Buttons with more than one use", "1 (F5): 2 uses", "2 (F9): 2 uses", "5 (F5): 2 uses",
            "Buttons without a use", "4 (Keypad5)", "Keys on more than one button", "F5: 1, 5",
            "Set by a mod that is turned off", "3 (L): TrailMarker markKey",
            "Free on the numpad: Keypad0, Keypad1, Keypad2, Keypad3, Keypad4, Keypad6, Keypad7, Keypad8, "
            "Keypad9, KeypadPeriod, KeypadDivide, KeypadMultiply, KeypadMinus, KeypadPlus, KeypadEnter, "
            "KeypadEquals",
            "Free function keys: F3, F4, F6, F7, F11, F12, F13, F14, F15", FIXED, LAST])

    def test_layout_counts_settings_separately_and_game_controls_as_one_use(self) -> None:
        self.put("Slate10.json", {"turn": "J"})
        self.put("Slate2.json", {"fast": "J"})
        (self.mods / "Slate2.dll").touch()
        keys = button("83", key="106", enabled="false") + button("16", key="106", modifierKey1="1")
        self.maps([device("Keyboard", keys)], [device("Mouse")])
        self.set_buttons("J")
        lines = self.layout_lines()
        self.assertEqual(lines[:8], [
            "Layout: 1 button.", "Settings files: 2 in Mods. UserData holds no tld_hotkeys.json.",
            "Button | Key | For | Used by",
            "1      | J   |     | Slate2 fast, Slate10 turn; the game: Control+J for Inventory; "
            "J for Journal (off)", "Buttons with more than one use", "1 (J): 3 uses", "Every button has a use.",
            "No key is on more than one button."])
        self.put("Slate2.json", {})
        self.put("Slate10.json", {})
        lines = self.layout_lines()
        self.assertIn("No button has more than one use.", lines)
        self.assertIn("Every button has a use.", lines)

    def test_layout_matches_aliases_on_either_side_and_groups_buttons_in_layout_order(self) -> None:
        self.put("Sprig.json", {"left": "LeftCommand", "right": "RightMeta"})
        self.put("Sprig2.json", {"first": "LeftApple", "next": "LeftCommand", "last": "RightApple"})
        (self.mods / "Sprig2.dll.off").touch()
        self.maps([device("Keyboard", button("18", key="310") + button("16", key="309"))], [device("Mouse")])
        self.set_buttons("RightCommand", "LeftMeta", "LeftCommand", "RightApple")
        lines = self.layout_lines()
        right = "Sprig right; the game: RightCommand for Inventory"
        left = "Sprig left; the game: LeftCommand for Escape"
        self.assertEqual(rows(lines), [("1", "RightCommand", "", right), ("2", "LeftMeta", "", left),
                                       ("3", "LeftCommand", "", left), ("4", "RightApple", "", right)])
        self.assertEqual(lines[7:21], [
            "Buttons with more than one use", "1 (RightCommand): 2 uses", "2 (LeftMeta): 2 uses",
            "3 (LeftCommand): 2 uses", "4 (RightApple): 2 uses", "Every button has a use.",
            "Keys on more than one button", "RightCommand: 1, 4", "LeftCommand: 2, 3",
            "Set by a mod that is turned off", "1 (RightCommand): Sprig2 last",
            "2 (LeftMeta): Sprig2 first, Sprig2 next", "3 (LeftCommand): Sprig2 first, Sprig2 next",
            "4 (RightApple): Sprig2 last"])

    def test_layout_pairs_mouse_buttons_and_orders_notes_and_unread_files(self) -> None:
        self.put("Birch.json", {"extra": "Mouse6", "pad": "JoystickButton2"})
        self.put("Unread.json", False)
        mouse = "".join(button("45", str(i), "0") for i in range(10))
        self.maps([device("Keyboard", button("bad"), enabled="false")], [device("Mouse", mouse)])
        keys = [f"Mouse{i}" for i in range(6)] + ["Mouse5"]
        notes = ["Not read", "Keyboard map 1, binding 1: actionId must be a whole number.",
                 "Keyboard map 1 is disabled."]
        unread = ["Not read", r"Mods\Unread.json: it holds true or false, not an object",
                  "The keys of what was not read are missing above.", LAST]
        plural = ("2 keys are mouse buttons that the game's mouse map has no element for, "
                  "so they are not compared with the game.")
        for extra, warning in (([], ONE_MOUSE), (["Mouse6"], plural)):
            with self.subTest(extra=extra):
                self.set_buttons(*keys, *extra)
                lines = self.layout_lines()
                uses = [row[3] for row in rows(lines)]
                paired = ["Left Mouse Button", "Right Mouse Button", "Mouse Button 3",
                          "Mouse Button 4", "Mouse Button 5"]
                self.assertEqual(uses, [f"the game: {name} for Fire" for name in paired]
                                 + ["nothing", "nothing"] + (["Birch extra"] if extra else []))
                self.assertEqual(lines[lines.index("Not read"):], notes + [warning] + unread)

    def test_layout_free_keys_exclude_buttons_all_mods_and_game_bindings(self) -> None:
        self.put("Ledge.json", {"one": "F1", "digit": "Keypad1"})
        self.put("Ledge2.json", {"off": "F2", "two": "Keypad2", "only": "Keypad9"})
        (self.mods / "Ledge2.dll.off").touch()
        keys = button("16", key="259", modifierKey1="1") + button("18", key="284", enabled="false")
        self.maps([device("Keyboard", keys)], [device("Mouse")])
        self.set_buttons("Keypad4", "F4", "Keypad9")
        lines = self.layout_lines()
        self.assertIn(("3", "Keypad9", "", "nothing"), rows(lines))
        self.assertEqual(lines[lines.index("Buttons without a use"):], [
            "Buttons without a use", "1 (Keypad4)", "2 (F4)", "3 (Keypad9)",
            "No key is on more than one button.",
            "Set by a mod that is turned off", "3 (Keypad9): Ledge2 only",
            "Free on the numpad: Keypad0, Keypad5, Keypad6, Keypad7, Keypad8, KeypadPeriod, "
            "KeypadDivide, KeypadMultiply, KeypadMinus, KeypadPlus, KeypadEnter, KeypadEquals",
            "Free function keys: F5, F6, F7, F11, F12, F13, F14, F15", FIXED, LAST])
        self.set_buttons(*NUMPAD, *FUNCTION_KEYS)
        self.assertEqual(self.layout_lines()[-4:], ["No key of the numpad is free.", "No function key is free.",
                                                    FIXED, LAST])

    def test_keys_fixed_in_the_game_count_as_its_controls_in_both_views(self) -> None:
        self.assertEqual(FIXED_KEYS, {"F8": "Debug Screenshot", "F9": "Screenshot",
                                      "F10": "High Resolution Screenshot (HUD Disabled)"})
        self.assertLessEqual(set(FIXED_KEYS), set(FUNCTION_KEYS))
        self.put("Flint.json", {"spark": "F8", "glow": "F9", "plain": "F7"})
        self.put("Flint2.json", {"wide": "F10"})
        self.maps([device("Keyboard", button("93", key="290"))], [device("Mouse")])
        self.assertEqual(self.listing()[-2:], [HINT, LAST])
        lines = self.listing(True)
        self.assertEqual(lines[lines.index(GAME):], [
            GAME, "F8: Flint spark; " + SHOTS["F8"],
            "F9: Flint glow; the game: F9 for QuickSave; F9 for Screenshot, fixed in its code",
            "F10: Flint2 wide; " + SHOTS["F10"], LAST])
        self.set_buttons("F7", "F8", "F9", "F10")
        lines = self.layout_lines()
        self.assertEqual([row[3] for row in rows(lines)], [
            "Flint plain", "Flint spark; " + SHOTS["F8"],
            "Flint glow; the game: F9 for QuickSave; F9 for Screenshot, fixed in its code",
            "Flint2 wide; " + SHOTS["F10"]])
        self.assertEqual(lines[lines.index("Buttons with more than one use"):], [
            "Buttons with more than one use", "2 (F8): 2 uses", "3 (F9): 2 uses", "4 (F10): 2 uses",
            "Every button has a use.", "No key is on more than one button.",
            "Free on the numpad: " + ", ".join(NUMPAD),
            "Free function keys: F1, F2, F3, F4, F5, F6, F11, F12, F13, F14, F15", FIXED, LAST])
        self.put("Flint.json", {})
        self.put("Flint2.json", {})
        self.maps([device("Keyboard")], [device("Mouse")])
        self.assertEqual(self.listing(True)[-2:], [NOGAME, LAST])
        lines = self.layout_lines()
        self.assertEqual([row[3] for row in rows(lines)], ["nothing", SHOTS["F8"], SHOTS["F9"], SHOTS["F10"]])
        self.assertEqual(lines[lines.index("No button has more than one use."):][:3], [
            "No button has more than one use.", "Buttons without a use", "1 (F7)"])

    def test_empty_layout_and_optional_names(self) -> None:
        self.maps([device("Keyboard")], [device("Mouse")])
        for fields in ({}, {"keypad": None}, {"keypad": ""}, {"keypad": "   "}):
            with self.subTest(fields=fields):
                self.layout.write_bytes(json.dumps({**fields, "buttons": []}).encode("utf-8"))
                self.assertEqual(self.layout_lines(), [
                    "Layout: 0 buttons.", "Settings files: 0 in Mods. UserData holds no tld_hotkeys.json.",
                    "The layout holds no button.", "No button has more than one use.",
                    "Every button has a use.", "No key is on more than one button.",
                    "Free on the numpad: " + ", ".join(NUMPAD),
                    "Free function keys: " + ", ".join(k for k in FUNCTION_KEYS if k not in FIXED_KEYS),
                    FIXED, LAST])

    def test_layout_preserves_written_names_purposes_and_keys_with_or_without_a_bom(self) -> None:
        data = {"keypad": " My keypad ", "buttons": [
            {"button": " top ", "key": "LeftApple", "for": " lantern \u2605 "},
            {"button": "top", "key": "Mouse6"}, {"button": "Top", "key": "Tilde", "for": None}]}
        text = json.dumps(data, ensure_ascii=False)
        self.layout.write_bytes(text.encode("utf-8"))
        plain = self.layout_lines()
        self.layout.write_bytes(text.encode("utf-8-sig"))
        self.assertEqual(self.layout_lines(), plain)
        layout = mod_keys.read_layout(self.layout.read_bytes(), "my layout")
        self.assertTrue(is_dataclass(layout))
        self.assertIsInstance(layout, mod_keys.Layout)
        self.assertEqual(layout.keypad, " My keypad ")
        self.assertEqual(layout.buttons, [mod_keys.Button(" top ", "LeftApple", " lantern \u2605 "),
                                          mod_keys.Button("top", "Mouse6", ""),
                                          mod_keys.Button("Top", "Tilde", "")])
        self.assertTrue(is_dataclass(layout.buttons[0]))
        with self.assertRaises(FrozenInstanceError):
            layout.buttons[0].key = "A"

    def assert_layout_refusal(self, data: bytes, message: str) -> None:
        self.layout.write_bytes(data)
        self.assertEqual(self.call_layout(), (1, "", f"Refused: {message}\n"))
        with self.assertRaises(EditError) as caught:
            mod_keys.read_layout(data, str(self.layout))
        self.assertEqual(str(caught.exception), message)

    def test_layout_refuses_bad_encoding_json_and_top_level_fields_in_order(self) -> None:
        prefix = f"the layout {self.layout} "
        shape = ". A layout is an object with the fields keypad and buttons"
        with self.assertRaises(json.JSONDecodeError) as malformed:
            json.loads("{")
        cases = [
            (b"{\xff", prefix + "is not UTF-8. Save it as UTF-8"),
            (b"{", prefix + f"is not JSON: {malformed.exception}"),
            (b'{"extra":null,"keypad":NaN}', prefix + "is not JSON: NaN is not a JSON value"),
            (b"[]", prefix + "holds a list, not an object" + shape),
            (b'"keys"', prefix + "holds text, not an object" + shape),
            (b"-1.4", prefix + "holds a number, not an object" + shape),
            (b"false", prefix + "holds true or false, not an object" + shape),
            (b"null", prefix + "holds null, not an object" + shape),
            (b'{"keypad":0,"notes":0,"version":1}', prefix + "has the field notes, which a layout does not use"
             + shape),
            (b'{"keypad":42}', "keypad holds a number. Write the name of the keypad as text"),
            (b"{}", prefix + "has no field buttons" + shape),
            (b'{"buttons":{}}', "buttons holds an object. Write a list, with an object for each button"),
            (b'{"buttons":null}', "buttons holds null. Write a list, with an object for each button"),
        ]
        for data, message in cases:
            with self.subTest(data=data):
                self.assert_layout_refusal(data, message)

    def test_layout_refuses_the_first_problem_in_the_first_bad_button(self) -> None:
        good = {"button": "one", "key": "F5"}
        name_needed = 'buttons[1] needs a name: the field button, as text that is not empty, for example "1"'
        cases = [
            ("key", "buttons[1] holds text. Write an object for each button, with the fields button, "
             "key and for"),
            ({"key": False, "label": 1, "spare": 2}, "buttons[1] has the field label, which a button does not "
             "use. A button has the fields button, key and for"),
            ({}, name_needed), ({"button": 5}, name_needed), ({"button": ""}, name_needed),
            ({"button": " \t "}, name_needed),
            ({"button": "one"}, "button one is named twice. Give each button a name of its own"),
            ({"button": "two", "for": False}, "button two has no field key. Give it the key that it sends, "
             "for example F5"),
            ({"button": "two", "key": 286}, 'button two: key holds a number. Write the name of the key '
             'as text, for example "F5"'),
            ({"button": "two", "key": None}, 'button two: key holds null. Write the name of the key as text, '
             'for example "F5"'),
            ({"button": "two", "key": "None", "for": 0}, "button two: None is not a key. Leave a button that "
             "sends no key out of the layout"),
            ({"button": "two", "key": "JoystickButton3"}, "button two: JoystickButton3 is a button of a game "
             "pad. A keypad sends keys of the keyboard and buttons of the mouse"),
            ({"button": "two", "key": "Joystick8Button19"}, "button two: Joystick8Button19 is a button of a "
             "game pad. A keypad sends keys of the keyboard and buttons of the mouse"),
            ({"button": "two", "key": "f5", "for": []}, "button two: f5 is not the name of a key. Write the "
             "name as Unity spells it, for example F5, Keypad7 or Mouse3"),
            ({"button": "two", "key": "F5", "for": []}, "button two: for holds a list. Write as text what "
             "the button is for"),
        ]
        for invalid, message in cases:
            with self.subTest(invalid=invalid):
                self.assert_layout_refusal(json.dumps({"buttons": [good, invalid, None]}).encode(), message)

    def test_layout_accepts_every_keyboard_and_mouse_key_that_keys_accepts(self) -> None:
        keys = sorted(mod_keys.KEY_NAMES - mod_keys.PAD_KEYS)
        self.set_buttons(*keys)
        layout = mod_keys.read_layout(self.layout.read_bytes(), "my layout")
        self.assertEqual([b.key for b in layout.buttons], keys)

    def test_layout_requires_settings_and_reports_the_first_unreadable_file(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as stopped:
            mod_keys.main(["layout", str(self.layout), str(self.game)])
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn("--settings", err.getvalue())
        self.assertIn("required", err.getvalue())
        for path in (self.layout, self.userdata):
            with self.subTest(path=path.name):
                with self.assertRaises(OSError) as caught:
                    path.read_bytes()
                args = ["layout", str(path), str(self.root / "absent"), "--settings", str(self.root / "absent")]
                expected = f"Could not read {path}: {caught.exception}\n"
                self.assertEqual(command(mod_keys.main, args), (2, "", expected))

    def test_layout_then_game_then_settings_use_the_first_refusal(self) -> None:
        absent = self.root / "absent"
        self.layout.write_bytes(b"{}")
        label = str(self.root) + "/./keypad.json"
        self.assertEqual(command(mod_keys.main, ["layout", label, str(absent), "--settings", str(absent)]),
                         (1, "", f"Refused: the layout {label} has no field buttons. "
                          "A layout is an object with the fields keypad and buttons\n"))
        self.set_buttons("F5")
        for game in (absent, self.settings, self.userdata, self.mods):
            with self.subTest(game=game.name):
                expected = self.call("--settings", str(absent), game=game)
                self.assertEqual(expected[:2], (1, ""))
                self.assertEqual(self.call_layout(game, absent), expected)
        for path in (absent, self.userdata):
            with self.subTest(settings=path.name):
                expected = self.call("--settings", str(path))
                self.assertEqual(expected[:2], (2, ""))
                self.assertEqual(self.call_layout(settings_file=path), expected)
        for data in (b"broken", example.example_profile(),
                     encode_save(DecodedSave({KEYBOARD: [None], "m_Dict": {}})),
                     encode_save(DecodedSave({KEYBOARD: [], MOUSE: ["<Other/>"], "m_Dict": {}}))):
            self.settings.write_bytes(data)
            expected = self.call("--settings", str(self.settings))
            self.assertEqual(expected[:2], (1, ""))
            self.assertEqual(self.call_layout(), expected)

    def test_layout_opens_only_its_inputs_in_order_and_writes_nothing(self) -> None:
        self.set_buttons("F5")
        self.put("Dial10.json", {"key": "F5"})
        self.put("Dial2.json", {"key": "F6"})
        (self.mods / "Dial2.dll").write_bytes(b"leave these bytes alone")
        (self.mods / "Nested").mkdir()
        (self.mods / "Nested" / "hidden.json").write_bytes(b"{}")
        (self.userdata / "Other.json").write_bytes(b"{}")
        hotkeys = self.userdata / "tld_hotkeys.json"
        hotkeys.write_bytes(b'{"F1":[]}')
        before = contents(self.root)
        inputs = [self.layout, self.mods / "Dial2.json", self.mods / "Dial10.json", hotkeys, self.settings]
        read: List[Path] = []
        read_file = Path.read_bytes

        def read_bytes(path: Path) -> bytes:
            read.append(path)
            return read_file(path)

        opened = mock.Mock()
        with mock.patch.object(Path, "read_bytes", read_bytes), \
                mock.patch("io.open", wraps=io.open) as files, \
                mock.patch("builtins.open", wraps=open) as plain, mock.patch("os.open", wraps=os.open) as low:
            opened.attach_mock(files, "files")
            opened.attach_mock(plain, "plain")
            opened.attach_mock(low, "low")
            self.layout_lines()
        self.assertEqual(read, inputs)
        # Which of these three pathlib calls to open a file depends on the version of Python, and one
        # version calls none of them. So they only show that nothing but an input was opened.
        self.assertLessEqual({Path(call.args[0]) for call in opened.mock_calls}, set(inputs))
        self.assertEqual(contents(self.root), before)


if __name__ == "__main__":
    unittest.main()
