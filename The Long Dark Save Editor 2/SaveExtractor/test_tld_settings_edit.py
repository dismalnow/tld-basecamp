"""Prove settings edits against invented files and the game's field and key tables."""

from __future__ import annotations

import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple, Union
from unittest import mock

import tld_example_save as example
import tld_keys as keys
import tld_save_codec as codec
import tld_settings as settings
from test_tld_settings import KEYBOARD, MOUSE, NAME, QUALITY, button, device
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number
from tld_save_edit import differences


TOP = """
m_ShowTimeOfDaySlider switch
m_ShowFrametime switch
m_FrameDumperUnlocked switch
m_ConsoleUnlocked switch
m_MasterVolume decimal
m_SoundVolume decimal
m_MusicVolume decimal
m_VoiceVolume decimal
m_PanningRule Speakers Headphones
m_GraphicsMode Fullscreen Window Borderless
m_DisplayNumber whole
m_Resolution record
m_FieldOfView decimal
m_Brightness decimal
m_PaperWhite decimal
m_PeakBrightness decimal
m_DoneBrightnessAdjustment switch
m_QualityLevelSettingsSerialized document
m_VsyncCount whole
m_FramerateCap whole
m_StandaloneFramerateCapEnabled switch
m_StandaloneFramerateCap whole
m_Units Metric Imperial
m_AutosaveMinutes whole
m_WolfMeterEnabled switch
m_ShowStoryPlayerPosition switch
m_HudSize Small Regular Large
m_HudType Off Contextual AlwaysOn
m_SubtitlesState Off On ClosedCaptioning
m_Language text
m_InvertY switch
m_InvertX switch
m_LockMouseToScreen switch
m_EnableGamepad switch
m_MouseSensitivityPercentage decimal
m_ZoomSensitivityPercentage decimal
m_GamepadCameraSensitivityPercentage decimal
m_MouseSmoothing switch
m_RewiredKeyboardMap map
m_RewiredMouseMap map
m_DisableClickHold switch
m_ReduceCameraMotion switch
m_LargeSubtitles switch
m_AccessibleStruggle switch
m_AutoWalkEnabled switch
m_SwearFilterEnabled switch
m_MisophoniaFilterEnabled switch
m_SendUserReports switch
m_SendTelemetryData switch
m_SteamCloudToken token
m_LastValidUtcTicks kept
"""
CUSTOM = """
m_ShadowsEnabled switch
m_ShadowQuality Low Medium High Ultra ConsoleLow Console ConsolePro
m_ShadowResolution Low Medium High VeryHigh
m_PostFxQuality Low Medium High Ultra XboxOne PS4 Switch SwitchBoost
m_AntiAliasingQuality None FXAA SMAA TAA
m_MotionBlurQuality Off Low Medium High
m_FootprintsQuality Low Medium High Ultra XboxOne PS4 Switch SwitchBoost
m_SSAO Off Low Medium High Ultra
m_Anisotropy Off X2 X4 X8 X16
m_LodBiasQuality Low Medium High Ultra Fancy
m_TerrainLodQuality Low Medium High Ultra
m_AmbientEffectsEnabled switch
m_AdditionalShadowsStructuresEnabled switch
m_AdditionalShadowsTerrainEnabled switch
m_TerrainBlendingEnabled switch
m_MasterTextureLimit whole
m_TextureStreamingEnabled switch
m_TextureStreamingBudget whole
m_RockDrawDistance decimal
m_SceneDrawDistance decimal
m_ShadowDrawDistance decimal
m_TreeDrawDistance decimal
m_GroundDetailsDrawDistance decimal
m_GroundDetailsDensity decimal
"""
LEVELS = ("Low Medium High Ultra Fancy XboxOne PS4 Switch SwitchBoost Custom XboxOneX PS4Pro "
          "XboxSeries PS5 XboxSeriesS")
CONFIRMED = ("A C D E F G I J K M Q S T W X Y Z Alpha1 Alpha2 Alpha3 Alpha4 Space Tab Return Escape "
             "UpArrow DownArrow RightArrow LeftArrow F5 F6 LeftShift LeftControl LeftAlt").split()
TESTED = ("R", "LeftBracket", "Keypad5")
CUSTOM_PATH = QUALITY + " > m_QualityCustom"


