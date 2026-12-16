r"""Tests for tld_example_save.py.

Run from this folder:
    python -m unittest test_tld_example_save -v

The example saves, profile, settings, layouts and game folder are invented. test_readme_examples.py
checks what the tools print for them against README.md.
"""

from __future__ import annotations

import collections
import contextlib
import hashlib
import io
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from typing import IO, Any, Tuple
from unittest import mock

import tld_example_save as example
import tld_mod_keys as mod_keys
import tld_save_codec as codec
import tld_save_edit as edit
import tld_save_reader as reader
import tld_steam_layout as steam
import tld_trader_data as trader_data
from tld_save_edit import EditError


EMPTY_HASH = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
STEAM_LAYOUT_HASH: str = "d83523089d39fa0010d14f1c2478cfc9982b7b84fa2909943c22d06cf7c3fca0"
LAYOUT_BYTES: bytes = b'''{
  "keypad": "Example Keypad",
  "buttons": [
    {"button": "1", "key": "F5", "for": "save"},
    {"button": "2", "key": "F9", "for": "load"},
    {"button": "3", "key": "L", "for": "lantern"},
    {"button": "4", "key": "Keypad5", "for": "spare"},
    {"button": "5", "key": "F5", "for": "save on page 2"}
  ]
}
'''
GAME_FILES = (
    ("Mods/CampLantern.dll", 0, EMPTY_HASH),
    ("Mods/CampLantern.json", 101, "349db28fb7fc68c497e1aca318bd221c70a1b884d4a925372ec5bffa9dd2b73a"),
    ("Mods/HotkeyMod.dll", 0, EMPTY_HASH),
    ("Mods/QuickHands.dll", 0, EMPTY_HASH),
    ("Mods/QuickHands.json", 112, "75cb022068cd31fb092808cad76424e365df3ccd9c5ab7e084313c41dc3f8532"),
    ("Mods/QuickHandsContainers.json", 46, "8e3c3ca5241c91679c76d96b61cb16be7c5cc65d9faf9456c37673bfba4bd1ae"),
    ("Mods/Snapshot Saver.json", 98, "c50c022ca6b7920510603f86ef2d2e455e2c31bb6a431d5579f3fd37c319bb25"),
    ("Mods/Snapshot.Saver.dll", 0, EMPTY_HASH),
    ("Mods/TrailMarker.dllBAK", 0, EMPTY_HASH),
    ("Mods/TrailMarker.json", 40, "67dc2f3687c06eee12c016cef2c8cbe59590d03a03ba801bbe3ee8ca1600bd43"),
    ("UserData/tld_hotkeys.json", 96, "08fbf993dbb5f7c86e3ef82f3603399f94aa85088b931fff65b6745a71588705"),
)
DOWNLOADS: str = "Steam/steamapps/workshop/content/241100"
CONFIG: str = "Steam/steamapps/common/Steam Controller Configs/72/config"
STEAM_FILES: Tuple[str, ...] = (
    f"{DOWNLOADS}/410/610_legacy.bin",
    f"{DOWNLOADS}/411/controller_configuration.vdf",
    f"{DOWNLOADS}/412/612_legacy.bin",
    f"{CONFIG}/configset_controller_neptune.vdf",
    f"{CONFIG}/configset_controller_ps4.vdf",
    f"{CONFIG}/notes.vdf",
)


def run_main(*arguments: str) -> Tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = example.main(list(arguments))
    return code, out.getvalue(), err.getvalue()


class ExampleSaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.saves = example.example_saves()
        cls.first = codec.decode_save(cls.saves["sandbox1"])
        cls.second = codec.decode_save(cls.saves["sandbox2"])

    def test_the_two_saves_are_the_same_bytes_on_every_run_and_rebuild_exactly(self) -> None:
        self.assertEqual(list(self.saves), ["sandbox1", "sandbox2"])
        self.assertEqual(example.example_saves(), self.saves)
        for name, data in self.saves.items():
            with self.subTest(save=name):
                self.assertTrue(codec.verify_save(data).identical)
                self.assertEqual(codec.decode_save(data).slot["m_InternalName"], name)

    def test_every_listing_reads_the_first_save(self) -> None:
        items = edit.list_items(self.first)
        self.assertEqual(len(items), 24)
        self.assertEqual([item.prefab for item in items[:4]],
                         ["GEAR_WaterSupplyPotable", "GEAR_WaterSupplyNotPotable", "GEAR_WoodMatches",
                          "GEAR_Hatchet"])
        self.assertEqual({stack.prefab: stack.count for stack in edit.list_stacks(self.first)},
                         {"GEAR_WoodMatches": 23, "GEAR_RifleAmmoBox": 8, "GEAR_FilmBoxColour": 11,
                          "GEAR_Stick": 5, "GEAR_BottleAntibiotics": 6})
        liquids = {liquid.prefab: liquid.liters for liquid in edit.list_liquids(self.first)}
        self.assertEqual(liquids["GEAR_WaterSupplyPotable"], Decimal("2"))
        self.assertEqual(len(liquids), 5)
        foods = {food.prefab: (food.calories, food.full) for food in edit.list_foods(self.first)}
        self.assertEqual(foods["GEAR_BeefJerky"], (175.0, 350.0))
        self.assertEqual(len(foods), 4)
        weapons = {weapon.prefab: (weapon.rounds, weapon.spent, weapon.holds)
                   for weapon in edit.list_weapons(self.first)}
        self.assertEqual(weapons,
                         {"GEAR_Revolver": (5, 1, 6), "GEAR_Rifle": (2, 0, 10), "GEAR_Camera": (3, 0, 6)})
        self.assertEqual(len(edit.list_photos(self.first).photos), 2)
        self.assertEqual(len(edit.list_weights(self.first).rows), 24)
        self.assertEqual([value.name for value in edit.read_player(self.first)],
                         ["condition", "calories", "hydration", "rest", "warmth"])
        self.assertEqual({skill.name: skill.points for skill in edit.list_skills(self.first) if skill.points},
                         {"fire-starting": 14, "cooking": 3})
        self.assertEqual({kind.name: kind.cases for kind in edit.list_afflictions(self.first) if kind.cases},
                         {"sprain-pain": 1, "sprained-ankle": 1})
        position = edit.read_position(self.first)
        self.assertEqual((position.scene, position.stored, position.held),
                         ("QuonsetGasStation", ("4.713862", "0.0274658", "-2.385127"), None))

    def test_only_the_second_save_gains_the_trader_record(self) -> None:
        self.assertEqual(hashlib.sha256(self.saves["sandbox1"]).hexdigest(),
                         "75286b5b1e45aeddb664f9cebbb7e6655cf88d9d57e9d4d0b34649ba315595c1")
        self.assertNotIn("m_TraderSerialized", self.first.entries["global"])
        record = self.second.entries["global"]["m_TraderSerialized"]
        self.assertIsInstance(record, dict)
        self.assertEqual(list(record), [
            "m_SystemEnabled", "m_CurrentTrust", "m_HighestTrust", "m_NumCancelledTrades",
            "m_ContactsThisAurora", "m_TimeLastTradeComplete", "m_HasInterruptedPlayerPassingTime",
            "m_UnlockedExchangeNames", "m_UnlockedConversations", "m_ConversationsHad",
            "m_UnlockedTraderImprovements", "m_LastAuroraNum", "m_AvailableExchangesThisAurora",
            "m_SpecialRequests", "m_ActiveTrade"])
        self.assertIs(record["m_HasInterruptedPlayerPassingTime"], True)
        offers = record["m_AvailableExchangesThisAurora"]
        for offer in offers:
            self.assertEqual(list(offer), [
                "m_Description", "m_MaxExchangeInSingleTrade", "m_GainedItem", "m_GainedItemAmount",
                "m_UnlockedExchanges", "m_UnlockedConversations", "m_ExchangeItems", "m_CheapExchangeItems",
                "m_TradeExchangeName"])
            self.assertIn(offer["m_GainedItem"], trader_data.GOODS)
            for price in (offer["m_ExchangeItems"], offer["m_CheapExchangeItems"]):
                for item in price:
                    for key in ("m_GearItemData", "m_ItemCategory", "m_PowderType", "m_LiquidType"):
                        if item[key]:
                            self.assertIn(item[key], trader_data.GOODS)
        meat, water = offers[0]["m_ExchangeItems"]
        hides, _, down = offers[1]["m_ExchangeItems"]
        self.assertIs(meat["IsWeight"], True)
        self.assertEqual(water["m_Weight"], codec.Number("-1294967296"))
        self.assertEqual(hides["m_Weight"], codec.Number("705032704"))
        self.assertNotIn("m_ExchangeItemType", down)
        self.assertEqual(down["m_LiquidVolume"], codec.Number("1000000000"))
        trade = record["m_ActiveTrade"]
        self.assertEqual(trade, {"m_ExchangeBoxScene": "CoastalRegion", "m_ExchangeStates": [{
            "m_Exchange": {key: value for key, value in offers[0].items() if key != "m_CheapExchangeItems"},
            "m_ExchangedItems": []}]})

    def test_the_burned_torch_holds_what_is_left_of_its_ninety_minutes(self) -> None:
        torch = edit._gear_of(edit._inventory_items(self.first)[20])
        assert torch is not None
        condition = torch["m_NormalizedCondition"].literal
        burned = torch["m_TorchItemSerialized"].value["m_ElapsedBurnMinutesProxy"].literal
        self.assertEqual((condition, burned), ("0.62", "34.2"))
        self.assertEqual((Decimal(90) - Decimal(burned)) / Decimal(90), Decimal(condition))

    def test_the_reader_lists_the_inventory_and_the_scene_of_the_first_save(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            written = dict((path.name, path) for path, _ in example.write_example(Path(folder, "example")))
            records = reader.read_save(written["sandbox1"]).records
            others = reader.read_save(written["sandbox2"]).records
        self.assertEqual(collections.Counter(record.location_type for record in records),
                         {"player_inventory": 24, "floor": 1, "container": 1})
        self.assertEqual([(record.prefab, record.item, record.region, record.location, record.container_prefab)
                          for record in records if record.location_type != "player_inventory"],
                         [("GEAR_Stick", "Stick", "Coastal Highway", "Quonset Gas Station", ""),
                          ("GEAR_Soda", "Summit Soda", "Coastal Highway", "Quonset Gas Station", "Locker")])
        self.assertEqual([record.prefab for record in records + others if record.category == "Unknown"], [])
        self.assertEqual(len(others), 8)

    def test_every_edit_of_the_guide_works_on_the_first_save(self) -> None:
        data = self.saves["sandbox1"]
        self.assertEqual(edit.set_stack_count(data, "GEAR_WoodMatches", 40).old_count, 23)
        self.assertEqual(edit.set_item_condition(data, "GEAR_WoolSweater", 100.0).entry, 4)
        self.assertEqual(edit.set_item_liters(data, "GEAR_WaterSupplyPotable", Decimal("2.5")).entry, 0)
        self.assertEqual(edit.set_item_calories(data, "GEAR_Crackers", 300.0).entry, 7)
        self.assertEqual(edit.set_weapon_rounds(data, "GEAR_Rifle", 10).entry, 12)
        repaired = edit.repair_inventory(data)
        self.assertEqual((len(repaired.repaired), repaired.burned), (9, 1))
        self.assertEqual(edit.remove_item(data, "GEAR_Crackers").entry, 7)
        self.assertEqual(edit.copy_item(data, "GEAR_Crackers").entry, 24)
        self.assertEqual(len(edit.set_player_values(data, {"condition": 100.0, "calories": 2500.0}).changes), 2)
        self.assertEqual(edit.set_skill_points(data, "cooking", 150).old_points, "3")
        self.assertEqual(len(edit.cure_afflictions(data).cured), 2)
        self.assertEqual(len(edit.set_position(data, {"x": 3.5, "z": -1.25}).changes), 2)

    def test_an_item_is_added_from_the_file_or_from_the_second_save_with_the_same_result(self) -> None:
        records = edit.load_item_records(edit.ITEM_RECORDS_FILE).entries
        from_file = edit.add_item(self.saves["sandbox1"], records["GEAR_KeroseneLampB"])
        donor_entry = edit._inventory_items(self.second)[2]
        self.assertEqual(edit._prefab_of(donor_entry), "GEAR_KeroseneLampB")
        from_donor = edit.add_item(self.saves["sandbox1"], donor_entry)
        self.assertEqual(from_file.data, from_donor.data)
        self.assertEqual((from_file.entry, from_file.clock, from_file.place),
                         (24, "52.3478546", ("4.713862", "0.0274658", "-2.385127")))

    def test_records_are_built_from_the_two_saves(self) -> None:
        built = edit.build_item_records(list(self.saves.items()))
        self.assertEqual(built.changelist, example.BUILD)
        self.assertEqual(built.left_out, {"the water a player carries": 4, "worn clothing": 3})
        self.assertEqual(len(built.entries), 23)

    def test_the_folder_must_be_new_or_empty_and_nothing_is_written_over(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "example")
            written = example.write_example(target)
            made = {**self.saves, "profile_survival.189457": example.example_profile(),
                    "settings_survival.189457": example.example_settings(), "keypad.json": LAYOUT_BYTES}
            names = [*made, "steam-layout.vdf"] + ["TheLongDark/" + name for name, _, _ in GAME_FILES]
            self.assertEqual([path.relative_to(target).as_posix() for path, _ in written],
                             names + list(STEAM_FILES))
            for path, data in written:
                self.assertEqual(path.read_bytes(), data)
                if path.parent == target and path.name in made:
                    self.assertEqual(data, made[path.name])
            before = {p: p.read_bytes() for p in target.rglob("*") if p.is_file()}
            with self.assertRaises(EditError) as caught:
                example.write_example(target)
            self.assertEqual(str(caught.exception),
                             f"the folder {target} is not empty. Name a folder that does not exist yet, so "
                             "that the example saves cannot land among saves of your own")
            self.assertEqual({p: p.read_bytes() for p in target.rglob("*") if p.is_file()}, before)
            with self.assertRaises(EditError) as caught:
                example.write_example(target / "sandbox1")
            self.assertEqual(str(caught.exception),
                             f"{target / 'sandbox1'} is a file. Name a folder that does not exist yet")
            empty = Path(folder, "empty")
            empty.mkdir()
            self.assertEqual(len(example.write_example(empty)), 23)

    def test_the_command_prints_what_it_wrote_and_refuses_with_a_reason(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "example")
            code, out, err = run_main(str(target))
            lines = out.splitlines()
            self.assertEqual((code, err, len(lines)), (0, "", 15))
            made = {**self.saves, "profile_survival.189457": example.example_profile(),
                    "settings_survival.189457": example.example_settings(), "keypad.json": LAYOUT_BYTES}
            for index, (name, data) in enumerate(made.items()):
                self.assertEqual(lines[2 * index], f"Written:  {target / name}, {len(data):,} bytes")
                self.assertEqual(lines[2 * index + 1], f"SHA-256:  {hashlib.sha256(data).hexdigest()}")
            self.assertEqual(lines[10], f"Written:  {target / 'steam-layout.vdf'}, 7,999 bytes")
            self.assertEqual(lines[11], f"SHA-256:  {STEAM_LAYOUT_HASH}")
            self.assertEqual(lines[12],
                             f"Written:  {target / 'TheLongDark'}, a game folder with 11 invented files")
            self.assertEqual(lines[13], f"Written:  {target / 'Steam'}, a Steam folder with 6 invented files")
            self.assertEqual(lines[14], "All these files are invented. No game wrote them, "
                             "and no game has loaded them.")
            code, out, err = run_main(str(target))
            self.assertEqual((code, out), (1, ""))
            self.assertTrue(err.startswith(f"Refused: the folder {target} is not empty."))
            self.assertTrue(err.endswith("Nothing was written.\n"))

    def test_invented_layout_matches_its_bytes_hash_and_buttons(self) -> None:
        data = example.example_layout()
        self.assertEqual(example.LAYOUT_FILE, "keypad.json")
        self.assertEqual(data, LAYOUT_BYTES)
        self.assertEqual(len(data), 315)
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "8947f6dabd45f831ba3857ea26ef6c671097f4baba7d6c2e9238398d7a8d6f5f")
        layout = mod_keys.read_layout(data, example.LAYOUT_FILE)
        self.assertEqual(layout.keypad, "Example Keypad")
        self.assertEqual([(b.name, b.key, b.purpose) for b in layout.buttons], [
            ("1", "F5", "save"), ("2", "F9", "load"), ("3", "L", "lantern"),
            ("4", "Keypad5", "spare"), ("5", "F5", "save on page 2")])

    def test_written_steam_layout_matches_the_size_and_hash_of_the_example(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "example")
            example.write_example(target)
            data = (target / "steam-layout.vdf").read_bytes()
            self.assertEqual(len(data), 7999)
            self.assertEqual(hashlib.sha256(data).hexdigest(), STEAM_LAYOUT_HASH)

    def test_invented_game_files_match_all_eleven_sizes_and_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "example")
            written = example.write_example(target)
            game = target / "TheLongDark"
            self.assertEqual({p.relative_to(game).as_posix() for p in game.rglob("*")},
                             {"Mods", "UserData", *(name for name, _, _ in GAME_FILES)})
            self.assertEqual([(p.relative_to(game).as_posix(), len(data), hashlib.sha256(data).hexdigest())
                              for p, data in written if game in p.parents], list(GAME_FILES))
            for name, _, digest in GAME_FILES:
                self.assertEqual(hashlib.sha256((game / name).read_bytes()).hexdigest(), digest)

    def test_example_downloads_open_in_show_and_identify_their_games(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            example.write_example(target)
            for name, title, url, sets, preset in (
                ("410/610_legacy.bin", "Lookout walk", "workshop://305620/410", [], "Gameplay"),
                ("411/controller_configuration.vdf", "Cabin menus", "",
                 ["Gameplay", "Menu", "InteractiveDisplay"], "Menu"),
                ("412/612_legacy.bin", "Harbor bells", "workshop://780321/412", [], "Pier"),
            ):
                with self.subTest(file=name):
                    mappings = steam.read_layout((target / DOWNLOADS / name).read_bytes())
                    fields = dict(mappings)
                    self.assertEqual(fields.get("url", ""), url)
                    self.assertEqual([key for key, _ in fields.get("actions", [])], sets)
                    listing = steam.layout_lines(mappings)
                    self.assertEqual(listing[0], f"Steam layout: {title}")
                    self.assertIn(f"Set {preset}", listing)
            other = steam.find_lines(target / "Steam", "780321")
            rows = [tuple(cell.strip() for cell in line.split("|")) for line in other if "|" in line]
            self.assertIn(("72", "DualShock 4 (controller_ps4)", "workshop 412"), rows)
            self.assertEqual([row[0] for row in rows if len(row) == 5], ["Number", "412"])

    def test_failure_reading_back_a_steam_file_cleans_up_and_allows_retry(self) -> None:
        read = Path.read_bytes

        def bad_copy(path: Path) -> bytes:
            return b"bad copy" if path.name == "notes.vdf" else read(path)

        for existing in (False, True):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp, "example")
                if existing:
                    target.mkdir()
                with mock.patch.object(Path, "read_bytes", bad_copy), self.assertRaises(EditError) as caught:
                    example.write_example(target)
                last = target / CONFIG / "notes.vdf"
                self.assertEqual(str(caught.exception), f"{last} did not read back as written")
                self.assertEqual(list(Path(tmp).rglob("*")), [target] if existing else [])
                self.assertEqual(len(example.write_example(target)), 23)

    def test_late_file_and_folder_failures_clean_up_then_allow_retry(self) -> None:
        mkdir = Path.mkdir
        read = Path.read_bytes

        def no_hotkeys(path: Path, mode: str) -> IO[Any]:
            if path.name == "tld_hotkeys.json":
                raise OSError("no space for hotkeys")
            return open(path, mode)

        def no_userdata(path: Path, *args: Any, **kwargs: Any) -> None:
            if path.name == "UserData":
                raise OSError("cannot make UserData")
            mkdir(path, *args, **kwargs)

        def bad_copy(path: Path) -> bytes:
            return b"bad copy" if path.name == "tld_hotkeys.json" else read(path)

        for fault, reason in ((mock.patch.object(example, "open", no_hotkeys, create=True), "no space"),
                              (mock.patch.object(Path, "mkdir", no_userdata), "cannot make UserData"),
                              (mock.patch.object(Path, "read_bytes", bad_copy), "did not read back")):
            for existing in (True, False):
                with self.subTest(reason=reason, existing=existing), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    target = root / "branch" / "example"
                    if existing:
                        target.mkdir(parents=True)
                    with fault, self.assertRaisesRegex(EditError, reason):
                        example.write_example(target)
                    if existing:
                        self.assertEqual(list(target.iterdir()), [])
                    else:
                        self.assertEqual(list(root.iterdir()), [])
                    self.assertEqual(len(example.write_example(target)), 23)

    def test_a_run_that_stops_half_way_takes_away_what_it_wrote(self) -> None:
        def no_second_file(path: Path, mode: str) -> IO[Any]:
            if path.name == "sandbox2":
                raise OSError("no space left on the disk")
            return open(path, mode)

        with tempfile.TemporaryDirectory() as folder:
            new, empty = Path(folder, "new"), Path(folder, "empty")
            empty.mkdir()
            with mock.patch.object(example, "open", no_second_file, create=True):
                for target in (new, empty):
                    with self.subTest(folder=target.name):
                        with self.assertRaises(EditError) as caught:
                            example.write_example(target)
                        self.assertEqual(str(caught.exception),
                                         f"could not write {target / 'sandbox2'}: no space left on the disk")
                self.assertFalse(new.exists())
                self.assertEqual(list(empty.iterdir()), [])
                code, out, err = run_main(str(new))
            self.assertEqual((code, out), (1, ""))
            self.assertEqual(err, f"Refused: could not write {new / 'sandbox2'}: no space left on the disk\n"
                                  "Nothing was written.\n")
            self.assertFalse(new.exists())
            # So a second run is not refused for a folder that is not empty.
            self.assertEqual([run_main(str(target))[0] for target in (new, empty)], [0, 0])

    def test_failure_writing_settings_takes_away_the_other_three_files(self) -> None:
        def no_settings(path: Path, mode: str) -> IO[Any]:
            if path.name == "settings_survival.189457":
                raise OSError("no space for settings")
            return open(path, mode)

        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "example")
            with mock.patch.object(example, "open", no_settings, create=True):
                with self.assertRaisesRegex(EditError, "no space for settings"):
                    example.write_example(target)
            self.assertFalse(target.exists())

    def test_layout_write_failure_cleans_up_and_allows_retry(self) -> None:
        for name in ("keypad.json", "steam-layout.vdf"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp, "example")

                def no_layout(path: Path, mode: str) -> IO[Any]:
                    if path.name == name:
                        raise OSError("no space for the layout")
                    return open(path, mode)

                with mock.patch.object(example, "open", no_layout, create=True):
                    expected = (f"Refused: could not write {target / name}: no space for the layout\n"
                                "Nothing was written.\n")
                    self.assertEqual(run_main(str(target)), (1, "", expected))
                self.assertFalse(target.exists())
                self.assertEqual(len(example.write_example(target)), 23)

    def test_a_file_that_does_not_read_back_is_taken_away_too(self) -> None:
        read_bytes = Path.read_bytes

        def other_bytes(path: Path) -> bytes:
            return b"other" if path.name == "sandbox1" else read_bytes(path)

        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "example")
            with mock.patch.object(Path, "read_bytes", other_bytes), self.assertRaises(EditError) as caught:
                example.write_example(target)
            self.assertEqual(str(caught.exception), f"{target / 'sandbox1'} did not read back as written")
            self.assertFalse(target.exists())

    def test_a_file_that_cannot_be_taken_away_is_named(self) -> None:
        unlink = Path.unlink

        def no_second_file(path: Path, mode: str) -> IO[Any]:
            if path.name == "sandbox2":
                raise OSError("no space left on the disk")
            return open(path, mode)

        def held(path: Path, *arguments: Any, **options: Any) -> None:
            if path.name == "sandbox1":
                raise PermissionError("the file is in use")
            unlink(path, *arguments, **options)

        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "example")
            with mock.patch.object(example, "open", no_second_file, create=True), \
                    mock.patch.object(Path, "unlink", held):
                code, out, err = run_main(str(target))
            self.assertEqual((code, out), (1, ""))
            self.assertEqual(err, f"Stopped: could not write {target / 'sandbox2'}: no space left on the disk. "
                                  "What was written before could not be taken away again: "
                                  f"{target / 'sandbox1'}. Delete it before the next run\n")
            self.assertEqual([path.name for path in target.iterdir()], ["sandbox1"])

    def test_a_missing_record_is_named(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            records = Path(folder, "records.jsonl")
            records.write_text('{"format":1,"changelist":"189457","records":0}\n', encoding="utf-8")
            with self.assertRaises(EditError) as caught:
                example.example_saves(records)
            self.assertEqual(str(caught.exception),
                             "the file of item records holds no GEAR_WoodMatches, which the example needs")


if __name__ == "__main__":
    unittest.main()
