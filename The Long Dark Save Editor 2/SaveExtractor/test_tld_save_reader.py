r"""Tests for tld_save_reader.py: where it writes its CSV, its region labels, how it decompresses,
the weight, liters and calories it reads, and the item names it shows.

Run from this folder:
    python -m unittest -v

The tests build their own small save in a temporary folder and give the reader a temporary
home folder, so nothing is written to your real one. One more test reads each real save and
writes its CSV to the temporary home folder. It is skipped unless TLD_SAVE_DIR names their
folder:
    $env:TLD_SAVE_DIR = "$env:LOCALAPPDATA\Hinterland\TheLongDark\Survival"
    python -m unittest -v
"""

from __future__ import annotations

import base64
import contextlib
import csv
import io
import json
import os
import tempfile
import unittest
from collections import Counter
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Sequence, Tuple
from unittest import mock

import tld_save_codec as codec
import tld_save_reader as reader
import tld_units as units
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number


def small_save(matches: str = "23") -> bytes:
    """A save with one stack of matches in the player's inventory."""
    gear: Dict[str, JsonValue] = {
        "m_NormalizedCondition": Number("1.0"),
        "m_StackableItemSerialized": NestedJson({"m_UnitsProxy": Number(matches)}),
    }
    inventory: Dict[str, JsonValue] = {
        "m_SerializedItems": [{"m_PrefabName": "GEAR_WoodMatches", "m_SerializedGear": NestedJson(gear)}]}
    slot: Dict[str, JsonValue] = {
        "m_InternalName": "sandbox15",
        "m_Dict": {
            "boot": {"m_SceneName": "LakeRegion"},
            "global": {"m_Inventory_Serialized": NestedJson(inventory)},
        },
    }
    return codec.encode_save(DecodedSave(slot))


def town_save() -> bytes:
    """A save with matches in the inventory, on the ground in Mountain Town, and in its post office."""
    def scene_with_matches(x: str, y: str, z: str) -> Dict[str, JsonValue]:
        gear: Dict[str, JsonValue] = {
            "m_Position": [Number(x), Number(y), Number(z)],
            "m_NormalizedCondition": Number("1.0"),
        }
        items: Dict[str, JsonValue] = {
            "m_SerializedItems": [{"m_PrefabName": "GEAR_WoodMatches", "m_SearializedGear": NestedJson(gear)}]}
        return {"m_GearManagerSerialized": NestedJson(items)}

    slot = codec.decode_save(small_save()).slot
    entries = slot["m_Dict"]
    assert isinstance(entries, dict)
    entries["MountainTownRegion"] = scene_with_matches("444", "10", "716")
    entries["PostOfficeA"] = scene_with_matches("1", "2", "3")
    return codec.encode_save(DecodedSave(slot))


# One of each kind of item that stores a weight, a liquid amount or calories:
# (prefab, the fields the save holds for it, unit_weight_kg, liters, calories).
# The game writes weights and volumes as whole numbers of billionths of a kilogram or a liter.
SUPPLIES: List[Tuple[str, Dict[str, JsonValue], Optional[float], Optional[float], Optional[float]]] = [
    ("GEAR_Stick", {"m_WeightKG": Number("150000000"),
                    "m_StackableItemSerialized": NestedJson({"m_UnitsProxy": Number("6")})}, 0.15, None, None),
    ("GEAR_MRE", {"m_WeightKG": Number("500000000"),
                  "m_FoodItemSerialized": NestedJson({"m_CaloriesRemainingProxy": Number("120.169334"),
                                                      "m_CaloriesTotal": Number("1750.0")})}, 0.5, None, 120.2),
    ("GEAR_RawCohoSalmon", {"m_WeightKG": Number("3383978184"),
                            "m_FoodItemSerialized": NestedJson(
                                {"m_CaloriesRemainingProxy": Number("1015.19342"),
                                 "m_CaloriesTotal": Number("1015.19342")})}, 3.384, None, 1015.2),
    ("GEAR_WaterSupplyPotable", {"m_WaterSupplySerialized": NestedJson(
        {"m_VolumeProxy": Number("2000000000")})}, None, 2.0, None),
    ("GEAR_WaterSupplyNotPotable", {"m_WaterSupplySerialized": NestedJson({})}, None, None, None),
    ("GEAR_KeroseneLampB", {"m_WeightKG": Number("1000000000"),
                            "m_KeroseneLampItemSerialized": NestedJson(
                                {"m_CurrentFuelLitersProxy": Number("389689232")})}, 1.0, 0.39, None),
    ("GEAR_JerrycanRusty", {"m_WeightKG": Number("100000000"),
                            "m_LiquidItemSerialized": NestedJson(
                                {"m_LiquidLitersProxy": Number("1128339702"),
                                 "m_LiquidQuality": "NonPotable"})}, 0.1, 1.128, None),
    # A bottle whose amount the game has not set yet: it writes a large negative number.
    ("GEAR_BottleHydrogenPeroxide", {"m_LiquidItemSerialized": NestedJson(
        {"m_LiquidLitersProxy": Number("-214748364800000"), "m_LiquidQuality": "NonPotable"})},
     None, None, None),
    ("GEAR_VisorNoteML3", {}, None, None, None),
    ("GEAR_Cloth", {"m_WeightKG": Number("100000000"), "m_LiquidItemSerialized": None,
                    "m_FoodItemSerialized": None}, 0.1, None, None),
    # As the C# editor in this repository leaves a save: exponent forms, and 0.0 where the game wrote nothing.
    ("GEAR_Prybar", {"m_WeightKG": Number("1E+09")}, 1.0, None, None),
    ("GEAR_HeavyBandage", {"m_WeightKG": Number("0.0")}, None, None, None),
    ("GEAR_KeroseneLamp_Spelunkers", {"m_WeightKG": Number("1E+09"),
                                      "m_KeroseneLampItemSerialized": NestedJson(
                                          {"m_CurrentFuelLitersProxy": Number("-2.14748365E+14")})},
     1.0, None, None),
    # Both rows round to the same metric amounts. The second is exactly 0.29 in each US unit.
    ("GEAR_LampFuel", {"m_WeightKG": Number("131541787"), "m_LiquidItemSerialized": NestedJson(
        {"m_LiquidLitersProxy": Number("1097769417")})}, 0.132, 1.098, None),
    ("GEAR_LampFuel", {"m_WeightKG": Number("131541787.3"), "m_LiquidItemSerialized": NestedJson(
        {"m_LiquidLitersProxy": Number("1097769417.36")})}, 0.132, 1.098, None),
]