def reference(text: str) -> Dict[str, Union[str, Tuple[str, ...]]]:
    rows = [line.split() for line in text.strip().splitlines()]
    return {name: words[0] if len(words) == 1 else tuple(words) for name, *words in rows}


def record(value: JsonValue) -> Dict[str, JsonValue]:
    if isinstance(value, NestedJson):
        value = value.value
    assert isinstance(value, dict)
    return value


def at(save: DecodedSave, path: str) -> Dict[str, JsonValue]:
    result = save.slot
    for name in path.split(" > ") if path else ():
        result = record(result[name])
    return result


class SettingsTables(unittest.TestCase):
    def test_complete_ordered_tables_and_words(self) -> None:
        import tld_options as tables
        self.assertEqual(list(tables.TOP_LEVEL.items()), list(reference(TOP).items()))
        self.assertEqual(list(tables.CUSTOM_QUALITY.items()), list(reference(CUSTOM).items()))
        self.assertEqual(list(tables.QUALITY.items()),
                         [("m_CurrentQuality", tuple(LEVELS.split())), ("m_QualityCustom", "record")])
        self.assertEqual(list(tables.RESOLUTION.items()), [("width", "whole"), ("height", "whole")])

    def test_each_invented_field_in_order_and_of_the_given_kind(self) -> None:
        import tld_options as tables
        slot = codec.decode_save(example.example_settings()).slot
        tail = {key: "whole" for key in ("m_Version", "m_Changelist", "m_Dict", "CompressedSizeBytes")}
        tail["m_Dict"] = "record"
        for fields, specs in ((slot, {**tables.TOP_LEVEL, **tail}),
                              (record(slot["m_Resolution"]), tables.RESOLUTION),
                              (record(slot[QUALITY]), tables.QUALITY),
                              (record(record(slot[QUALITY])["m_QualityCustom"]), tables.CUSTOM_QUALITY)):
            self.assertEqual(list(fields), [key for key in specs if key in fields])
            for name, value in fields.items():
                spec = specs[name]
                with self.subTest(field=name):
                    if isinstance(spec, tuple):
                        self.assertIn(value, spec)
                    elif spec in ("whole", "kept", "decimal"):
                        self.assertIsInstance(value, Number)
                        pattern = r"(?:0|[1-9][0-9]*)" + (r"\.[0-9]{1,2}" if spec == "decimal" else "")
                        self.assertIsNotNone(re.fullmatch(pattern, value.literal))
                    else:
                        kind = {"switch": bool, "text": str, "map": list,
                                "document": NestedJson, "record": dict}
                        self.assertIsInstance(value, kind[spec])

    def test_all_keyboard_numbers_and_the_confirmed_and_tested_keys(self) -> None:
        ordered = [chr(code) for code in range(65, 91)]
        ordered += [f"{prefix}{i}" for prefix in ("Alpha", "Keypad") for i in range(10)]
        ordered += ("KeypadPeriod KeypadDivide KeypadMultiply KeypadMinus KeypadPlus KeypadEnter KeypadEquals "
                    "Space Backspace Tab Clear Return Pause Escape Exclaim DoubleQuote Hash Dollar Ampersand "
                    "Quote LeftParen RightParen Asterisk Plus Comma Minus Period Slash Colon Semicolon Less "
                    "Equals Greater Question At LeftBracket Backslash RightBracket Caret Underscore BackQuote "
                    "Delete UpArrow DownArrow RightArrow LeftArrow Insert Home End PageUp PageDown").split()
        ordered += [f"F{i}" for i in range(1, 16)]
        ordered += ("Numlock CapsLock ScrollLock RightShift LeftShift RightControl LeftControl RightAlt "
                    "LeftAlt RightCommand LeftCommand LeftWindows RightWindows AltGr Help Print SysReq "
                    "Break Menu").split()
        self.assertEqual(len(ordered), 131)
        self.assertEqual(keys.ELEMENT_IDS, {name: i for i, name in enumerate(ordered, 1)})
        self.assertEqual(set(ordered), set(keys.KEY_CODES.values()) - {"None"})
        self.assertEqual(keys.CONFIRMED_KEYS, set(CONFIRMED))
        # The game took these three from an edit. It wrote none of them by itself, so they stand apart.
        self.assertEqual(keys.TESTED_KEYS, set(TESTED))
        self.assertLessEqual(keys.TESTED_KEYS, set(ordered))
        self.assertFalse(keys.TESTED_KEYS & keys.CONFIRMED_KEYS)

    def test_settings_file_name(self) -> None:
        for name in (NAME, "settings_survival.0", "settings_survival.000273"):
            self.assertIsNotNone(codec.SETTINGS_NAME.fullmatch(name))
        for name in ("settings_survival.", "settings_survivalx7", NAME + ".edited", "settings_survival.\u0663"):
            self.assertIsNone(codec.SETTINGS_NAME.fullmatch(name))


