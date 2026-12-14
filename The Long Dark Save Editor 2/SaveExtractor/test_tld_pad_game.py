"""Check the pad tables and command with invented input data and a stand-in for UnityPy."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Callable, Dict, Iterator, Optional, Tuple
from unittest import mock

import tld_game_names as game
import tld_pad as pad
import tld_pad_data as data
import tld_pad_game as reader
from test_tld_game_names import FakeFile, FakeObject, FakeUnityPy, make_game
from tld_keys import ACTIONS

DIAL_GUID: str = "00000000-0000-4000-8000-000000000071"
TILT_GUID: str = "00000000-0000-4000-8000-000000000072"
SPARE_GUID: str = "00000000-0000-4000-8000-000000000073"
BUNDLE: str = "spindle.bundle"
GAME_DIR: str = os.environ.get(game.ENV_GAME_DIR, "").strip()


def element(number: int, name: str, kind: int) -> reader.Tree:
    return {"_id": number, "_name": name, "_elementType": kind}


def pair(template: int, own: int, split: bool = False) -> reader.Tree:
    return {"templateId": template, "joystickId": own, "splitAxis": split}


def pad_map(guid: str, *bindings: Tuple[int, object]) -> reader.Tree:
    return {"hardwareGuidString": guid,
            "actionElementMaps": [{"_actionId": action, "_elementIdentifierId": control}
                                  for action, control in bindings]}


def pad_trees() -> Tuple[reader.Tree, Dict[str, reader.Tree], Dict[str, reader.Tree]]:
    """A standard template, two named pads it fits and a spare. The first named pad has its own map too."""
    user = {"actions": [{"_id": 51, "_name": "Fold Map"}, {"_id": 28, "_name": "Tilt Rim"},
                        {"_id": 51, "_name": "Fold Again"}],
            "joystickMaps": [pad_map(reader.GAMEPAD_GUID, (28, 24), (51, 71)),
                             pad_map(DIAL_GUID, (51, 405))]}
    standard = {
        "templateGuid": reader.GAMEPAD_GUID, "controllerName": "Ring board",
        "elementIdentifiers": [element(71, "Rim", 0), element(92, "Whole ring", 2), element(24, "Latch", 1),
                               element(55, "Slide", 0), element(88, "Tap", 1)],
        "joysticks": [
            {"name": "Spare dial", "joystickGuid": SPARE_GUID, "elementIdentifierMappings": []},
            {"name": data.GAMEPAD_NAMES["xbox360"][0], "joystickGuid": TILT_GUID,
             "elementIdentifierMappings": [pair(71, 803)]},
            {"name": data.GAMEPAD_NAMES["xbox"][0], "joystickGuid": DIAL_GUID,
             "elementIdentifierMappings": [pair(24, 405), pair(92, 406), pair(55, 999), pair(88, 407, True),
                                           pair(71, 403)]},
        ],
    }
    hardware = {
        reader.GAMEPAD_GUID: {"controllerGuid": reader.GAMEPAD_GUID, "controllerName": "Other board",
                              "elementIdentifiers": [element(709, "Other rim", 0)]},
        DIAL_GUID: {"controllerGuid": DIAL_GUID, "controllerName": "Brass plate",
                    "elementIdentifiers": [element(403, "Outer rim", 0), element(405, "Lever", 1),
                                           element(406, "Ring edge", 0), element(407, "Top", 1)]},
        TILT_GUID: {"controllerGuid": TILT_GUID, "controllerName": "Tilt plate",
                    "elementIdentifiers": [element(803, "Tilt", 0)]},
        SPARE_GUID: {"controllerGuid": SPARE_GUID, "controllerName": "Spare plate"},
    }
    return user, {reader.GAMEPAD_GUID: standard}, hardware


class TablesFromTests(unittest.TestCase):
    def test_actions_keep_both_names_in_order_with_blanks_changed_to_underscores(self) -> None:
        tables = reader.tables_from(*pad_trees())
        self.assertEqual(tables.actions, {51: ["Fold_Map", "Fold_Again"], 28: ["Tilt_Rim"]})

    def test_map_keys_template_precedence_and_control_and_binding_order(self) -> None:
        tables = reader.tables_from(*pad_trees())
        self.assertEqual(tables.titles, {"gamepad": "Ring board", DIAL_GUID: "Brass plate"})
        self.assertEqual(tables.controls["gamepad"], ((71, "Rim"), (24, "Latch"), (55, "Slide"), (88, "Tap")))
        self.assertEqual(tables.controls[DIAL_GUID], (
            (403, "Outer rim"), (405, "Lever"), (406, "Ring edge"), (407, "Top")))
        self.assertEqual(tables.bindings, {"gamepad": ((24, 28), (71, 51)), DIAL_GUID: ((405, 51),)})
        self.assertEqual(tables.notes, [])

    def test_a_known_hardware_guid_uses_its_map_key_without_a_matching_template(self) -> None:
        number = "cd9718bf-a87a-44bc-8716-60a0def28a9f"
        hardware = {number: {"controllerName": "Side wheel", "elementIdentifiers": [element(93, "Spur", 1)]}}
        tables = reader.tables_from({"joystickMaps": [pad_map(number)]}, {}, hardware)
        self.assertEqual(tables.titles, {"dualshock4": "Side wheel"})
        self.assertEqual(tables.controls, {"dualshock4": ((93, "Spur"),)})

    def test_missing_pad_gives_a_note_and_no_map(self) -> None:
        user, templates, hardware = pad_trees()
        absent = "00000000-0000-4000-8000-000000000074"
        user["joystickMaps"].append(pad_map(absent))
        tables = reader.tables_from(user, templates, hardware)
        self.assertEqual(tables.notes, [
            f"A map is for the pad {absent}, and the game's data holds no pad with that number."])
        for column in (tables.titles, tables.controls, tables.bindings):
            self.assertNotIn(absent, column)

    def test_binding_with_unknown_action_or_nonnumeric_control_is_counted_and_left_out(self) -> None:
        user, templates, hardware = pad_trees()
        user["joystickMaps"][0] = pad_map(reader.GAMEPAD_GUID, (28, 24), (950, 71), (51, "Latch"), (51, 71))
        tables = reader.tables_from(user, templates, hardware)
        self.assertEqual(tables.bindings["gamepad"], ((24, 28), (71, 51)))
        self.assertEqual(tables.notes, ["gamepad: entries of the map that name no known action or no control: "
                                        "2. They are left out, as in the tables."])

    def test_named_pads_match_by_title_and_use_only_mapped_unsplit_axes_and_buttons(self) -> None:
        tables = reader.tables_from(*pad_trees())
        self.assertEqual(tables.names, {
            "xbox": (data.GAMEPAD_NAMES["xbox"][0], {71: "Outer rim", 24: "Lever"}),
            "xbox360": (data.GAMEPAD_NAMES["xbox360"][0], {71: "Tilt"}),
        })
        self.assertEqual(tables.pads_on_gamepad, 3)

    def test_named_pad_absent_from_template_gives_a_note(self) -> None:
        user, templates, hardware = pad_trees()
        standard = templates[reader.GAMEPAD_GUID]
        missing = data.GAMEPAD_NAMES["xbox360"][0]
        standard["joysticks"] = [item for item in standard["joysticks"] if item["name"] != missing]
        tables = reader.tables_from(user, templates, hardware)
        self.assertEqual(set(tables.names), {"xbox"})
        self.assertEqual(tables.pads_on_gamepad, 2)
        self.assertEqual(tables.notes, [
            f"{missing} is not among the pads that the game's data fits to the standard gamepad."])

    def test_missing_standard_template_gives_no_names_and_a_note(self) -> None:
        tables = reader.tables_from({}, {}, {})
        self.assertEqual(tables.names, {})
        self.assertEqual(tables.pads_on_gamepad, 0)
        self.assertEqual(tables.notes,
                         ["The game's data holds no pad with the number of the standard gamepad."])


def pointer(path_id: int, file_id: int = 0) -> reader.Tree:
    return {"m_FileID": file_id, "m_PathID": path_id}


def game_object(file: FakeFile, path_id: int, name: str, *parts: reader.Tree) -> FakeObject:
    components = [{"component": part} for part in parts]
    return FakeObject("GameObject", path_id, file, name, {"m_Component": components})


class ReadGameTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.unity = FakeUnityPy({})

    def read(self, folder: Path) -> reader.PadTables:
        with mock.patch.object(game, "load_unitypy", return_value=self.unity):
            return reader.read_game(folder)

    def test_manager_selection_and_local_pointers_reproduce_the_tables_from_the_trees(self) -> None:
        user, templates, hardware = pad_trees()
        folder = make_game(self.root, {"Assets/Spare.prefab": ["spare.bundle"],
                                       reader.MANAGER_ASSET: [BUNDLE, "art.bundle"]}, strings=False)
        file, other = FakeFile("CAB-dial"), FakeFile("CAB-spare")
        objects = [
            FakeObject("GameObject", 60, file, broken=True),
            game_object(file, 61, "Spare", pointer(62)),
            game_object(file, 63, reader.MANAGER_NAME + "_PS4", pointer(62)),
            FakeObject("MonoBehaviour", 62, file,
                       tree={"_userData": {"actions": [{"_id": 904, "_name": "Spin"}]}}),
            game_object(file, 64, reader.MANAGER_NAME, pointer(65), pointer(66), pointer(67)),
            FakeObject("MonoBehaviour", 65, file, tree={"m_Name": "Hanger"}),
            FakeObject("MonoBehaviour", 66, file, broken=True),
            FakeObject("MonoBehaviour", 67, file,
                       tree={"_userData": user, "_controllerDataFiles": pointer(68)}),
            FakeObject("MonoBehaviour", 68, file, tree={
                "joystickTemplates": [pointer(70)],
                "hardwareJoystickMaps": [pointer(n) for n in range(80, 80 + len(hardware))],
            }),
            FakeObject("MonoBehaviour", 70, file, tree=templates[reader.GAMEPAD_GUID]),
            # Path numbers can repeat in different serialized files of the same bundle.
            FakeObject("MonoBehaviour", 67, other, tree={"_userData": {}}),
        ]
        for number, tree in enumerate(hardware.values(), 80):
            objects.append(FakeObject("MonoBehaviour", number, file, tree=tree))
        self.unity.bundles[BUNDLE] = objects
        with mock.patch.object(self.unity, "load", wraps=self.unity.load) as load:
            self.assertEqual(self.read(folder), reader.tables_from(user, templates, hardware))
        load.assert_called_once_with(str(folder / game.BASE_BUNDLES / BUNDLE))

    def test_pointer_to_another_file_does_not_find_a_component_with_the_same_path_number(self) -> None:
        folder = make_game(self.root, {reader.MANAGER_ASSET: [BUNDLE]}, strings=False)
        file, other = FakeFile("CAB-dial"), FakeFile("CAB-other")
        self.unity.bundles[BUNDLE] = [
            game_object(file, 81, reader.MANAGER_NAME, pointer(82, 1)),
            FakeObject("MonoBehaviour", 82, file, tree={"_userData": {}}),
            FakeObject("MonoBehaviour", 82, other, tree={"_userData": {}}),
        ]
        with self.assertRaises(game.GameFilesError) as caught:
            self.read(folder)
        self.assertIn(f"{BUNDLE} holds no input manager with pad maps", str(caught.exception))

    def test_catalog_that_cannot_be_read_names_its_path(self) -> None:
        with self.assertRaises(game.GameFilesError) as caught:
            self.read(self.root)
        self.assertIn(f"{self.root / game.BASE_CATALOG} could not be read", str(caught.exception))
        self.assertEqual(self.unity.loaded, [])

    def test_catalog_with_invalid_utf8_names_the_unreadable_file(self) -> None:
        folder = make_game(self.root, {reader.MANAGER_ASSET: [BUNDLE]}, strings=False)
        catalog = folder / game.BASE_CATALOG
        catalog.write_bytes(b"\xff")
        with self.assertRaises(game.GameFilesError) as caught:
            self.read(folder)
        self.assertIn(f"{catalog} could not be read", str(caught.exception))
        self.assertEqual(self.unity.loaded, [])

    def test_catalog_without_manager_names_the_missing_asset(self) -> None:
        folder = make_game(self.root, {"Assets/Spare.prefab": ["spare.bundle"]}, strings=False)
        with self.assertRaises(game.GameFilesError) as caught:
            self.read(folder)
        self.assertIn(f"{game.BASE_CATALOG.name} names no bundle for {reader.MANAGER_ASSET}",
                      str(caught.exception))
        self.assertEqual(self.unity.loaded, [])

    def test_bundle_that_cannot_be_opened_names_the_file_and_reason(self) -> None:
        folder = make_game(self.root, {reader.MANAGER_ASSET: [BUNDLE]}, strings=False)
        with self.assertRaises(game.GameFilesError) as caught:
            self.read(folder)
        self.assertIn(f"{BUNDLE} could not be opened as a Unity bundle: not a Unity bundle",
                      str(caught.exception))

    def test_bundle_without_the_manager_names_the_bundle(self) -> None:
        folder = make_game(self.root, {reader.MANAGER_ASSET: [BUNDLE]}, strings=False)
        self.unity.bundles[BUNDLE] = [game_object(FakeFile("CAB-spare"), 61, "Spare")]
        with self.assertRaises(game.GameFilesError) as caught:
            self.read(folder)
        self.assertIn(f"{BUNDLE} holds no input manager with pad maps", str(caught.exception))

    def test_missing_unitypy_names_the_package_and_how_to_install_it(self) -> None:
        folder = make_game(self.root, {reader.MANAGER_ASSET: [BUNDLE]}, strings=False)
        with mock.patch.dict(sys.modules, {"UnityPy": None}), self.assertRaises(game.GameFilesError) as caught:
            reader.read_game(folder)
        self.assertIn("not installed", str(caught.exception))
        self.assertIn(game.INSTALL_HINT, str(caught.exception))


def copy_tables() -> reader.PadTables:
    """A game-side copy of the reference maps, labels and action names."""
    return reader.PadTables(
        titles=data.PAD_TITLES.copy(), controls=data.PAD_CONTROLS.copy(), bindings=data.PAD_BINDINGS.copy(),
        names={key: (title, labels.copy()) for key, (title, labels) in data.GAMEPAD_NAMES.items()},
        actions={number: [name] for number, name in ACTIONS.items()},
    )


@contextlib.contextmanager
def invented_tables() -> Iterator[reader.PadTables]:
    with mock.patch.multiple(data, PAD_TITLES={"gamepad": "Pocket board"},
                             PAD_CONTROLS={"gamepad": ((74, "Rim"), (32, "Catch"))},
                             PAD_BINDINGS={"gamepad": ((32, 81), (74, 65))},
                             GAMEPAD_NAMES={"pocket": ("Pocket dial", {74: "Edge", 32: "Lever"})}), \
            mock.patch.dict(ACTIONS, {65: "Turn", 81: "Latch"}, clear=True):
        yield copy_tables()


class ShippedTablesTests(unittest.TestCase):
    def test_copy_of_the_shipped_tables_and_actions_has_no_differences(self) -> None:
        self.assertEqual(reader.compare(copy_tables()), [])

    @unittest.skipUnless(GAME_DIR, f"set {game.ENV_GAME_DIR} to the installed game's folder")
    @unittest.skipUnless(importlib.util.find_spec("UnityPy") is not None, "needs the UnityPy package")
    def test_installed_game_of_the_recorded_version_matches_the_tables(self) -> None:
        folder = Path(GAME_DIR)
        tables = reader.read_game(folder)
        version = game.game_version(folder)
        if not version.startswith(data.PAD_VERSION):
            self.skipTest(f"the pad tables were read from {data.PAD_VERSION}. "
                          f"The installed game version is {version or 'not stated'}.")
        self.assertEqual(reader.compare(tables), [])


class CompareTests(unittest.TestCase):
    def setUp(self) -> None:
        changes = contextlib.ExitStack()
        self.addCleanup(changes.close)
        self.tables = changes.enter_context(invented_tables())

    def test_map_only_in_game(self) -> None:
        self.tables.titles["extra"] = "Spare dial"
        self.tables.controls["extra"] = ()
        self.tables.bindings["extra"] = ()
        self.assertEqual(reader.compare(self.tables),
                         ["extra: the game has a map for this pad (Spare dial), and the tables have none"])

    def test_map_only_in_tables(self) -> None:
        self.tables.titles.clear()
        self.tables.controls.clear()
        self.tables.bindings.clear()
        self.assertEqual(reader.compare(self.tables),
                         ["gamepad: the tables have a map for this pad, and the game has none"])

    def test_different_pad_title(self) -> None:
        self.tables.titles["gamepad"] = "Wide board"
        self.assertEqual(reader.compare(self.tables),
                         ["gamepad: the game calls the pad 'Wide board', and the table says 'Pocket board'"])

    def test_control_only_in_game(self) -> None:
        self.tables.controls["gamepad"] += ((930, "Rail"),)
        self.assertEqual(reader.compare(self.tables),
                         ["gamepad: control 930 -> Rail is in the game and not in the table"])

    def test_control_only_in_table(self) -> None:
        self.tables.controls["gamepad"] = ((74, "Rim"),)
        self.assertEqual(reader.compare(self.tables),
                         ["gamepad: control 32 -> Catch is in the table and not in the game"])

    def test_same_controls_in_another_order(self) -> None:
        self.tables.controls["gamepad"] = tuple(reversed(self.tables.controls["gamepad"]))
        self.assertEqual(reader.compare(self.tables),
                         ["gamepad: the game lists the same controls in another order"])

    def test_binding_only_in_game(self) -> None:
        self.tables.bindings["gamepad"] += ((32, 65),)
        self.assertEqual(reader.compare(self.tables),
                         ["gamepad: binding 32 -> 65 is in the game and not in the table"])

    def test_binding_only_in_table(self) -> None:
        self.tables.bindings["gamepad"] = ((74, 65),)
        self.assertEqual(reader.compare(self.tables),
                         ["gamepad: binding 32 -> 81 is in the table and not in the game"])

    def test_same_bindings_in_another_order(self) -> None:
        self.tables.bindings["gamepad"] = tuple(reversed(self.tables.bindings["gamepad"]))
        self.assertEqual(reader.compare(self.tables),
                         ["gamepad: the game lists the same bindings in another order"])

    def test_changed_control_name_on_a_named_pad(self) -> None:
        self.tables.names["pocket"][1][32] = "Hook"
        self.assertEqual(reader.compare(self.tables), [
            "pocket (Pocket dial): name 32 -> Hook is in the game and not in the table",
            "pocket (Pocket dial): name 32 -> Lever is in the table and not in the game",
        ])

    def test_no_names_for_a_named_pad(self) -> None:
        self.tables.names.clear()
        self.assertEqual(reader.compare(self.tables),
                         ["pocket: the game's data gives no names for Pocket dial"])

    def test_action_only_in_game(self) -> None:
        self.tables.actions[901] = ["Tip", "Lean"]
        self.assertEqual(reader.compare(self.tables),
                         ["Action 901 (Tip, Lean) is in the game and not in ACTIONS of tld_keys.py"])

    def test_action_only_in_actions(self) -> None:
        del self.tables.actions[65]
        self.assertEqual(reader.compare(self.tables),
                         ["Action 65 (Turn) is in ACTIONS of tld_keys.py and not in the game"])

    def test_action_has_another_name(self) -> None:
        self.tables.actions[65] = ["Roll"]
        self.assertEqual(reader.compare(self.tables),
                         ["Action 65 is Roll in the game and Turn in ACTIONS of tld_keys.py"])

    def test_any_matching_name_of_a_repeated_action_passes(self) -> None:
        self.tables.actions[65] = ["Roll", "Turn"]
        self.assertEqual(reader.compare(self.tables), [])


def capture(run: Callable[[], int]) -> Tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = run()
    return code, out.getvalue(), err.getvalue()


def check(tables: reader.PadTables, version: Optional[str]) -> Tuple[int, str, str]:
    with tempfile.TemporaryDirectory() as folder:
        root = make_game(Path(folder), {}, version=version, strings=False)
        with mock.patch.object(reader, "read_game", return_value=tables) as read:
            result = capture(lambda: reader.command_check(root))
        read.assert_called_once_with(root)
        return result


class UnreadPartsTests(unittest.TestCase):
    def test_a_pointer_that_found_nothing_and_a_control_without_a_name_do_not_stop_the_reading(self) -> None:
        tables = reader.tables_from({}, {reader.GAMEPAD_GUID: {}}, {"": {}})
        self.assertEqual(tables.names, {})
        self.assertEqual(tables.gaps, len(data.GAMEPAD_NAMES))
        hardware = {DIAL_GUID: {"elementIdentifiers": [{"_id": 7, "_elementType": 0}]}}
        tables = reader.tables_from({"joystickMaps": [pad_map(DIAL_GUID)]}, {}, hardware)
        self.assertEqual(tables.controls, {DIAL_GUID: ((7, ""),)})

    def test_the_note_on_entries_left_out_covers_both_reasons_and_is_no_gap(self) -> None:
        user, templates, hardware = pad_trees()
        user["joystickMaps"][0] = pad_map(reader.GAMEPAD_GUID, (28, 24), (51, "Latch"))
        tables = reader.tables_from(user, templates, hardware)
        self.assertEqual(tables.notes, ["gamepad: entries of the map that name no known action or no control: "
                                        "1. They are left out, as in the tables."])
        self.assertEqual(tables.gaps, 0)

    def test_a_pad_of_the_template_without_a_record_of_its_own_is_a_gap_with_its_own_note(self) -> None:
        title = data.GAMEPAD_NAMES["xbox"][0]
        template = {"joysticks": [{"name": title, "joystickGuid": DIAL_GUID}]}
        tables = reader.tables_from({}, {reader.GAMEPAD_GUID: template}, {})
        self.assertIn(f"The game's data fits {title} to the standard gamepad and holds no record of the pad "
                      "itself.", tables.notes)
        self.assertNotIn("xbox", tables.names)
        self.assertEqual(tables.gaps, len(data.GAMEPAD_NAMES))

    def test_two_pads_with_one_name_both_count_and_the_first_gives_the_names(self) -> None:
        user, templates, hardware = pad_trees()
        title = data.GAMEPAD_NAMES["xbox"][0]
        templates[reader.GAMEPAD_GUID]["joysticks"].append(
            {"name": title, "joystickGuid": TILT_GUID, "elementIdentifierMappings": [pair(71, 803)]})
        tables = reader.tables_from(user, templates, hardware)
        self.assertEqual(tables.pads_on_gamepad, 4)
        self.assertEqual(tables.names["xbox"], (title, {24: "Lever", 71: "Outer rim"}))

    def test_a_second_map_for_a_pad_is_a_gap_and_the_first_map_stays(self) -> None:
        user, templates, hardware = pad_trees()
        user["joystickMaps"].append(pad_map(DIAL_GUID))
        tables = reader.tables_from(user, templates, hardware)
        self.assertEqual(tables.bindings[DIAL_GUID], ((405, 51),))
        self.assertEqual(tables.notes, [f"{DIAL_GUID}: the game's data holds more than one map for this pad. "
                                        "Only the first one is read."])
        self.assertEqual(tables.gaps, 1)

    def test_a_pair_that_one_side_holds_more_often_is_no_change_of_order(self) -> None:
        with invented_tables() as tables:
            tables.bindings["gamepad"] = ((32, 81), (74, 65), (32, 81))
            self.assertEqual(reader.compare(tables), [
                "gamepad: binding 32 -> 81 is there twice in the game and once in the table"])

    def test_a_gap_keeps_the_check_from_confirming_the_tables(self) -> None:
        with invented_tables() as tables:
            tables.notes, tables.gaps = ["A map is for the pad p, and the game's data holds no pad with that "
                                         "number."], 1
            code, out, err = check(tables, data.PAD_VERSION)
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(out.splitlines()[-1],
                         "What was read is as in the tables, but 1 part of the game's data could not be read: "
                         "see the notes above. The tables are not confirmed.")

    def test_a_component_with_empty_data_does_not_hide_the_manager(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            folder = make_game(Path(temp), {reader.MANAGER_ASSET: [BUNDLE]}, strings=False)
            file = FakeFile("CAB-dial")
            unity = FakeUnityPy({BUNDLE: [
                game_object(file, 64, reader.MANAGER_NAME, pointer(65), pointer(67)),
                FakeObject("MonoBehaviour", 65, file, tree={"_userData": {}}),
                FakeObject("MonoBehaviour", 67, file, tree={
                    "_userData": {"actions": [{"_id": 7, "_name": "Tilt"}], "joystickMaps": []}}),
            ]})
            with mock.patch.object(game, "load_unitypy", return_value=unity):
                self.assertEqual(reader.read_game(folder).actions, {7: ["Tilt"]})


class CommandTests(unittest.TestCase):
    def test_matching_version_with_suffix_prints_counts_notes_and_success(self) -> None:
        with invented_tables() as tables:
            tables.pads_on_gamepad = 3
            tables.notes = ["First note.", "Second note."]
            code, out, err = check(tables, data.PAD_VERSION + " S\r\n")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(), [
            f"Game version: {data.PAD_VERSION} S.",
            "Maps for a pad in the game: 1. Pads that it fits to the standard gamepad: 3. Actions: 2.",
            "First note.", "Second note.",
            "The game's maps for a pad are the ones in tld_pad_data.py, and its actions are the ones in "
            "tld_keys.py.",
        ])

    def test_other_version_and_missing_version_file_both_explain_the_expected_differences(self) -> None:
        with invented_tables() as tables:
            for version, shown in (("9.91 8765", "9.91 8765"), (None, "not stated")):
                with self.subTest(version=version):
                    code, out, err = check(tables, version)
                    self.assertEqual((code, err), (0, ""))
                    self.assertEqual(out.splitlines()[:2], [
                        f"Game version: {shown}.",
                        f"The tables in tld_pad_data.py were read from game version {data.PAD_VERSION}, "
                        "so differences below are to be expected.",
                    ])

    def test_each_difference_is_indented_after_the_notes_and_the_count_ends_the_listing(self) -> None:
        with invented_tables() as tables:
            tables.titles["gamepad"] = "Wide board"
            tables.actions[65] = ["Roll"]
            tables.notes = ["One note."]
            code, out, err = check(tables, data.PAD_VERSION)
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(out.splitlines(), [
            f"Game version: {data.PAD_VERSION}.",
            "Maps for a pad in the game: 1. Pads that it fits to the standard gamepad: 0. Actions: 2.",
            "One note.",
            "  gamepad: the game calls the pad 'Wide board', and the table says 'Pocket board'",
            "  Action 65 is Roll in the game and Turn in ACTIONS of tld_keys.py",
            "2 differences from the tables in tld_pad_data.py and tld_keys.py.",
        ])

    def test_main_check_sends_the_reason_to_stderr_and_returns_two(self) -> None:
        with mock.patch.object(reader, "read_game", side_effect=game.GameFilesError("missing input bundle")):
            self.assertEqual(capture(lambda: reader.main_check(Path("invented-game"))),
                             (2, "", "Stopped: missing input bundle\n"))

    def test_main_check_without_a_folder_explains_both_ways_to_name_it(self) -> None:
        reason = ("Stopped: Say where the game is installed: --game-dir FOLDER, or set TLD_GAME_DIR. "
                  "It is the folder that holds tld.exe.\n")
        with mock.patch.dict(os.environ):
            os.environ.pop(game.ENV_GAME_DIR, None)
            self.assertEqual(capture(lambda: reader.main_check(None)), (2, "", reason))

    def test_pad_check_passes_the_folder_or_none_and_returns_the_status(self) -> None:
        folder = Path("invented game")
        for arguments, expected in ((["check", "--game-dir", str(folder)], folder), (["check"], None)):
            with self.subTest(arguments=arguments):
                with mock.patch.object(reader, "main_check", return_value=7) as run:
                    self.assertEqual(capture(lambda: pad.main(arguments)), (7, "", ""))
                run.assert_called_once_with(expected)

    def test_layout_still_lists_the_controls_without_reading_game_files(self) -> None:
        with invented_tables(), mock.patch.object(reader, "read_game") as read:
            code, out, err = capture(lambda: pad.main(["layout", "gamepad"]))
        read.assert_not_called()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(), [
            f"The game's own layout for a pad, game v{data.PAD_VERSION.split()[0]}.",
            "Pad: a standard gamepad, with the names of the game's input library.",
            "Control | Actions", "Rim     | Turn", "Catch   | Latch",
            "Every control has an action.", "Every known action has a control on this pad.",
            "A settings file holds no map for a pad. This is what a pad does when it reaches the game "
            "without a layout of Steam.",
        ])


if __name__ == "__main__":
    unittest.main()