def supplies_save() -> bytes:
    """A save with the SUPPLIES items in the player's inventory, and two of them in a scene as well."""
    def stored(prefab: str, fields: Dict[str, JsonValue], key: str) -> Dict[str, JsonValue]:
        return {"m_PrefabName": prefab, key: NestedJson(dict(fields))}

    carried: List[JsonValue] = [
        stored(prefab, fields, "m_SerializedGear") for prefab, fields, _, _, _ in SUPPLIES]
    inventory: Dict[str, JsonValue] = {"m_SerializedItems": carried}
    on_the_floor: Dict[str, JsonValue] = {
        "m_SerializedItems": [stored(SUPPLIES[1][0], SUPPLIES[1][1], "m_SearializedGear")]}
    locker: Dict[str, JsonValue] = {
        "m_PrefabName": "CONTAINER_Locker",
        "m_SearializedContainer": NestedJson({
            "m_SerializedItems": [stored(SUPPLIES[6][0], SUPPLIES[6][1], "m_SearializedGear")],
            "m_GearToInstantiateSerialized": ["GEAR_Stick"],
        }),
    }
    slot: Dict[str, JsonValue] = {
        "m_InternalName": "sandbox15",
        "m_Dict": {
            "boot": {"m_SceneName": "LakeRegion"},
            "global": {"m_Inventory_Serialized": NestedJson(inventory)},
            "LakeRegion": {
                "m_GearManagerSerialized": NestedJson(on_the_floor),
                "m_ContainerManagerSerialized": NestedJson({"m_SerializedContainers": [locker]}),
            },
        },
    }
    return codec.encode_save(DecodedSave(slot))


def rows_of(path: Path) -> List[List[str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.reader(handle))


class ReaderCase(unittest.TestCase):
    """A game save folder with one save, and an empty home folder."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.saves = self.root / "TheLongDark" / "Survival"
        self.saves.mkdir(parents=True)
        self.save = self.saves / "sandbox15"
        self.save.write_bytes(small_save())
        self.home = self.root / "home"
        self.home.mkdir()
        self.reports = self.home / "TLD-save-reports"          # not created here: making it is the tool's job
        patcher = mock.patch.object(Path, "home", return_value=self.home)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_reader(self, *arguments: str) -> Tuple[object, str, str]:
        """Run the reader's command line. Returns its exit value, and what it printed."""
        out, err = io.StringIO(), io.StringIO()
        code: object = 0
        with mock.patch("sys.argv", ["tld_save_reader.py", *arguments]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                reader.main()
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def files_under(self, folder: Path) -> List[str]:
        return sorted(str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file())


class DefaultCsvPathTests(ReaderCase):
    def test_default_is_the_reports_folder_in_the_home_folder(self) -> None:
        self.assertEqual(reader.default_csv_path(self.save), self.home / "TLD-save-reports" / "sandbox15.csv")

    def test_the_folder_name(self) -> None:
        self.assertEqual(reader.DEFAULT_REPORT_FOLDER, "TLD-save-reports")

    def test_only_the_file_name_of_the_save_counts(self) -> None:
        elsewhere = self.root / "copies" / "deep" / "sandbox15"
        self.assertEqual(reader.default_csv_path(elsewhere), reader.default_csv_path(self.save))

    def test_a_backup_does_not_share_the_report_of_its_save(self) -> None:
        backup = self.root / "kept" / "sandbox15.backup-20260124-061207"
        self.assertEqual(reader.default_csv_path(backup).name, "sandbox15.backup-20260124-061207.csv")
        self.assertNotEqual(reader.default_csv_path(backup), reader.default_csv_path(self.save))


class CsvCommandTests(ReaderCase):
    def test_csv_goes_to_the_reports_folder(self) -> None:
        code, out, _ = self.run_reader(str(self.save), "--csv")
        self.assertEqual(code, 0)
        report = self.reports / "sandbox15.csv"
        self.assertTrue(report.is_file())
        rows = rows_of(report)
        self.assertEqual(rows[0], reader.HEADERS)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][reader.HEADERS.index("prefab")], "GEAR_WoodMatches")
        self.assertEqual(rows[1][reader.HEADERS.index("count")], "23")
        self.assertIn(str(report), out)

    def test_csv_leaves_the_save_folder_alone(self) -> None:
        before = self.save.read_bytes()
        self.run_reader(str(self.save), "--csv")
        self.assertEqual(self.files_under(self.saves), ["sandbox15"])
        self.assertEqual(self.save.read_bytes(), before)

    def test_csv_works_when_the_reports_folder_is_already_there(self) -> None:
        self.reports.mkdir()
        (self.reports / "other.csv").write_text("kept", encoding="utf-8")
        code, _, _ = self.run_reader(str(self.save), "--csv")
        self.assertEqual(code, 0)
        self.assertEqual(self.files_under(self.reports), ["other.csv", "sandbox15.csv"])
        self.assertEqual((self.reports / "other.csv").read_text(encoding="utf-8"), "kept")

    def test_a_new_run_replaces_the_earlier_report(self) -> None:
        self.run_reader(str(self.save), "--csv")
        self.save.write_bytes(small_save(matches="40"))
        self.run_reader(str(self.save), "--csv")
        self.assertEqual(self.files_under(self.reports), ["sandbox15.csv"])
        self.assertEqual(rows_of(self.reports / "sandbox15.csv")[1][reader.HEADERS.index("count")], "40")

    def test_out_writes_to_the_named_file_only(self) -> None:
        target = self.root / "items.csv"
        code, out, _ = self.run_reader(str(self.save), "--out", str(target))
        self.assertEqual(code, 0)
        self.assertEqual(len(rows_of(target)), 2)
        self.assertIn(str(target), out)
        self.assertFalse(self.reports.exists())
        self.assertEqual(self.files_under(self.saves), ["sandbox15"])

    def test_out_wins_when_csv_is_given_too(self) -> None:
        target = self.root / "items.csv"
        code, _, _ = self.run_reader(str(self.save), "--csv", "--out", str(target))
        self.assertEqual(code, 0)
        self.assertTrue(target.is_file())
        self.assertFalse(self.reports.exists())

    def test_out_in_a_missing_folder_stops_with_a_message(self) -> None:
        target = self.root / "no such folder" / "items.csv"
        code, _, _ = self.run_reader(str(self.save), "--out", str(target))
        self.assertIsInstance(code, str)
        self.assertIn("Could not write", str(code))
        self.assertIn(str(target), str(code))
        self.assertFalse(target.exists())

    def test_a_home_folder_that_cannot_be_found_stops_with_a_message(self) -> None:
        with mock.patch.object(Path, "home", side_effect=RuntimeError("Could not determine home directory.")):
            code, _, _ = self.run_reader(str(self.save), "--csv")
        self.assertIsInstance(code, str)
        self.assertIn("--out FILE", str(code))
        self.assertEqual(self.files_under(self.saves), ["sandbox15"])

    def test_a_reports_folder_that_cannot_be_made_stops_with_a_message(self) -> None:
        self.reports.write_text("a file sits where the folder should be", encoding="utf-8")
        code, _, _ = self.run_reader(str(self.save), "--csv")
        self.assertIsInstance(code, str)
        self.assertIn("default CSV folder", str(code))
        self.assertIn("--out FILE", str(code))
        self.assertEqual(self.reports.read_text(encoding="utf-8"), "a file sits where the folder should be")

    def test_summary_writes_no_file(self) -> None:
        code, out, _ = self.run_reader(str(self.save), "--summary")
        self.assertEqual(code, 0)
        self.assertIn("SAVE SUMMARY", out)
        self.assertFalse(self.reports.exists())
        self.assertEqual(self.files_under(self.saves), ["sandbox15"])

    def test_a_scene_filter_still_writes_to_the_reports_folder(self) -> None:
        code, _, _ = self.run_reader(str(self.save), "--scene", "player", "--csv")
        self.assertEqual(code, 0)
        self.assertEqual(len(rows_of(self.reports / "sandbox15.csv")), 2)
        code, _, _ = self.run_reader(str(self.save), "--scene", "nowhere", "--csv")
        self.assertEqual(code, 0)
        self.assertEqual(rows_of(self.reports / "sandbox15.csv"), [reader.HEADERS])

    def test_a_missing_save_writes_nothing(self) -> None:
        code, _, _ = self.run_reader(str(self.saves / "sandbox99"), "--csv")
        self.assertIsInstance(code, str)
        self.assertIn("File not found", str(code))
        self.assertFalse(self.reports.exists())

    def test_help_names_the_reports_folder(self) -> None:
        code, out, _ = self.run_reader("--help")
        self.assertEqual(code, 0)
        self.assertIn("The CSV goes to TLD-save-reports in your home folder", out)