class SettingsEdits(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / NAME
        self.output = self.source.with_name("settings.edited")
        self.original = example.example_settings()
        self.source.write_bytes(self.original)

    def call(self, command: str, *args: str, path: Optional[Path] = None) -> Tuple[int, str]:
        console = io.StringIO()
        with contextlib.redirect_stdout(console), contextlib.redirect_stderr(console):
            try:
                code = settings.main([command, str(path or self.source), *args])
            except SystemExit as stop:
                code = int(stop.code)
        return code, console.getvalue()

    def edit(self, name: str, value: str, command: str = "set-option") -> str:
        flags = ("--option", "--to") if command == "set-option" else ("--action", "--key")
        original = self.source.read_bytes()
        code, out = self.call(command, flags[0], name, flags[1], value, "--out", str(self.output))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.source.read_bytes(), original)
        check = codec.verify_save(self.output.read_bytes())
        self.assertTrue(check.identical, check.detail)
        self.assertEqual(check.entries, 0)
        self.assertNotIn("Untested", out)
        self.assertLess(out.index("Checked:"), out.index("Written:"))
        return out

    def refused(self, command: str, args: Sequence[str], *words: str) -> None:
        before = {p: p.read_bytes() for p in self.source.parent.iterdir()}
        code, out = self.call(command, *args, "--out", str(self.output))
        self.assertEqual(code, 1, out)
        for word in ("Refused:", "Nothing was written.", *words):
            self.assertIn(word.casefold(), out.casefold())
        self.assertEqual({p: p.read_bytes() for p in self.source.parent.iterdir()}, before)

    def test_every_missing_option_line_of_the_invented_file(self) -> None:
        first = ("m_ShowTimeOfDaySlider m_ShowFrametime m_FrameDumperUnlocked m_ConsoleUnlocked "
                 "m_PanningRule m_DisplayNumber m_Brightness").split()
        custom = ("m_PostFxQuality m_AntiAliasingQuality m_MotionBlurQuality m_FootprintsQuality m_Anisotropy "
                  "m_LodBiasQuality m_TerrainLodQuality m_AmbientEffectsEnabled "
                  "m_AdditionalShadowsStructuresEnabled m_AdditionalShadowsTerrainEnabled "
                  "m_TerrainBlendingEnabled m_MasterTextureLimit m_TextureStreamingEnabled "
                  "m_SceneDrawDistance m_ShadowDrawDistance "
                  "m_TreeDrawDistance m_GroundDetailsDrawDistance").split()
        last = ("m_FramerateCap m_StandaloneFramerateCapEnabled m_AutosaveMinutes m_WolfMeterEnabled "
                "m_ShowStoryPlayerPosition m_HudType m_InvertY m_InvertX m_LockMouseToScreen m_EnableGamepad "
                "m_GamepadCameraSensitivityPercentage m_ReduceCameraMotion m_LargeSubtitles "
                "m_SwearFilterEnabled m_MisophoniaFilterEnabled m_SendUserReports m_SendTelemetryData").split()
        tail = ["Left out of this file", "The game seems to leave an option out while it holds its default."]
        for names, prefix, specs in ((first, "", TOP), (custom, CUSTOM_PATH + " > ", CUSTOM), (last, "", TOP)):
            for name in names:
                spec = reference(specs)[name]
                tail.append(f"{prefix}{name}: " + ("word" if isinstance(spec, tuple) else spec))
                if isinstance(spec, tuple):
                    tail.append("  " + ", ".join(spec))
        code, plain = self.call("options")
        self.assertEqual(code, 0)
        code, out = self.call("options", "--all")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines(), plain.splitlines()[:-1] + tail)

    def test_missing_records_are_named_once(self) -> None:
        for parent in ("m_Resolution", QUALITY, CUSTOM_PATH):
            save = codec.decode_save(self.original)
            prefix, _, name = parent.rpartition(" > ")
            del at(save, prefix)[name]
            self.source.write_bytes(codec.encode_save(save))
            code, out = self.call("options", "--all")
            self.assertEqual(code, 0, out)
            tail = out.split("Left out of this file\n")[1]
            self.assertEqual([line for line in tail.splitlines() if line.startswith(parent)],
                             [parent + ": missing record. An edit does not put a record in."])
            name = "height" if parent == "m_Resolution" else "m_ShadowQuality"
            self.refused("set-option", ("--option", name, "--to", "3"), parent, "record")

    def test_option_replacements_and_listing(self) -> None:
        for path, name, value, held in (
                ("m_MouseSmoothing", "m_mOUsesmoothing", "yes", True),
                ("m_AutoWalkEnabled", "m_AutoWalkEnabled", "no", False),
                ("m_Resolution > width", "M_RESOLUTION > WIDTH", "001792", Number("1792")),
                ("m_Resolution > height", "height", "01104", Number("1104")),
                ("m_FieldOfView", "m_FieldOfView", "82", Number("82.0")),
                ("m_FieldOfView", "m_FieldOfView", "007.50", Number("7.5")),
                (CUSTOM_PATH + " > m_RockDrawDistance", "m_RockDrawDistance", "3.1072", Number("3.1072")),
                ("m_FieldOfView", "m_FieldOfView", "0.150", Number("0.15")),
                (QUALITY + " > m_CurrentQuality", "m_CurrentQuality", "xBoXoneX", "XboxOneX"),
                (CUSTOM_PATH + " > m_SSAO", "m_SSAO", "ofF", "Off")):
            with self.subTest(path=path, value=value):
                before = codec.decode_save(self.original)
                prefix, _, field = path.rpartition(" > ")
                old = at(before, prefix)[field]
                out = self.edit(name, value)
                after = codec.decode_save(self.output.read_bytes())
                self.assertEqual(list(differences(before.slot, after.slot)),
                                 [(path, codec.render_json(old), codec.render_json(held))])
                self.assertEqual(at(after, prefix)[field], held)
                self.assertEqual("range" in out, isinstance(held, Number))
                shown = {True: "yes", False: "no"}.get(held, held.literal if isinstance(held, Number) else held)
                self.assertIn(f"{path}: {shown}", self.call("options", path=self.output)[1])
                self.output.unlink()

    def test_insertion_order_and_unchanged_siblings(self) -> None:
        for field, value, held, prefix, following in (
                ("m_HudType", "off", "Off", "", "m_SubtitlesState"),
                ("m_SendTelemetryData", "no", False, "", "m_LastValidUtcTicks"),
                ("m_SendTelemetryData", "yes", True, "", "m_Version"),
                ("m_SendTelemetryData", "yes", True, "", "m_Changelist"),
                ("m_SendTelemetryData", "yes", True, "", "m_Dict"),
                ("m_MasterTextureLimit", "0002", Number("2"), CUSTOM_PATH, "m_TextureStreamingBudget"),
                ("m_GroundDetailsDensity", "8", Number("8.0"), CUSTOM_PATH, ""),
                ("width", "1501", Number("1501"), "m_Resolution", "height"),
                ("m_CurrentQuality", "High", "High", QUALITY, "m_QualityCustom")):
            with self.subTest(field=field, following=following):
                before = codec.decode_save(self.original)
                fields = at(before, prefix)
                fields.pop(field, None)
                if field == "m_SendTelemetryData":
                    for name in ("m_LastValidUtcTicks", "m_Version", "m_Changelist"):
                        if name == following:
                            break
                        fields.pop(name)
                self.source.write_bytes(codec.encode_save(before))
                self.assertIn("put in", self.edit(field, value))
                after = codec.decode_save(self.output.read_bytes())
                joined = list(fields)
                joined.insert(joined.index(following) if following else len(joined), field)
                self.assertEqual(list(at(after, prefix)), joined)
                self.assertEqual(list(differences(before.slot, after.slot)),
                                 [(prefix, "fields " + ", ".join(fields), "fields " + ", ".join(joined))])
                self.assertEqual(at(after, prefix).pop(field), held)
                self.assertEqual(list(differences(before.slot, after.slot)), [])
                self.output.unlink()

    def test_older_word_and_unknown_field(self) -> None:
        save = codec.decode_save(self.original)
        save.slot.update(m_HudSize="Tall", m_OldDisplayMode="amber")
        self.source.write_bytes(codec.encode_save(save))
        self.assertIn("Tall -> Large", self.edit("m_HudSize", "LARGE"))
        self.assertIn("m_OldDisplayMode: amber", self.call("options", path=self.output)[1])
        self.output.unlink()
        self.refused("set-option", ("--option", "m_OldDisplayMode", "--to", "cyan"), "unknown", "mean")

    def test_values_and_names_refused(self) -> None:
        for name, value, words in (
                ("m_GraphicsMod", "Window", ("m_GraphicsMode",)),
                ("m_AutoWalkEnabled", "true", ("yes", "no")),
                ("m_VsyncCount", "2.0", ("whole",)), ("width", "+70", ("whole",)),
                ("m_Brightness", "-2", ("decimal",)), ("m_Brightness", "7e2", ("decimal",)),
                ("m_Brightness", "2.00324", ("four",)), ("m_Brightness", ".01", ("decimal",)),
                ("m_Units", "cubes", ("Metric", "Imperial")),
                ("m_PeakBrightness", "0713", ("nothing to change",)),
                ("m_Units", "imperial", ("nothing to change",)),
                (KEYBOARD, "hello", ("set-key",)), (MOUSE, "hello", ("set-key",)),
                ("m_Language", "French", ("text",)), ("m_SteamCloudToken", "hello", ("token",)),
                ("m_LastValidUtcTicks", "7", ("game keeps",)), ("m_Version", "7", ("game keeps",)),
                ("m_Changelist", "1", ("game keeps",)), ("m_Dict", "8", ("game keeps",)),
                ("CompressedSizeBytes", "5", ("game keeps",))):
            with self.subTest(name=name, value=value):
                self.refused("set-option", ("--option", name, "--to", value), *words)

    def test_ambiguous_last_name_requires_a_path(self) -> None:
        import tld_options
        with mock.patch.dict(tld_options.CUSTOM_QUALITY, {"width": "whole"}):
            self.refused("set-option", ("--option", "width", "--to", "732"),
                         "m_Resolution > width", CUSTOM_PATH + " > width")

    def test_wrong_stored_kind(self) -> None:
        for field, bad, new in (("m_MouseSmoothing", "off", "yes"), ("m_HudSize", Number("4"), "Small"),
                                ("m_VsyncCount", Number("2.7"), "6"), ("m_MasterVolume", True, "0.3")):
            save = codec.decode_save(self.original)
            save.slot[field] = bad
            self.source.write_bytes(codec.encode_save(save))
            self.refused("set-option", ("--option", field, "--to", new), "table", "this file")

    def test_token_is_hidden_by_every_command(self) -> None:
        secret = "invented-token-petal"
        save = codec.decode_save(self.original)
        save.slot["m_SteamCloudToken"] = secret
        self.source.write_bytes(codec.encode_save(save))
        for command, args in (("options", ()), ("options", ("--all",)), ("keys", ()), ("keys", ("--raw",)),
                              ("set-option", ("--option", "m_SteamCloudToken", "--to", "frog",
                                              "--out", str(self.output))),
                              ("set-key", ("--action", "Fire", "--key", "B", "--out", str(self.output)))):
            with self.subTest(command=command):
                _, out = self.call(command, *args)
                self.assertNotIn(secret, out)
                if command == "options":
                    self.assertIn("m_SteamCloudToken: (not shown: a token)", out)

    def test_both_edits_check_input_output_and_unread_documents(self) -> None:
        bad = codec.decode_save(self.original)
        bad.slot["older"] = [{"text": '{"part": 8}'}]
        for cmd, args in (("set-option", ("--option", "m_Brightness", "--to", "0.8")),
                          ("set-key", ("--action", "Journal", "--key", "S"))):
            for data, why in ((example.example_profile(), "profile"),
                              (example.example_saves()["sandbox1"], "save"),
                              (codec.encode_save(bad), "older[0] > text"), (b"broken file", "decode")):
                self.source.write_bytes(data)
                self.refused(cmd, args, why)
            self.source.write_bytes(self.original)
            self.output.write_bytes(b"keep this file")
            self.refused(cmd, args, "already exists")
            self.output.unlink()
            standard = self.output
            self.output = self.source.with_name("settings_survival.414")
            self.refused(cmd, args, "settings.edited")
            self.output = standard

    def test_both_edits_are_tested_in_the_game_and_a_waiting_kind_still_gets_its_line(self) -> None:
        # The game loaded settings that both commands had edited, so neither carries a warning. A kind
        # of edit that waits for the game gets its line after the checks and before the file.
        self.assertEqual(settings.NOT_TESTED_IN_GAME, frozenset())
        for command, args in (("set-option", ("--option", "m_HudType", "--to", "AlwaysOn")),
                              ("set-key", ("--action", "Journal", "--key", "Tab"))):
            with self.subTest(command=command):
                plain = self.edit(args[1], args[3], command).splitlines()
                self.output.unlink()
                with mock.patch.object(settings, "NOT_TESTED_IN_GAME", frozenset({command})):
                    code, out = self.call(command, *args, "--out", str(self.output))
                self.assertEqual(code, 0, out)
                self.output.unlink()
                warned = out.splitlines()
                at = warned.index(f"Untested: {command} is not tested in game.")
                self.assertTrue(warned[at - 1].startswith("Checked:"))
                self.assertTrue(warned[at + 1].startswith("Written:"))
                self.assertEqual(warned[:at] + warned[at + 1:], plain)

    def test_key_pair_and_text_preservation(self) -> None:
        before = codec.decode_save(self.original)
        # Keep a comment resembling a binding, non-ASCII text, spacing, and two bindings on the old key.
        text = before.slot[KEYBOARD][0].replace("<name></name>", "<name>caf\u00e9</name>")
        text = text.replace("<keyboardKeyCode>101<", "<keyboardKeyCode>  101 \n<", 1)
        text = text.replace("<actionId>6</actionId>", "<!-- <keyboardKeyCode>101</keyboardKeyCode> -->"
                            "<actionId>6</actionId>", 1)
        before.slot[KEYBOARD] = [text]
        self.source.write_bytes(codec.encode_save(before))
        # Only a key that the game has neither written by itself nor taken from an edit gets the note.
        for key, code, element, note in (("tAb", "9", "56", False), ("F12", "293", "109", True),
                                         ("r", "114", "18", False), ("leftBRACKET", "91", "82", False),
                                         ("KeyPad5", "261", "42", False)):
            name = keys.KEY_CODES[int(code)]
            with self.subTest(key=key):
                out = self.edit("iNteRact", key, "set-key")
                self.assertEqual("unconfirmed" in out.lower(), note)
                if name == "Tab":
                    self.assertIn("Inventory", out)
                    self.assertIn("normal", out)
                after = codec.decode_save(self.output.read_bytes())
                expected = text.replace("<elementIdentifierId>5<", f"<elementIdentifierId>{element}<", 1)
                expected = expected.replace(">  101 \n<", f">  {code} \n<", 1)
                self.assertEqual(after.slot[KEYBOARD], [expected])
                found = list(differences(before.slot, after.slot))
                self.assertEqual([row[0] for row in found], [KEYBOARD + "[0]"])
                listing = self.call("keys", path=self.output)[1]
                self.assertRegex(listing, rf"Interact\s+\| 6\s+\| {name}\s+\| Left Mouse Button")
                self.output.unlink()

    def test_the_action_that_v2_61_added_moves_by_its_name_and_t_is_confirmed(self) -> None:
        added = codec.decode_save(self.original)
        # The game binds the new action to T: one more binding at the end of the map, shaped like the others.
        quick_save = re.search(r"<ActionElementMap>(?:(?!</ActionElementMap>).)*?<actionId>93</actionId>.*?"
                               r"</ActionElementMap>", added.slot[KEYBOARD][0], flags=re.S).group(0)
        train = quick_save.replace("<actionId>93<", "<actionId>108<")
        train = train.replace("<elementIdentifierId>102<", "<elementIdentifierId>20<")
        train = train.replace("<keyboardKeyCode>286<", "<keyboardKeyCode>116<")
        added.slot[KEYBOARD] = [added.slot[KEYBOARD][0].replace("</buttonMaps>", train + "</buttonMaps>")]
        self.source.write_bytes(codec.encode_save(added))
        out = self.edit("trainstatus", "F12", "set-key")
        self.assertIn("unconfirmed", out.lower())
        self.assertRegex(self.call("keys", path=self.output)[1], r"TrainStatus\s+\| 108\s+\| F12\s+\|")
        self.source.write_bytes(self.output.read_bytes())
        self.output.unlink()
        out = self.edit("TrainStatus", "t", "set-key")
        self.assertNotIn("unconfirmed", out.lower())
        after = codec.decode_save(self.output.read_bytes())
        self.assertEqual(after.slot[KEYBOARD], added.slot[KEYBOARD])

    def test_key_names_and_binding_refusals(self) -> None:
        for action, key, words in (("Jornal", "S", ("Journal",)), ("Journal", "Escap", ("Escape",)),
                                   ("Journal", "None", ("None",)), ("Journal", "j", ("nothing to change",)),
                                   ("Fire", "B", ("binding", "mouse")), ("Cooking", "B", ("binding", "there"))):
            self.refused("set-key", ("--action", action, "--key", key), *words)
        row = button("83", "10", "106", modifierKey1="0", modifierKey2="0", modifierKey3="0")
        for maps, why in (([], "exactly one"), ([device("Keyboard"), device("Keyboard")], "exactly one"),
                          (["<broken>"], "XML"), ([device("Mouse", row)], "KeyboardMap"),
                          ([device("Keyboard", row * 2)], "more than one"),
                          ([device("Keyboard", row.replace(">1</elementType>", ">0</elementType>"))],
                           "elementType"),
                          ([device("Keyboard", row.replace(">106<", ">a<"))], "keyboardKeyCode"),
                          ([device("Keyboard", row.replace(">10<", ">b<"))], "elementIdentifierId")):
            save = codec.decode_save(self.original)
            save.slot[KEYBOARD] = maps
            self.source.write_bytes(codec.encode_save(save))
            self.refused("set-key", ("--action", "Journal", "--key", "F"), why)
        for field in ("modifierKey1", "modifierKey2", "modifierKey3"):
            for malformed in (row.replace(f">0</{field}>", f">4</{field}>"),
                              row.replace(f"<{field}>0</{field}>", "")):
                save.slot[KEYBOARD] = [device("Keyboard", malformed)]
                self.source.write_bytes(codec.encode_save(save))
                self.refused("set-key", ("--action", "Journal", "--key", "F"), "modifier")

    def test_proof_catches_another_change_before_writing(self) -> None:
        encode = codec.encode_save
        for cmd, args, damage in (
                ("set-option", ("--option", "width", "--to", "1500"), "sibling"),
                ("set-option", ("--option", "m_HudType", "--to", "Contextual"), "sibling"),
                ("set-option", ("--option", "m_HudType", "--to", "Contextual"), "order"),
                ("set-option", ("--option", "m_HudType", "--to", "Contextual"), "value"),
                ("set-key", ("--action", "Journal", "--key", "S"), "sibling"),
                ("set-key", ("--action", "Journal", "--key", "S"), "another binding"),
                ("set-key", ("--action", "Journal", "--key", "S"), "XML spacing"),
                ("set-key", ("--action", "Journal", "--key", "S"), "wrong pair")):
            def damaged(save: DecodedSave) -> bytes:
                # Change only the edited file. verify_save also calls the encoder on the original.
                data = encode(save)
                if data == self.original:
                    return data
                slot = codec.decode_save(data).slot
                if damage == "sibling":
                    slot["m_MasterVolume"] = Number("0.37")
                elif damage == "order":
                    slot["m_HudType"] = slot.pop("m_HudType")
                elif damage == "value":
                    slot["m_HudType"] = "Off"
                else:
                    xml = slot[KEYBOARD][0]
                    if damage == "XML spacing":
                        xml = xml.replace("<buttonMaps>", "<buttonMaps>\n")
                    elif damage == "another binding":
                        xml = xml.replace(">23</elementIdentifierId>", ">2</elementIdentifierId>", 1)
                        xml = xml.replace(">119</keyboardKeyCode>", ">98</keyboardKeyCode>", 1)
                    else:
                        xml = xml.replace(">19</elementIdentifierId>", ">20</elementIdentifierId>")
                    slot[KEYBOARD] = [xml]
                return encode(DecodedSave(slot))

            with self.subTest(cmd=cmd, damage=damage), mock.patch.object(codec, "encode_save", damaged):
                self.refused(cmd, args, "safety check")


if __name__ == "__main__":
    unittest.main()
