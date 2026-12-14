"""Read survival settings and device maps from invented files."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Sequence, Tuple
from xml.etree import ElementTree as ET

import tld_example_save as example
import tld_save_codec as codec
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number

KEYBOARD = "m_RewiredKeyboardMap"
MOUSE = "m_RewiredMouseMap"
QUALITY = "m_QualityLevelSettingsSerialized"
NAME = "settings_survival.189457"
NS = "http://guavaman.com/rewired"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
KEY_GUID = "a1728f04-26c1-4d98-8b23-41d70e526c9a"
MOUSE_GUID = "c43a917e-5806-46d2-b7f9-8c2451a037be"
FIELD_NAMES = (
    "actionCategoryId", "actionId", "elementType", "elementIdentifierId", "axisRange", "invert",
    "axisContribution", "keyboardKeyCode", "modifierKey1", "modifierKey2", "modifierKey3", "enabled",
)
# Action, device element, key code. The order is the order of the bindings in each invented XML document.
KEY_ROWS = ((52, 23, 119), (54, 19, 115), (55, 1, 97), (56, 4, 100), (6, 5, 101), (12, 5, 101),
            (7, 117, 304), (9, 119, 306), (16, 56, 9), (83, 10, 106), (10, 18, 114), (78, 18, 114),
            (17, 60, 27), (93, 102, 286))
BUTTON_ROWS = ((6, 3, 0), (45, 3, 0))
AXIS_ROWS = ((2, 0, 0), (3, 1, 0), (97, 2, 0))
BOUND = (
    ("Crouch", "9", "LeftControl", ""), ("Down", "54", "S", ""), ("Fire", "45", "", "Left Mouse Button"),
    ("Interact", "6", "E", "Left Mouse Button"), ("Inventory", "16", "Tab", ""), ("Journal", "83", "J", ""),
    ("Left", "55", "A", ""), ("Mouse_Horizontal", "2", "", "Mouse Horizontal"),
    ("Mouse_Vertical", "3", "", "Mouse Vertical"), ("PauseMenu", "17", "Escape", ""),
    ("PickUp", "12", "E", ""), ("QuickSave", "93", "F5", ""), ("Reload", "10", "R", ""),
    ("Rename", "78", "R", ""), ("Right", "56", "D", ""), ("Scroll", "97", "", "Mouse Wheel"),
    ("Sprint", "7", "LeftShift", ""), ("Up", "52", "W", ""),
)
SHARED = ["On more than one action", "This is normal. The game uses these actions in different situations.",
          "E: Interact, PickUp", "R: Reload, Rename", "Left Mouse Button: Fire, Interact"]
UNBOUND = "80 known actions have no binding."
BY_KEY = (("A", "Left"), ("D", "Right"), ("E", "Interact, PickUp"), ("Escape", "PauseMenu"),
          ("F5", "QuickSave"), ("J", "Journal"), ("LeftControl", "Crouch"), ("LeftShift", "Sprint"),
          ("R", "Reload, Rename"), ("S", "Down"), ("Tab", "Inventory"), ("W", "Up"),
          ("Mouse Horizontal", "Mouse_Horizontal"), ("Mouse Vertical", "Mouse_Vertical"),
          ("Mouse Wheel", "Scroll"), ("Left Mouse Button", "Fire, Interact"))
OPTIONS = (
    "m_MasterVolume: 0.83", "m_SoundVolume: 0.67", "m_MusicVolume: 0.24", "m_VoiceVolume: 0.91",
    "m_GraphicsMode: Window", "m_Resolution > width: 1600", "m_Resolution > height: 900",
    "m_FieldOfView: 77.5", "m_PaperWhite: 169.25", "m_PeakBrightness: 713.0",
    "m_DoneBrightnessAdjustment: yes", QUALITY + " > m_CurrentQuality: Custom",
    QUALITY + " > m_QualityCustom > m_ShadowsEnabled: yes",
    QUALITY + " > m_QualityCustom > m_ShadowQuality: High",
    QUALITY + " > m_QualityCustom > m_ShadowResolution: Medium",
    QUALITY + " > m_QualityCustom > m_SSAO: Low",
    QUALITY + " > m_QualityCustom > m_TextureStreamingBudget: 1536",
    QUALITY + " > m_QualityCustom > m_RockDrawDistance: 1.35",
    QUALITY + " > m_QualityCustom > m_GroundDetailsDensity: 62.5",
    "m_VsyncCount: 1", "m_StandaloneFramerateCap: 87", "m_Units: Imperial", "m_HudSize: Regular",
    "m_SubtitlesState: On", "m_Language: English", "m_MouseSensitivityPercentage: 0.46",
    "m_ZoomSensitivityPercentage: 0.27", "m_MouseSmoothing: no", "m_DisableClickHold: yes",
    "m_AccessibleStruggle: yes", "m_AutoWalkEnabled: yes",
)


def table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> List[str]:
    all_rows = [header, *rows]
    widths = [max(map(len, column)) for column in zip(*all_rows)]
    return [" | ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip() for row in all_rows]


def button(action: str = "6", element: str = "5", key: str = "101", **others: str) -> str:
    fields = {"actionId": action, "elementType": "1", "elementIdentifierId": element,
              "keyboardKeyCode": key, **others}
    return "<ActionElementMap>" + "".join(f"<{k}>{v}</{k}>" for k, v in fields.items()) + "</ActionElementMap>"


def device(kind: str, buttons: str = "", axes: str = "", enabled: str = "true") -> str:
    return (f"<{kind}Map><enabled>{enabled}</enabled><buttonMaps>{buttons}</buttonMaps>"
            f"<axisMaps>{axes}</axisMaps></{kind}Map>")


class TableTests(unittest.TestCase):
    def test_reference_numbers_names_and_gaps(self) -> None:
        import tld_keys as keys
        for mapping, count, samples in (
                (keys.ACTIONS, 98, {0: "Move_Horizontal", 27: "Menu_Primary_MoveVertical",
                                    69: "ResetAllTimeStats", 97: "Scroll", 107: "SafehouseCustomize",
                                    108: "TrainStatus"}),
                (keys.KEY_CODES, 132, {0: "None", 34: "DoubleQuote", 97: "A", 102: "F",
                                       271: "KeypadEnter", 291: "F10", 319: "Menu"})):
            self.assertEqual(len(mapping), count)
            self.assertEqual(len(set(mapping)), count)
            self.assertEqual(len(set(mapping.values())), count)
            for number, name in samples.items():
                self.assertEqual(mapping[number], name)
        self.assertNotIn(28, keys.ACTIONS)
        self.assertNotIn(37, keys.KEY_CODES)
        self.assertEqual(list(keys.MOUSE_ELEMENTS.values()),
                         ["Mouse Horizontal", "Mouse Vertical", "Mouse Wheel", "Left Mouse Button",
                          "Right Mouse Button", "Mouse Button 3", "Mouse Button 4", "Mouse Button 5"])
        self.assertEqual(keys.MODIFIERS, {0: "None", 1: "Control", 2: "Alt", 3: "Shift", 4: "Command"})


class SettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name, NAME)

    def example(self) -> DecodedSave:
        data = example.example_settings()
        self.file.write_bytes(data)
        return codec.decode_save(data)

    def put(self, slot: Dict[str, JsonValue]) -> None:
        self.file.write_bytes(codec.encode_save(DecodedSave(slot)))

    def call(self, command: str, *args: str) -> Tuple[int, str, str]:
        import tld_settings
        before = {p.name: p.read_bytes() for p in self.file.parent.iterdir()}
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = tld_settings.main([command, str(self.file), *args])
            except SystemExit as stop:
                code = int(stop.code)
        self.assertEqual({p.name: p.read_bytes() for p in self.file.parent.iterdir()}, before)
        return code, out.getvalue(), err.getvalue()

    def lines(self, command: str, *args: str) -> List[str]:
        code, out, err = self.call(command, *args)
        self.assertEqual((code, err), (0, ""), err)
        return out.splitlines()

    def test_example_file_shape_order_and_exact_rebuild(self) -> None:
        save = self.example()
        self.assertEqual(self.file.read_bytes(), example.example_settings())
        self.assertTrue(codec.verify_save(self.file.read_bytes()).identical)
        self.assertEqual(save.entries, {})
        names = ("m_MasterVolume m_SoundVolume m_MusicVolume m_VoiceVolume m_GraphicsMode m_Resolution "
                 "m_FieldOfView m_PaperWhite m_PeakBrightness m_DoneBrightnessAdjustment "
                 "m_QualityLevelSettingsSerialized m_VsyncCount m_StandaloneFramerateCap m_Units m_HudSize "
                 "m_SubtitlesState m_Language m_MouseSensitivityPercentage m_ZoomSensitivityPercentage "
                 "m_MouseSmoothing m_RewiredKeyboardMap m_RewiredMouseMap m_DisableClickHold "
                 "m_AccessibleStruggle m_AutoWalkEnabled m_LastValidUtcTicks m_Version m_Changelist "
                 "m_Dict CompressedSizeBytes")
        self.assertEqual(list(save.slot), names.split())
        for field, kind, guid, total in ((KEYBOARD, "Keyboard", KEY_GUID, 14), (MOUSE, "Mouse", MOUSE_GUID, 5)):
            maps = save.slot[field]
            assert isinstance(maps, list) and len(maps) == 1 and isinstance(maps[0], str)
            xml = maps[0]
            opening = (f'<?xml version="1.0" encoding="utf-16"?><{kind}Map dataVersion="2" xmlns:xsi="{XSI}" '
                       f'xsi:schemaLocation="{NS} http://guavaman.com/schemas/rewired/1.1/{kind}Map.xsd" '
                       f'xmlns="{NS}">')
            self.assertTrue(xml.startswith(opening))
            self.assertTrue(xml.isascii())
            self.assertNotRegex(xml, r">\s+<")
            root = ET.fromstring(xml)
            self.assertEqual(root.findtext(f"{{{NS}}}hardwareGuid"), guid)
            records = root.findall(f".//{{{NS}}}ActionElementMap")
            self.assertEqual(len(records), total)
            self.assertEqual(len({r.findtext(f"{{{NS}}}actionId") for r in records}), total)
            for row in records:
                self.assertEqual(tuple(child.tag.split("}")[-1] for child in row), FIELD_NAMES)

    def test_example_options_line_for_line(self) -> None:
        self.example()
        self.assertEqual(self.lines("options"), [
            f"Settings: {NAME}, {self.file.stat().st_size:,} bytes",
            "Time: 2031-07-19 14:37 UTC  Build: 189471",
            "Options", *OPTIONS, "Keyboard: 14 bindings", "Mouse: 5 bindings",
            "Use the keys command to list the bindings.", "Kept by the game",
            "m_LastValidUtcTicks: 640778350461845367", "m_Version: 12", "m_Changelist: 189471",
            "m_Dict: (empty record)", "CompressedSizeBytes: 2103", "31 option values listed.",
            "41 editable options left out. Use --all to list them."])

    def test_example_actions_line_for_line(self) -> None:
        self.example()
        self.assertEqual(self.lines("keys"), table(("Action", "ID", "Keyboard", "Mouse"), BOUND) + SHARED
                         + [UNBOUND + " Use --all to list them."])

    def test_example_all_actions_line_for_line(self) -> None:
        from tld_keys import ACTIONS
        self.example()
        bound = {row[0]: row for row in BOUND}
        actions = sorted(ACTIONS.items(), key=lambda pair: pair[1].lower())
        rows = [bound.get(name, (name, str(i), "", "")) for i, name in actions]
        expected = table(("Action", "ID", "Keyboard", "Mouse"), rows) + SHARED + [UNBOUND]
        self.assertEqual(self.lines("keys", "--all"), expected)

    def test_example_by_key_line_for_line(self) -> None:
        self.example()
        self.assertEqual(self.lines("keys", "--by-key"), table(("Key or mouse element", "Actions"), BY_KEY))

    def test_example_raw_line_for_line(self) -> None:
        save = self.example()
        expected: List[str] = []
        devices = (("Keyboard", KEY_GUID, KEY_ROWS), ("Mouse", MOUSE_GUID, BUTTON_ROWS + AXIS_ROWS))
        for kind, guid, rows in devices:
            schema = f"http://guavaman.com/schemas/rewired/1.1/{kind}Map.xsd"
            expected.append(f"{kind} map 1 ({kind}Map): xmlns:xsi={XSI}  xmlns={NS}  "
                            f"dataVersion=2  xsi:schemaLocation={NS} "
                            f"{schema}  sourceMapId=4  categoryId=0  layoutId=1  name=  hardwareGuid={guid}  "
                            "enabled=true")
            for position, (action, element, key) in enumerate(rows, 1):
                axis = kind == "Mouse" and position > len(BUTTON_ROWS)
                values = (0, action, int(not axis), element, 0, "false", 0, key, 0, 0, 0, "true")
                words = "  ".join(f"{k}={v}" for k, v in zip(FIELD_NAMES, values))
                expected.append(f"  {'axisMaps' if axis else 'buttonMaps'} {position}: {words}")
        self.assertEqual(self.lines("keys", "--raw"), expected)
        maps = save.slot[KEYBOARD]
        assert isinstance(maps, list) and isinstance(maps[0], str)
        end = "</ActionElementMap>"
        maps[0] = maps[0].replace(end, "<extraField>lavender</extraField>" + end, 1)
        self.put(save.slot)
        expected[1] += "  extraField=lavender"
        self.assertEqual(self.lines("keys", "--raw"), expected)
        self.assertEqual(self.lines("keys"), table(("Action", "ID", "Keyboard", "Mouse"), BOUND) + SHARED
                         + [UNBOUND + " Use --all to list them."])

    def test_file_kinds_and_codec_reason(self) -> None:
        unknown = codec.encode_save(DecodedSave({"m_Dict": {}, "unfamiliar": "example"}))
        story = codec.lzf_compress(br'{"m_Dict":{},"example":"a\/b"}')
        for data, words in ((codec.encode_save(DecodedSave({"m_Dict": {"global": {}}, KEYBOARD: []})),
                             ("save with entries", "tld_save_edit.py")),
                            (example.example_profile(), ("survival profile", "tld_profile.py")),
                            (unknown, ("empty entry table", "settings_survival.",
                                       r"%LOCALAPPDATA%\Hinterland\TheLongDarkNoSync\Survival")),
                            (story, ("cannot be written back identically", "story game"))):
            self.file.write_bytes(data)
            for command in ("options", "keys"):
                with self.subTest(kind=words[0], command=command):
                    code, out, err = self.call(command)
                    self.assertEqual((code, out), (1, ""))
                    self.assertTrue(err.startswith("Refused: "))
                    for word in words:
                        self.assertIn(word, err)

    def test_read_error_matches_the_profile_command(self) -> None:
        from tld_profile import main as profile_main
        # Both commands should report the same disk error for the missing path.
        profile_err = io.StringIO()
        with contextlib.redirect_stderr(profile_err):
            expected = profile_main(["feats", str(self.file)])
        for command in ("options", "keys"):
            self.assertEqual(self.call(command), (expected, "", profile_err.getvalue()))
        self.assertEqual(expected, 2)

    def test_options_from_older_builds_and_new_value_shapes(self) -> None:
        save = self.example()
        for key in ("m_GraphicsMode", "m_VsyncCount", "m_StandaloneFramerateCap", "m_MouseSmoothing"):
            del save.slot[key]
        save.slot.update({
            "m_PanningRule": "Narrow", "m_ReduceCameraMotion": False, "m_Brightness": Number("0.60"),
            "extra": ["", None, False, Number("6.070E-03")], "empty": [], "object": {},
            "mixed": [NestedJson({"levels": [Number("1.2300"), True]}), [["tail"]], None],
            "inside": NestedJson({"next": NestedJson({"last": ""})}),
            "layers": [{"shade": True}, {"shade": False}],
        })
        self.put(save.slot)
        lines = self.lines("options")
        start = lines.index("m_PanningRule: Narrow")
        self.assertEqual(lines[start:start + 12], [
            "m_PanningRule: Narrow", "m_ReduceCameraMotion: no", "m_Brightness: 0.60",
            "extra: (empty text), (null), no, 6.070E-03", "empty: (empty list)", "object: (empty record)",
            "mixed[0] > levels: 1.2300, yes", "mixed[1][0]: tail", "mixed[2]: (null)",
            "inside > next > last: (empty text)", "layers[0] > shade: yes", "layers[1] > shade: no"])
        self.assertFalse(any(line.startswith("m_VsyncCount:") for line in lines))
        self.assertEqual(lines[-2], "39 option values listed.")

    def test_missing_invalid_and_out_of_range_time_or_build(self) -> None:
        for value, time in ((None, "missing m_LastValidUtcTicks"), (Number("1.0"), "not a whole number"),
                            (Number("-11"), "outside the date range"),
                            (Number("9000000000000000000"), "outside the date range"),
                            (Number("9"), "0001-01-01 00:00 UTC")):
            with self.subTest(time=time, value=value):
                slot: Dict[str, JsonValue] = {"m_Dict": {}, KEYBOARD: []}
                if value is not None:
                    slot["m_LastValidUtcTicks"] = value
                    slot["m_Changelist"] = "not a number"
                self.put(slot)
                lines = self.lines("options")
                self.assertIn(time, lines[1])
                self.assertIn("missing m_Changelist" if value is None else "m_Changelist is not a whole number",
                              lines[1])
                self.assertEqual(lines[-2], "0 option values listed.")

    def test_the_action_that_v2_61_added_is_listed_by_its_name(self) -> None:
        self.put({"m_Dict": {}, KEYBOARD: [device("Keyboard", button("108", "20", "116"))],
                  MOUSE: [device("Mouse")]})
        expected = table(("Action", "ID", "Keyboard", "Mouse"), (("TrainStatus", "108", "T", ""),))
        self.assertEqual(self.lines("keys")[:len(expected)], expected)

    def test_unknown_names_modifiers_marks_and_numeric_sort(self) -> None:
        keys = "".join((button("52", key="291"), button("52", key="283"),
                        button("832", key="991"), button("209", key="999"),
                        button("54", key="107", modifierKey1="1", enabled="false", invert="true",
                               axisContribution="1"),
                        button("55", key="107", modifierKey1="2", modifierKey2="3", modifierKey3="4"),
                        button("56", key="107", modifierKey1="7", axisRange="1")))
        axes = "".join((button("2", "1", "0", elementType="0", axisRange="1", invert="true"),
                        button("3", "0", "0", elementType="0", axisRange="2", axisContribution="1")))
        mouse = device("Mouse", button("6", "12", "0") + button("45", "3", "0", axisRange="1"), axes)
        self.put({"m_Dict": {}, KEYBOARD: [device("Keyboard", keys)], MOUSE: [mouse]})
        rows = (("Down", "54", "Control+K (off) (inverted) (negative)", ""),
                ("Fire", "45", "", "Left Mouse Button"),
                ("Interact", "6", "", "mouse element 12"), ("Left", "55", "Alt+Shift+Command+K", ""),
                ("Mouse_Horizontal", "2", "", "Mouse Vertical (inverted) (positive half)"),
                ("Mouse_Vertical", "3", "", "Mouse Horizontal (negative) (negative half)"),
                ("Right", "56", "modifier 7+K", ""), ("Up", "52", "F10, F2", ""),
                ("action 209", "209", "key code 999", ""), ("action 832", "832", "key code 991", ""))
        expected = table(("Action", "ID", "Keyboard", "Mouse"), rows)
        self.assertEqual(self.lines("keys")[:-1], expected)
        by_key = self.lines("keys", "--by-key")
        labels = [line.split("|")[0].strip() for line in by_key[1:]]
        self.assertLess(labels.index("F2"), labels.index("F10"))
        self.assertLess(labels.index("key code 991"), labels.index("key code 999"))
        self.assertLess(labels.index("key code 999"), labels.index("Mouse Horizontal"))
        self.assertEqual(labels[-4:],
                         ["Mouse Horizontal", "Mouse Vertical", "Left Mouse Button", "mouse element 12"])
        self.assertTrue(any(line.endswith("Down (off) (inverted) (negative)") for line in by_key))
        self.assertTrue(any(line.endswith("Mouse_Horizontal (inverted) (positive half)") for line in by_key))

    def test_multiple_maps_missing_mouse_disabled_and_unread_bindings(self) -> None:
        missing_id = button(key="x").replace("<actionId>6</actionId>", "")
        first = device("Keyboard", button("52", key="119") + missing_id)
        second = device("Keyboard", button("52", key="273", extraField="preserved"), enabled="false")
        self.put({"m_Dict": {}, KEYBOARD: [first, second]})
        lines = self.lines("keys")
        self.assertIn("Keyboard list holds 2 maps.", lines)
        self.assertIn("Keyboard map 2 is disabled.", lines)
        self.assertIn("This file holds no mouse map.", lines)
        self.assertTrue(any("W, UpArrow" in line for line in lines))
        self.assertIn("Not read", lines)
        self.assertIn("Keyboard map 1, binding 2: actionId and keyboardKeyCode must be whole numbers.", lines)
        self.assertNotIn("On more than one action", lines)
        raw = self.lines("keys", "--raw")
        self.assertTrue(any("keyboardKeyCode=x" in line for line in raw))
        self.assertTrue(any(line.endswith("extraField=preserved") for line in raw))
        self.put({"m_Dict": {}, KEYBOARD: [], MOUSE: [device("Mouse", axes=button("3", "bad", "0"))]})
        lines = self.lines("keys", "--by-key")
        self.assertIn("Keyboard list holds 0 maps.", lines)
        self.assertIn("Mouse map 1, binding 1: elementIdentifierId must be a whole number.", lines)

    def test_bad_maps_refuse_keys_but_options_still_lists_other_content(self) -> None:
        for bad, why in (("text", "list of text"), ([None], "list of text"),
                         (["<KeyboardMap>"], "no element found"), (["<OtherMap/>"], "OtherMap"),
                         (["<!DOCTYPE KeyboardMap><KeyboardMap/>"], "DOCTYPE declaration"),
                         (["<!DOCTYPE KeyboardMap SYSTEM 'example.dtd'><KeyboardMap/>"],
                          "DOCTYPE declaration"),
                         # An entity declared inside a document type is the case that a parser may expand.
                         (["<!DOCTYPE KeyboardMap [<!ENTITY example 'text'>]><KeyboardMap>&example;"
                           "</KeyboardMap>"], "DOCTYPE declaration"),
                         (["<!ENTITY example 'text'><KeyboardMap/>"], "ENTITY declaration")):
            for field in (KEYBOARD, MOUSE):
                with self.subTest(field=field, why=why):
                    slot: Dict[str, JsonValue] = {
                        "m_Dict": {}, KEYBOARD: [device("Keyboard", button())],
                        MOUSE: [device("Mouse", button("45", "3", "0"))], "keep": "shown",
                    }
                    slot[field] = bad
                    self.put(slot)
                    for args in ((), ("--raw",), ("--by-key",), ("--all",)):
                        code, out, err = self.call("keys", *args)
                        self.assertEqual((code, out), (1, ""))
                        self.assertIn(why, err)
                    lines = self.lines("options")
                    self.assertIn("keep: shown", lines)
                    self.assertTrue(any(why in line for line in lines))
                    self.assertIn(("Mouse" if field == KEYBOARD else "Keyboard") + ": 1 binding", lines)
                    self.assertEqual(lines[-2], "1 option value listed.")

    def test_options_counts_readable_siblings_and_keys_refuses_a_broken_map_before_output(self) -> None:
        good = device("Keyboard", button())
        self.put({"m_Dict": {}, KEYBOARD: [good, "<bad/>", good]})
        lines = self.lines("options")
        self.assertTrue(any("Keyboard: 2 bindings" in line for line in lines))
        self.assertTrue(any("Keyboard map 2" in line and "bad" in line for line in lines))
        code, out, err = self.call("keys")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Keyboard map 2", err)

    def test_views_exclude_each_other(self) -> None:
        self.put({"m_Dict": {}, KEYBOARD: []})
        for first, second in (("--all", "--by-key"), ("--all", "--raw"), ("--by-key", "--raw")):
            with self.subTest(first=first, second=second):
                code, out, err = self.call("keys", first, second)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("not allowed", err)


if __name__ == "__main__":
    unittest.main()