# The game's own region names: RegionsWithMap_* in Properties\Resources.resx of the C# editor.
GAME_REGION_LABELS = {
    "CoastalRegion": "Coastal Highway",
    "LakeRegion": "Mystery Lake",
    "WhalingStationRegion": "Desolation Point",
    "RuralRegion": "Pleasant Valley",
    "CrashMountainRegion": "Timberwolf Mountain",
    "MarshRegion": "Forlorn Muskeg",
    "RavineTransitionZone": "Ravine",
    "HighwayTransitionZone": "Crumbling Highway",
    "MountainTownRegion": "Mountain Town",
    "TracksRegion": "Broken Railroad",
    "RiverValleyRegion": "Hushed River Valley",
    "CanneryRegion": "Bleak Inlet",
    "AshCanyonRegion": "Ash Canyon",
}
TOWN_INTERIORS = ("BankA", "ChurchB", "ConvenienceStoreA", "FarmHouseB", "GreyMothersHouseA", "MiltonHouse",
                  "PostOfficeA")


class RegionLabelTests(unittest.TestCase):
    def test_outdoor_zones_carry_the_games_labels(self) -> None:
        for zone, label in GAME_REGION_LABELS.items():
            with self.subTest(zone=zone):
                self.assertEqual(reader.region_for_scene(zone, [zone]), label)

    def test_the_region_around_milton_is_mountain_town(self) -> None:
        self.assertEqual(reader.region_for_scene("MountainTownRegion", ["MountainTownRegion"]), "Mountain Town")

    def test_interiors_of_the_town_are_in_mountain_town(self) -> None:
        for scene in TOWN_INTERIORS:
            with self.subTest(scene=scene):
                self.assertEqual(reader.region_for_scene(scene, ["LakeRegion", "MountainTownRegion"]),
                                 "Mountain Town")

    def test_no_region_is_labeled_milton(self) -> None:
        self.assertNotIn("Milton", set(reader.SCENE_TO_REGION.values()))

    def test_landmarks_still_name_the_town(self) -> None:
        names = [landmark[0] for landmark in reader.REGION_LANDMARKS["MountainTownRegion"]]
        self.assertIn("Milton (Lower Town)", names)

    def test_the_two_mines_between_regions_carry_their_own_names(self) -> None:
        for zone, label in (("MineTransitionZone", "Cinder Hills Coal Mine"),
                            ("HighwayMineTransitionZone", "No. 3 Coal Mine")):
            with self.subTest(zone=zone):
                self.assertEqual(reader.region_for_scene(zone, ["CoastalRegion", zone]), label)


# Made-up GUIDs of interiors that the game creates once per door.
DOOR_1 = "11111111-aaaa-4bbb-8ccc-000000000001"
DOOR_2 = "22222222-aaaa-4bbb-8ccc-000000000002"
DOOR_3 = "33333333-aaaa-4bbb-8ccc-000000000003"
DOOR_4 = "44444444-aaaa-4bbb-8ccc-000000000004"


class DoorRegionTests(unittest.TestCase):
    """An interior that carries a door's GUID gets its region from the outdoor zone that holds the door."""

    def test_the_door_wins_over_the_table(self) -> None:
        zones = ["LakeRegion", "CoastalRegion"]
        trailer = f"TrailerC_{DOOR_1}"
        self.assertEqual(reader.region_for_scene(trailer, zones), "Mystery Lake")          # the table's answer
        self.assertEqual(reader.region_for_scene(trailer, zones, {DOOR_1: "CoastalRegion"}), "Coastal Highway")

    def test_the_door_gives_a_region_where_the_table_gives_none(self) -> None:
        zones = ["CoastalRegion", "MineTransitionZone"]
        trailer = f"TrailerC_{DOOR_1}"
        self.assertEqual(reader.region_for_scene(trailer, zones), "")
        self.assertEqual(reader.region_for_scene(trailer, zones, {DOOR_1: "CoastalRegion"}), "Coastal Highway")

    def test_without_a_door_for_this_interior_the_table_decides(self) -> None:
        zones = ["LakeRegion", "CoastalRegion"]
        trailer = f"TrailerC_{DOOR_1}"
        for doors in ({}, {DOOR_2: "CoastalRegion"}):
            with self.subTest(doors=doors):
                self.assertEqual(reader.region_for_scene(trailer, zones, doors), "Mystery Lake")

    def test_a_door_in_a_zone_without_a_label_changes_nothing(self) -> None:
        zones = ["LakeRegion", "SomeNewRegion"]
        self.assertEqual(reader.region_for_scene(f"TrailerC_{DOOR_1}", zones, {DOOR_1: "SomeNewRegion"}),
                         "Mystery Lake")

    def test_doors_do_not_touch_zones_or_interiors_without_a_guid(self) -> None:
        zones = ["LakeRegion", "MountainTownRegion"]
        doors = {DOOR_1: "LakeRegion"}
        self.assertEqual(reader.region_for_scene("MountainTownRegion", zones, doors), "Mountain Town")
        self.assertEqual(reader.region_for_scene("PostOfficeA", zones, doors), "Mountain Town")
        # An outdoor zone keeps its own label even if its key should end in a GUID that a door names.
        self.assertEqual(reader.region_for_scene(f"MountainTownRegion_{DOOR_1}", zones, doors), "Mountain Town")


def door_save() -> bytes:
    """A save with four trailers, each named after a door, three outdoor zones and one building.

    The zones hold the doors to three of the trailers, and the building holds one to the fourth.
    The first trailer comes before its zone, as an interior can in a real save.
    """
    def matches() -> Dict[str, JsonValue]:
        gear: Dict[str, JsonValue] = {"m_Position": [Number("1"), Number("2"), Number("3")],
                                      "m_NormalizedCondition": Number("1.0")}
        items: Dict[str, JsonValue] = {
            "m_SerializedItems": [{"m_PrefabName": "GEAR_WoodMatches", "m_SearializedGear": NestedJson(gear)}]}
        return {"m_GearManagerSerialized": NestedJson(items)}

    def doors(*guids: str) -> NestedJson:
        entries: List[JsonValue] = [
            NestedJson({"m_Position": [Number("718.7"), Number("25.6"), Number("586.4")], "m_GUID": guid,
                        "m_Explored": True, "m_GameGuid": f"99999999-aaaa-4bbb-8ccc-{index:012d}"})
            for index, guid in enumerate(guids)]
        return NestedJson({"strings": entries})

    slot = codec.decode_save(small_save()).slot
    entries = slot["m_Dict"]
    assert isinstance(entries, dict)
    entries[f"TrailerC_{DOOR_1}"] = matches()
    entries["CoastalRegion"] = {**matches(), "m_LoadSceneTriggersSerialized": doors(DOOR_1, DOOR_3)}
    entries["MineTransitionZone"] = matches()
    entries["WhalingStationRegion"] = {**matches(), "m_LoadSceneTriggersSerialized": doors(DOOR_3),
                                       "m_LoadSceneParentSerialized": doors(DOOR_2)}
    entries[f"TrailerD_{DOOR_2}"] = matches()
    entries[f"TrailerB_{DOOR_3}"] = matches()        # two zones have a door with this GUID
    entries[f"TrailerA_{DOOR_4}"] = matches()        # no zone has one: only a building does
    entries["QuonsetGasStation"] = {**matches(), "m_LoadSceneTriggersSerialized": doors(DOOR_4)}
    return codec.encode_save(DecodedSave(slot))


class DoorRegionSaveTests(ReaderCase):
    def regions_by_scene(self) -> Dict[str, str]:
        return {record.scene: record.region for record in reader.read_save(self.save).records}

    def test_each_trailer_gets_the_region_of_the_zone_with_its_door(self) -> None:
        self.save.write_bytes(door_save())
        regions = self.regions_by_scene()
        self.assertEqual(regions[f"TrailerC_{DOOR_1}"], "Coastal Highway")       # listed before its zone
        self.assertEqual(regions[f"TrailerD_{DOOR_2}"], "Desolation Point")      # door in the second door list

    def test_a_trailer_that_two_zones_or_no_zone_name_stays_blank(self) -> None:
        self.save.write_bytes(door_save())
        regions = self.regions_by_scene()
        self.assertEqual(regions[f"TrailerB_{DOOR_3}"], "")
        # Only a door of an outdoor zone says where an interior stands. A door inside a building does not.
        self.assertEqual(regions[f"TrailerA_{DOOR_4}"], "")
        self.assertEqual(regions["QuonsetGasStation"], "Coastal Highway")

    def test_the_zones_keep_their_own_labels(self) -> None:
        self.save.write_bytes(door_save())
        regions = self.regions_by_scene()
        self.assertEqual(regions["CoastalRegion"], "Coastal Highway")
        self.assertEqual(regions["MineTransitionZone"], "Cinder Hills Coal Mine")
        self.assertEqual(regions["WhalingStationRegion"], "Desolation Point")

    def test_records_stay_in_the_order_of_the_save(self) -> None:
        self.save.write_bytes(door_save())
        scenes = [record.scene for record in reader.read_save(self.save).records]
        self.assertEqual(scenes, ["player_inventory", f"TrailerC_{DOOR_1}", "CoastalRegion",
                                  "MineTransitionZone", "WhalingStationRegion", f"TrailerD_{DOOR_2}",
                                  f"TrailerB_{DOOR_3}", f"TrailerA_{DOOR_4}", "QuonsetGasStation"])

    def test_a_door_list_that_cannot_be_read_counts_as_no_doors(self) -> None:
        slot = codec.decode_save(door_save()).slot
        entries = slot["m_Dict"]
        assert isinstance(entries, dict)
        coast = entries["CoastalRegion"]
        assert isinstance(coast, dict)
        unreadable: Tuple[JsonValue, ...] = ("{not json", NestedJson({"strings": "not a list"}),
                                             NestedJson({"strings": Number("5")}),
                                             NestedJson(["not", "a", "dict"]), None)
        for broken in unreadable:
            with self.subTest(broken=repr(broken)):
                coast["m_LoadSceneTriggersSerialized"] = broken
                self.save.write_bytes(codec.encode_save(DecodedSave(slot)))
                regions = self.regions_by_scene()
                self.assertEqual(regions[f"TrailerC_{DOOR_1}"], "")
                self.assertEqual(regions[f"TrailerD_{DOOR_2}"], "Desolation Point")

    def test_one_unreadable_door_does_not_hide_the_others(self) -> None:
        slot = codec.decode_save(door_save()).slot
        entries = slot["m_Dict"]
        assert isinstance(entries, dict)
        coast = entries["CoastalRegion"]
        assert isinstance(coast, dict)
        good = NestedJson({"m_GUID": DOOR_1})
        coast["m_LoadSceneTriggersSerialized"] = NestedJson(
            {"strings": ["{not json", NestedJson(["a list"]), NestedJson({"m_GUID": Number("7")}),
                         NestedJson({"m_GUID": ["a", "list"]}), good]})
        self.save.write_bytes(codec.encode_save(DecodedSave(slot)))
        self.assertEqual(self.regions_by_scene()[f"TrailerC_{DOOR_1}"], "Coastal Highway")


class RegionCsvTests(ReaderCase):
    def test_the_csv_names_the_region_mountain_town(self) -> None:
        self.save.write_bytes(town_save())
        code, _, _ = self.run_reader(str(self.save), "--csv")
        self.assertEqual(code, 0)
        rows = rows_of(self.reports / "sandbox15.csv")[1:]
        region, location = reader.HEADERS.index("region"), reader.HEADERS.index("location")
        self.assertEqual(len(rows), 3)
        self.assertEqual(sorted(row[region] for row in rows), ["", "Mountain Town", "Mountain Town"])
        self.assertIn("Near Milton (Lower Town)", [row[location] for row in rows])


class DecompressionTests(unittest.TestCase):
    """The reader decompresses with tld_save_codec.py and keeps no decompressor of its own."""

    PLAIN = b"plain text with no repeats: 0123456789"

    def test_the_decompressor_is_the_one_of_the_codec(self) -> None:
        self.assertIs(reader.lzf_decompress, codec.lzf_decompress)
        self.assertFalse(hasattr(reader, "_lzf_decompress"))

    def test_packed_data_comes_back_as_it_went_in(self) -> None:
        for plain in (self.PLAIN, b"abc" * 500, b""):
            with self.subTest(length=len(plain)):
                self.assertEqual(reader._decompress(codec.lzf_compress(plain)), plain)

    def test_one_stray_byte_in_front_is_skipped(self) -> None:
        # 0x20 asks for a copy of earlier output when there is none yet, so the first try fails at once.
        self.assertEqual(reader._decompress(b"\x20" + codec.lzf_compress(self.PLAIN)), self.PLAIN)

    def test_data_that_is_cut_off_is_refused(self) -> None:
        with self.assertRaises(ValueError) as stop:
            reader._decompress(codec.lzf_compress(self.PLAIN)[:-5])
        self.assertEqual(str(stop.exception), "LZF decompression failed")

    def test_a_stray_byte_after_the_end_is_refused(self) -> None:
        with self.assertRaises(ValueError) as stop:
            reader._decompress(codec.lzf_compress(self.PLAIN) + b"\x00")
        self.assertEqual(str(stop.exception), "LZF decompression failed")


class DamagedSaveTests(ReaderCase):
    def test_a_save_that_is_cut_off_is_refused(self) -> None:
        self.save.write_bytes(small_save()[:-7])
        code, out, _ = self.run_reader(str(self.save))
        self.assertTrue(str(code).startswith(f"Could not read {self.save}: "), code)
        self.assertEqual(out, "")

    def test_a_scene_that_cannot_be_decoded_is_named_and_the_rest_is_read(self) -> None:
        slot = json.loads(codec.lzf_decompress(town_save()))
        whole = base64.b64decode(slot["m_Dict"]["PostOfficeA"])
        slot["m_Dict"]["PostOfficeA"] = base64.b64encode(whole[:-4]).decode("ascii")
        self.save.write_bytes(codec.lzf_compress(json.dumps(slot).encode("utf-8")))
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            contents = reader.read_save(self.save)
        self.assertEqual(contents.failed_scenes, ["PostOfficeA"])
        self.assertEqual(len(contents.records), 2)          # the inventory, and the ground in Mountain Town
        self.assertIn("could not decode scene 'PostOfficeA'", errors.getvalue())


class UsUnitTests(unittest.TestCase):
    def water(self, billionths: int) -> reader.ItemRecord:
        """Use the same stored number for liters and kilograms to check the game readings for water."""
        gear = {"m_WeightKG": billionths, "m_WaterSupplySerialized": {"m_VolumeProxy": billionths}}
        item = {"m_PrefabName": "GEAR_WaterSupplyPotable", "m_SerializedGear": gear}
        return reader.extract_player_inventory({"m_Inventory_Serialized": {"m_SerializedItems": [item]}})[0]

    def test_1_087399904_liters(self) -> None:
        self.assertEqual(str(self.water(1_087_399_904).gallons), "0.28")

    def test_3_590625696_liters(self) -> None:
        row = self.water(3_590_625_696)
        self.assertEqual((str(row.gallons), str(row.unit_weight_lb)), ("0.94", "7.91"))

    def test_2_5_liters(self) -> None:
        row = self.water(2_500_000_000)
        self.assertEqual((str(row.gallons), str(row.unit_weight_lb)), ("0.66", "5.51"))

    def test_0_03_kilograms(self) -> None:
        self.assertEqual(str(self.water(30_000_000).unit_weight_lb), "0.06")

    def test_2_2758_liters_of_water_show_5_02_pounds(self) -> None:
        self.assertEqual(str(self.water(2_275_800_000).unit_weight_lb), "5.02")

    def test_metric_amount_scales_then_rounds_half_up_to_hundredths(self) -> None:
        for stored, scale, expected in (
                ("0.191666666667", 1, "0.19"), ("2.2758", 1, "2.28"), ("0.125", 1, "0.13"),
                ("0.375", 1, "0.38"), ("0.075", 1, "0.08"), ("1764612608", 1_000_000_000, "1.76"),
                ("124999999.999999999999999999999999999", 1_000_000_000, "0.12"), ("0", 1, "0.00")):
            with self.subTest(stored=stored):
                self.assertEqual(str(units.metric_amount(Decimal(stored), scale)), expected)

    def test_pounds_from_the_metric_weight_on_screen(self) -> None:
        for kg, expected in (
                ("0.191666666667", "0.41"), ("1.764612608", "3.88"), ("2.2758", "5.02"), ("0.75", "1.65"),
                ("0.1", "0.22"), ("1.373607168", "3.02"), ("0.7", "1.54"), ("0.25", "0.55"),
                ("2.5", "5.51"), ("3.590625696", "7.91"), ("0.03", "0.06")):
            with self.subTest(kg=kg):
                self.assertEqual(str(units.us_amount(Decimal(kg), units.KG_PER_POUND)), expected)

    def test_gallons_from_the_metric_volume_on_screen(self) -> None:
        for liters, expected in (("1.087399904", "0.28"), ("3.590625696", "0.94"),
                                 ("2.5", "0.66"), ("1.135", "0.30")):
            with self.subTest(liters=liters):
                self.assertEqual(str(units.us_amount(Decimal(liters), units.LITERS_PER_US_GALLON)), expected)


class StoredAmountTests(ReaderCase):
    """unit_weight_kg, liters and calories, as the save stores them."""

    def setUp(self) -> None:
        super().setUp()
        self.save.write_bytes(supplies_save())

    def test_each_kind_of_item_gives_its_amounts(self) -> None:
        records = [record for record in reader.read_save(self.save).records
                   if record.location_type == "player_inventory"]
        found = [(record.prefab, record.unit_weight_kg, record.liters, record.calories) for record in records]
        self.assertEqual(found, [(prefab, weight, liters, calories)
                                 for prefab, _, weight, liters, calories in SUPPLIES])

    def test_the_weight_is_for_one_unit_of_a_stack(self) -> None:
        sticks = reader.read_save(self.save).records[0]
        self.assertEqual((sticks.prefab, sticks.count, sticks.unit_weight_kg), ("GEAR_Stick", 6, 0.15))

    def test_items_on_the_floor_and_in_containers_carry_them_too(self) -> None:
        records = {record.location_type: record for record in reader.read_save(self.save).records
                   if record.location_type in ("floor", "container")}
        self.assertEqual((records["floor"].prefab, records["floor"].unit_weight_kg, records["floor"].calories),
                         ("GEAR_MRE", 0.5, 120.2))
        self.assertEqual((records["container"].prefab, records["container"].unit_weight_kg,
                          records["container"].liters), ("GEAR_JerrycanRusty", 0.1, 1.128))

    def test_loot_nobody_has_searched_has_no_amounts(self) -> None:
        waiting = [record for record in reader.read_save(self.save, include_unsearched=True).records
                   if record.location_type == "container_unsearched"]
        self.assertEqual([(record.prefab, record.unit_weight_kg, record.liters, record.calories)
                          for record in waiting], [("GEAR_Stick", None, None, None)])

    def test_the_csv_ends_with_calories_pounds_and_gallons(self) -> None:
        code, _, _ = self.run_reader(str(self.save), "--csv")
        self.assertEqual(code, 0)
        rows = rows_of(self.reports / "sandbox15.csv")
        self.assertEqual(rows[0], reader.HEADERS)
        self.assertEqual(rows[0][-5:], ["unit_weight_kg", "liters", "calories", "unit_weight_lb", "gallons"])
        count = reader.HEADERS.index("count")
        self.assertEqual((rows[1][count], rows[1][-5:]), ("6", ["0.15", "", "", "0.33", ""]))  # sticks
        self.assertEqual(rows[2][-5:], ["0.5", "", "120.2", "1.10", ""])                        # MRE
        self.assertEqual(rows[4][-5:], ["", "2.0", "", "", "0.52"])                             # water
        self.assertEqual(rows[6][-5:], ["1.0", "0.39", "", "2.20", "0.10"])                    # lamp
        self.assertEqual(rows[8][-5:], ["", "", "", "", ""])                                   # unset bottle

    def test_csv_converts_both_fuel_rows_from_the_same_rounded_amounts(self) -> None:
        code, _, err = self.run_reader(str(self.save), "--csv")
        self.assertEqual(code, 0, err)
        rows = rows_of(self.reports / "sandbox15.csv")
        fuel = [row[-5:] for row in rows[1:] if row[rows[0].index("prefab")] == "GEAR_LampFuel"]
        self.assertEqual(fuel, [["0.132", "1.098", "", "0.28", "0.29"]] * 2)

    def test_the_columns_that_were_there_keep_their_places(self) -> None:
        self.assertEqual(reader.HEADERS[:-2], [
            "region", "location", "location_type", "container", "category", "subcategory", "item",
            "count", "condition_pct", "x", "y", "z", "prefab", "source",
            "unit_weight_kg", "liters", "calories"])


class ItemNameTests(ReaderCase):
    """The item column: the game's name where the item table has one, a name from the prefab otherwise."""

    def names_for(self, *prefabs: str) -> List[Tuple[str, str]]:
        gear: Dict[str, JsonValue] = {"m_NormalizedCondition": Number("1.0")}
        carried: List[JsonValue] = [
            {"m_PrefabName": prefab, "m_SerializedGear": NestedJson(gear)} for prefab in prefabs]
        slot = codec.decode_save(small_save()).slot
        entries = slot["m_Dict"]
        assert isinstance(entries, dict)
        entries["global"] = {"m_Inventory_Serialized": NestedJson({"m_SerializedItems": carried})}
        self.save.write_bytes(codec.encode_save(DecodedSave(slot)))
        return [(record.prefab, record.item) for record in reader.read_save(self.save).records]

    def test_an_item_the_table_names_shows_the_games_name(self) -> None:
        self.assertEqual(self.names_for("GEAR_BasicBoots", "GEAR_KeroseneLampB", "GEAR_AuroraEnergyDrink"), [
            ("GEAR_BasicBoots", "Trail Boots"), ("GEAR_KeroseneLampB", "Storm Lantern"),
            ("GEAR_AuroraEnergyDrink", "Aurora Energy Drink")])

    def test_an_item_the_games_files_name_shows_that_name(self) -> None:
        # None of these three had a name before the game's own files were read.
        self.assertEqual(
            self.names_for("GEAR_CookedBannockAcorn", "GEAR_Camera", "GEAR_KeroseneLamp_Spelunkers"), [
                ("GEAR_CookedBannockAcorn", "Acorn Bannock"), ("GEAR_Camera", "Camera"),
                ("GEAR_KeroseneLamp_Spelunkers", "Spelunker\u2019s Lantern")])

    def test_an_item_without_a_known_name_gets_one_from_its_prefab(self) -> None:
        self.assertEqual(self.names_for("GEAR_DriedMangos", "GEAR_NotInAnyTable"), [
            ("GEAR_DriedMangos", "Dried Mangos"),
            ("GEAR_NotInAnyTable", "Not In Any Table")])

    def test_a_hand_placed_copy_shows_the_same_name(self) -> None:
        self.assertEqual(self.names_for("GEAR_Stick (4)"), [("GEAR_Stick", "Stick")])

    def test_the_csv_carries_the_name(self) -> None:
        self.names_for("GEAR_BasicBoots")
        code, _, _ = self.run_reader(str(self.save), "--csv")
        self.assertEqual(code, 0)
        rows = rows_of(self.reports / "sandbox15.csv")
        item, prefab = reader.HEADERS.index("item"), reader.HEADERS.index("prefab")
        self.assertEqual((rows[1][item], rows[1][prefab]), ("Trail Boots", "GEAR_BasicBoots"))

    def test_the_csv_keeps_a_character_outside_ascii(self) -> None:
        self.names_for("GEAR_Rudiger_Watch")
        code, _, _ = self.run_reader(str(self.save), "--csv")
        self.assertEqual(code, 0)
        rows = rows_of(self.reports / "sandbox15.csv")
        self.assertEqual(rows[1][reader.HEADERS.index("item")], "R\xfcdiger's Watch")

    def summary_on_a_console(self, encoding: str) -> str:
        """What the summary prints to a console that knows only this encoding."""
        raw = io.BytesIO()
        console = io.TextIOWrapper(raw, encoding=encoding, errors="strict")
        with mock.patch("sys.argv", ["tld_save_reader.py", str(self.save), "--summary"]), \
                contextlib.redirect_stdout(console), contextlib.redirect_stderr(io.StringIO()):
            reader.main()
            console.flush()
        return raw.getvalue().decode(encoding)

    def test_a_console_without_the_character_gets_an_escape(self) -> None:
        # Before, the run ended here with a UnicodeEncodeError.
        self.names_for("GEAR_KeroseneLamp_Spelunkers", "GEAR_Rudiger_Watch")
        printed = self.summary_on_a_console("ascii")
        self.assertIn("Spelunker\\u2019s Lantern", printed)
        self.assertIn("R\\xfcdiger's Watch", printed)

    def test_a_console_with_the_character_prints_it(self) -> None:
        self.names_for("GEAR_KeroseneLamp_Spelunkers", "GEAR_Rudiger_Watch")
        printed = self.summary_on_a_console("utf-8")
        self.assertIn("Spelunker\u2019s Lantern", printed)
        self.assertIn("R\xfcdiger's Watch", printed)


def real_saves() -> Sequence[Path]:
    folder = os.environ.get("TLD_SAVE_DIR")
    return codec.find_saves(Path(folder)) if folder else []


Amounts = Tuple[str, Optional[float], Optional[float], Optional[float]]


def amounts_from_the_codec(save: Path) -> Iterator[Amounts]:
    """(prefab, unit_weight_kg, liters, calories) of every item of a save, from the codec's own decoding.

    It walks the inventory, the items on the ground and the items in containers by itself, so it
    checks both which fields the reader takes and how it reaches them.
    """
    def opened(value: JsonValue) -> JsonValue:
        return value.value if isinstance(value, NestedJson) else value

    def amount(holder: JsonValue, field: str) -> Optional[float]:
        record = opened(holder)
        value = record.get(field) if isinstance(record, dict) else None
        return float(value.literal) if isinstance(value, Number) else None

    def one(item: JsonValue) -> Amounts:
        assert isinstance(item, dict)
        gear = opened(item.get("m_SerializedGear") or item.get("m_SearializedGear"))
        assert isinstance(gear, dict)
        weight = amount(gear, "m_WeightKG")
        volumes = [amount(gear.get(holder), field) for holder, field in (
            ("m_WaterSupplySerialized", "m_VolumeProxy"), ("m_LiquidItemSerialized", "m_LiquidLitersProxy"),
            ("m_KeroseneLampItemSerialized", "m_CurrentFuelLitersProxy"))]
        volume = next((value for value in volumes if value is not None), None)
        left = amount(gear.get("m_FoodItemSerialized"), "m_CaloriesRemainingProxy")
        return (reader.normalize_prefab(str(item["m_PrefabName"])),
                round(weight / 1e9, 3) if weight is not None and weight > 0 else None,
                round(volume / 1e9, 3) if volume is not None and volume >= 0 else None,
                round(left, 1) if left is not None else None)

    entries = codec.decode_save(save.read_bytes()).entries
    for name, document in entries.items():
        if not isinstance(document, dict) or name == "boot":
            continue
        if name == "global":
            listed = opened(document.get("m_Inventory_Serialized"))
            for item in (listed.get("m_SerializedItems") or []) if isinstance(listed, dict) else []:
                yield one(item)
            continue
        on_the_ground = opened(document.get("m_GearManagerSerialized"))
        for item in (on_the_ground.get("m_SerializedItems") or []) if isinstance(on_the_ground, dict) else []:
            yield one(item)
        containers = opened(document.get("m_ContainerManagerSerialized"))
        listed = containers.get("m_SerializedContainers") if isinstance(containers, dict) else None
        for container in listed or []:
            inside = opened(container.get("m_SearializedContainer")) if isinstance(container, dict) else None
            for item in (inside.get("m_SerializedItems") or []) if isinstance(inside, dict) else []:
                yield one(item)


@unittest.skipUnless(real_saves(), "set TLD_SAVE_DIR to the folder that holds your saves")
class RealSaveTests(ReaderCase):
    def test_csv_us_values_convert_the_stored_amount_rounded_to_hundredths(self) -> None:
        for save in real_saves():
            with self.subTest(save=save.name):
                output = self.root / "amounts.csv"
                # Keep the raw gear for each emitted row, including scripted and unsearched items.
                with mock.patch.object(reader, "_make_record", wraps=reader._make_record) as made:
                    code, _, err = self.run_reader(str(save), "--include-unsearched", "--out", str(output))
                self.assertEqual(code, 0, err)
                with output.open(newline="", encoding="utf-8") as handle:
                    exported = csv.DictReader(handle)
                    self.assertEqual((exported.fieldnames or [])[-2:], ["unit_weight_lb", "gallons"])
                    rows = list(exported)
                self.assertEqual(len(rows), made.call_count)
                for row, call in zip(rows, made.call_args_list):
                    prefab, gear = call.args[5:7]
                    self.assertEqual(row["prefab"], reader.normalize_prefab(prefab))
                    volume = None
                    for holder, field in reader._LIQUID_FIELDS:
                        record = reader._json_value(gear.get(holder))
                        if isinstance(record, dict) and reader._is_number(record.get(field)):
                            volume = record[field]
                            break
                    for metric, us, stored, factor in (
                            ("unit_weight_kg", "unit_weight_lb", gear.get("m_WeightKG"), "0.45359237"),
                            ("liters", "gallons", volume, "3.785411784")):
                        with self.subTest(prefab=prefab, column=us):
                            if row[metric] == "":
                                self.assertEqual(row[us], "")
                            else:
                                amount = Decimal(repr(stored)) / 1_000_000_000
                                rounded = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                                converted = rounded / Decimal(factor)
                                expected = converted.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
                                self.assertEqual(row[us], str(expected))

    def test_csv_of_every_real_save_goes_to_the_reports_folder(self) -> None:
        folder = Path(os.environ["TLD_SAVE_DIR"])
        before = sorted(path.name for path in folder.iterdir())
        for save in real_saves():
            with self.subTest(save=save.name):
                expected = len(reader.read_save(save).records)
                code, _, _ = self.run_reader(str(save), "--csv")
                self.assertEqual(code, 0)
                rows = rows_of(self.reports / f"{save.name}.csv")
                self.assertEqual(rows[0], reader.HEADERS)
                self.assertEqual(len(rows) - 1, expected)
        self.assertEqual(sorted(path.name for path in folder.iterdir()), before)

    def test_amounts_match_what_the_codec_decodes_from_every_real_save(self) -> None:
        for save in real_saves():
            with self.subTest(save=save.name):
                records = [record for record in reader.read_save(save).records
                           if record.location_type in ("player_inventory", "floor", "container")]
                read = Counter((record.prefab, record.unit_weight_kg, record.liters, record.calories)
                               for record in records)
                self.assertEqual(read, Counter(amounts_from_the_codec(save)))

    def test_amounts_of_every_real_save_are_in_a_sane_range(self) -> None:
        for save in real_saves():
            for record in reader.read_save(save).records:
                with self.subTest(save=save.name, prefab=record.prefab):
                    if record.unit_weight_kg is not None:
                        self.assertTrue(0 < record.unit_weight_kg <= 100, record.unit_weight_kg)
                    if record.liters is not None:
                        self.assertTrue(0 <= record.liters <= 100, record.liters)
                    if record.calories is not None:
                        self.assertTrue(0 <= record.calories <= 20000, record.calories)

    def test_no_real_save_reports_a_region_named_milton(self) -> None:
        for save in real_saves():
            with self.subTest(save=save.name):
                regions = {record.region for record in reader.read_save(save).records}
                self.assertNotIn("Milton", regions)


if __name__ == "__main__":
    unittest.main()
