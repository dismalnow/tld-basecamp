"""Feats in an invented survival profile and in variants of its file format."""

from __future__ import annotations

import contextlib
import dataclasses
import io
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Sequence, Tuple, cast
from unittest import mock

import tld_example_save as example
import tld_save_codec as codec
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number
from tld_save_edit import Difference, differences

ROOT = "m_FeatsSerialized"
BOOK = "m_Feat_BookSmartsSerialized"
HEART = "m_Feat_StraightToHeartSerialized"
FLAG = "m_Feat_MasterHunterSerialized"
FLAGS = (FLAG, "m_Feat_SettledMindSerialized", "m_Feat_CelestialNavigatorSerialized")
PROFILE = "profile_survival.189457"
FIELDS = (
    "m_ChangelistValidatedAgainst", "m_UnlockedAchievements", "m_ViewedNotifications", "m_CinematicsViewed",
    "m_TraderDialoguesHeard", "m_NumGamesPlayed", "m_AllTimeStats", "m_SandboxRecords", "m_BestTimes",
    "m_UnlockedBadgesViewed", "m_UnlockedBadges", ROOT, "m_MostRecentChallengeMode",
    "m_NewGameCustomModeString",
    "m_UnlockedRegions", "m_Version", "m_Changelist", "m_Dict", "CompressedSizeBytes",
)
LISTING = (
    "Book Smarts (BookSmarts)  37 of 250 hours of research  locked",
    "Cold Fusion (ColdFusion)  100.0 of 100 days  unlocked",
    "Efficient Machine (EfficientMachine)  410.25 of 12000 hours  locked",
    "Fire Master (FireMaster)  0 of 1000 fires started  locked",
    "Free Runner (FreeRunner)  12.5 of 50 kilometers  locked",
    "Snow Walker (SnowWalker)  243.75 of 1000 kilometers  locked",
    "Expert Trapper (ExpertTrapper)  100 of 100 rabbits snared  unlocked",
    "Straight to the Heart (StraightToHeart)  19 of 250 items consumed  locked",
    "Blizzard Walker (BlizzardWalker)  14.25 of 480 hours outside in blizzards  locked",
    "Big Cat Killer (MasterHunter)  locked",
    "Settled Mind (SettledMind)  locked",
    "Celestial Navigator (CelestialNavigator)  locked",
    "Unlocked: 2 of 12 feats held.",
)


def fields(save: DecodedSave) -> Dict[str, JsonValue]:
    return cast(Dict[str, JsonValue], cast(NestedJson, save.slot[ROOT]).value)


def record(save: DecodedSave, key: str) -> Dict[str, JsonValue]:
    return cast(Dict[str, JsonValue], cast(NestedJson, fields(save)[key]).value)


def change(field: str, counter: str, old: str, new: str) -> Difference:
    path = f"{ROOT} > {field}"
    return (path + (f" > {counter}" if counter else ""), old, new)


def unlock_changes() -> List[Difference]:
    return [
        change(BOOK, "m_HoursResearch", "37", "250"),
        change("m_Feat_EfficientMachineSerialized", "m_ElapsedHours", "410.25", "12000.0"),
        change("m_Feat_FireMasterSerialized", "m_NumFiresStarted", "0", "1000"),
        change("m_Feat_FreeRunnerSerialized", "m_ElapsedKilometers", "12.5", "50.0"),
        change("m_Feat_SnowWalkerSerialized", "m_ElapsedKilometers", "243.75", "1000.0"),
        change(HEART, "m_ItemConsumedCount", "19", "250"),
        change("m_Feat_BlizzardWalkerSerialized", "m_BlizzardHoursOutside", "14.25", "480.0"),
        *(change(key, "", '"false"', '"true"') for key in FLAGS),
    ]


class ProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        import tld_profile
        self.tool = tld_profile
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name, PROFILE)
        self.out = Path(temp.name, "profile.edited")
        self.original = example.example_profile()
        self.source.write_bytes(self.original)

    def run_tool(self, command: str, *args: str) -> Tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.tool.main([command, str(self.source), *args])
        return code, out.getvalue(), err.getvalue()

    def listing(self) -> List[str]:
        code, out, err = self.run_tool("feats")
        self.assertEqual((code, err), (0, ""), err)
        return out.splitlines()

    def edited(self, command: str, args: Sequence[str],
               expected: Sequence[Difference]) -> Tuple[DecodedSave, str]:
        before = self.source.read_bytes()
        code, out, err = self.run_tool(command, *args, "--out", str(self.out))
        self.assertEqual((code, err), (0, ""), err)
        self.assertEqual(f"Untested: no profile changed by {command} " in out, command == "set-feat")
        after = self.out.read_bytes()
        self.out.unlink()
        self.assertTrue(codec.verify_save(after).identical)
        self.assertEqual(self.source.read_bytes(), before)
        result = codec.decode_save(after)
        self.assertEqual(result.entries, {})
        self.assertEqual(list(differences(codec.decode_save(before).slot, result.slot, each_field=True)),
                         list(expected))
        return result, out

    def refused(self, command: str, args: Sequence[str], why: str) -> None:
        before = self.source.read_bytes()
        code, _, err = self.run_tool(command, *args, "--out", str(self.out))
        self.assertEqual(code, 1, err)
        self.assertIn(why, err)
        self.assertIn("Nothing was written.", err)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.source.read_bytes(), before)

    def test_example_profile_and_whole_listing(self) -> None:
        slot = codec.decode_save(self.original).slot
        self.assertEqual(tuple(slot), FIELDS)
        self.assertEqual(slot["m_Dict"], {})
        self.assertEqual(self.original, example.example_profile())
        self.assertTrue(codec.verify_save(self.original).identical)
        self.assertIsInstance(slot["m_AllTimeStats"], NestedJson)
        self.assertEqual(self.listing(), list(LISTING))

    def test_a_limit_that_no_game_profile_confirms_is_named_in_the_listing(self) -> None:
        feats = tuple(dataclasses.replace(feat, confirmed=feat.name != "FireMaster")
                      for feat in self.tool.PROFILE_FEATS)
        with mock.patch.object(self.tool, "PROFILE_FEATS", feats):
            rows = self.listing()
        self.assertEqual(rows[-2], "Unconfirmed limits: FireMaster (from the C# editor).")
        self.assertEqual(rows[:-2] + rows[-1:], list(LISTING))

    def test_whole_decimal_and_switch_edits(self) -> None:
        for name, key, counter, value, old, new in (
                ("fIREmASTEr", "m_Feat_FireMasterSerialized", "m_NumFiresStarted", "73", "0", "73"),
                ("BookSmarts", BOOK, "m_HoursResearch", "unlocked", "37", "250"),
                ("FreeRunner", "m_Feat_FreeRunnerSerialized", "m_ElapsedKilometers", "21", "12.5", "21.0"),
                ("FreeRunner", "m_Feat_FreeRunnerSerialized", "m_ElapsedKilometers", "13.75", "12.5", "13.75"),
                ("FreeRunner", "m_Feat_FreeRunnerSerialized", "m_ElapsedKilometers",
                 "unlocked", "12.5", "50.0"),
                ("MasterHunter", FLAG, "", "unlocked", '"false"', '"true"'),
                ("MasterHunter", FLAG, "", "yes", '"false"', '"true"')):
            with self.subTest(feat=name, to=value):
                result, _ = self.edited("set-feat", ["--feat", name, "--to", value],
                                        [change(key, counter, old, new)])
                if name == "FreeRunner":
                    acc = "m_MetersAccumulator"
                    self.assertEqual(codec.render_json(record(result, key)[acc]),
                                     codec.render_json(record(codec.decode_save(self.original), key)[acc]))
        self.source.write_bytes(codec.encode_save(result))
        self.edited("set-feat", ["--feat", "MasterHunter", "--to", "no"],
                    [change(FLAG, "", '"true"', '"false"')])

    def test_unlock_all_in_file_order_and_refuse_a_second_unlock(self) -> None:
        save = codec.decode_save(self.original)
        save.slot[ROOT] = NestedJson(dict(reversed(list(fields(save).items()))))
        self.source.write_bytes(codec.encode_save(save))
        after, out = self.edited("unlock-feats", [], list(reversed(unlock_changes())))
        self.assertIn("10 feats", out)
        self.source.write_bytes(codec.encode_save(after))
        self.assertEqual(self.listing()[-1], "Unlocked: 12 of 12 feats held.")
        self.refused("unlock-feats", [], "Nothing to change")

    def test_input_names_ranges_precision_and_no_change(self) -> None:
        for name, value, why in (
                ("FirMaster", "8", "Did you mean FireMaster?"), ("NightWalker", "yes", "CelestialNavigator"),
                ("FireMaster", "12.2", "whole number"), ("FireMaster", "1001", "0 to 1000"),
                ("FireMaster", "-1", "0 to 1000"), ("FireMaster", "0", "Nothing to change"),
                ("FreeRunner", "12.50", "Nothing to change"), ("FreeRunner", "50.01", "0 to 50"),
                ("FreeRunner", "3.125", "decimal places"), ("FreeRunner", "2e1", "decimal places"),
                ("FreeRunner", "NaN", "decimal places"), ("MasterHunter", "1", "yes, no or unlocked"),
                ("MasterHunter", "no", "Nothing to change")):
            with self.subTest(feat=name, value=value):
                self.refused("set-feat", ["--feat", name, "--to", value], why)

    def test_other_builds_list_edit_and_unlock_without_changing_other_fields(self) -> None:
        variants = ("missing flags", "no accumulator", "above limit", "omitted counter", "unknown", "no size")
        for variant in variants:
            with self.subTest(variant=variant):
                save = codec.decode_save(self.original)
                rows = list(LISTING)
                expected = unlock_changes()
                wanted = change(HEART, "m_ItemConsumedCount", "19", "23")
                if variant == "missing flags":
                    for i, key in enumerate(FLAGS):
                        del fields(save)[key]
                        rows[9 + i] = rows[9 + i].replace("locked", "not held by this profile")
                    rows[-1] = "Unlocked: 2 of 9 feats held."
                    expected = expected[:-3]
                elif variant == "no accumulator":
                    del record(save, HEART)["m_ItemConsumedAccumulator"]
                elif variant == "above limit":
                    record(save, BOOK)["m_HoursResearch"] = Number("257")
                    rows[0] = rows[0].replace("37", "257").replace("  locked", "  unlocked")
                    rows[-1] = "Unlocked: 3 of 12 feats held."
                    expected = expected[1:]
                elif variant == "omitted counter":
                    del record(save, HEART)["m_ItemConsumedCount"]
                    rows[7] = rows[7].replace("19 of", "0 of") + " (the profile leaves m_ItemConsumedCount out)"
                    wanted = change(HEART, "m_ItemConsumedCount", "(left out)", "23")
                    expected[5] = change(HEART, "m_ItemConsumedCount", "(left out)", "250")
                elif variant == "unknown":
                    fields(save)["m_Feat_NightWalkerSerialized"] = NestedJson({})
                    fields(save)["FeatSettingsData"] = NestedJson({"kept": Number("77.2500")})
                    rows.insert(-1, "Not known to this tool: m_Feat_NightWalkerSerialized, FeatSettingsData")
                else:
                    del save.slot["CompressedSizeBytes"]
                self.source.write_bytes(codec.encode_save(save))
                self.assertEqual(self.listing(), rows)
                single, _ = self.edited("set-feat", ["--feat", "StraightToHeart", "--to", "23"], [wanted])
                bulk, out = self.edited("unlock-feats", [], expected)
                if variant == "missing flags":
                    self.assertIn("MasterHunter, SettledMind, CelestialNavigator", out)
                    self.refused("set-feat", ["--feat", "MasterHunter", "--to", "yes"], "does not hold")
                elif variant == "omitted counter":
                    self.refused("set-feat", ["--feat", "StraightToHeart", "--to", "0"], "Nothing to change")
                    for result in (single, bulk):
                        self.assertEqual(next(iter(record(result, HEART))), "m_ItemConsumedCount")
                elif variant == "unknown":
                    for result in (single, bulk):
                        for key in ("m_Feat_NightWalkerSerialized", "FeatSettingsData"):
                            self.assertEqual(codec.render_json(fields(result)[key]),
                                             codec.render_json(fields(save)[key]))

    def test_unexpected_storage_is_listed_and_the_affected_edits_are_refused(self) -> None:
        for name, key, value in (
                ("BookSmarts", BOOK, {}), ("BookSmarts", BOOK, NestedJson({"m_HoursResearch": Number("7.0")})),
                ("ColdFusion", "m_Feat_ColdFusionSerialized", NestedJson({"m_ElapsedDays": Number("7")})),
                ("StraightToHeart", HEART, NestedJson({"m_ItemConsumedAccumulator": "several"})),
                ("MasterHunter", FLAG, False), ("MasterHunter", FLAG, "unknown")):
            with self.subTest(feat=name, value=value):
                save = codec.decode_save(self.original)
                fields(save)[key] = value
                self.source.write_bytes(codec.encode_save(save))
                rows = self.listing()
                self.assertTrue(any(name in row and "not stored" in row for row in rows))
                self.assertIn(LISTING[3], rows)
                self.refused("set-feat", ["--feat", name, "--to", "unlocked"], "not stored")
                self.refused("unlock-feats", [], "not stored")

    def test_save_other_file_unread_documents_and_bad_compression(self) -> None:
        for data, why in ((codec.encode_save(DecodedSave({"m_Dict": {"global": {}}})), "tld_save_edit.py"),
                          (codec.encode_save(DecodedSave({"m_Dict": {}})), ROOT), (b"broken", "decode")):
            with self.subTest(reason=why):
                self.source.write_bytes(data)
                code, _, err = self.run_tool("feats")
                self.assertEqual(code, 1)
                self.assertIn(why, err)
                self.refused("unlock-feats", [], why)
        save = codec.decode_save(self.original)
        save.slot["m_ViewedNotifications"] = [NestedJson({"extra": '{"unread": 7}'})]
        self.source.write_bytes(codec.encode_save(save))
        self.refused("set-feat", ["--feat", "BookSmarts", "--to", "8"], "m_ViewedNotifications[0] > extra")
        self.refused("unlock-feats", [], "nested document")
        text = codec.lzf_decompress(self.original)
        self.source.write_bytes(b"".join(bytes([len(text[i:i + 32]) - 1]) + text[i:i + 32]
                                         for i in range(0, len(text), 32)))
        self.refused("unlock-feats", [], "exact rebuild")

    def test_output_exists_or_has_a_live_name(self) -> None:
        self.out.write_bytes(b"keep this")
        code, _, err = self.run_tool("unlock-feats", "--out", str(self.out))
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)
        self.assertEqual(self.out.read_bytes(), b"keep this")
        self.out = self.out.with_name("profile_survival.710")
        self.refused("unlock-feats", [], "named like a live profile")

    def test_proof_catches_an_unasked_change_before_writing(self) -> None:
        encode = codec.encode_save

        def broken(save: DecodedSave) -> bytes:
            if fields(save)[FLAG] == "true":
                save.slot["m_NumGamesPlayed"] = Number("87")
            return encode(save)

        with mock.patch.object(codec, "encode_save", broken):
            self.refused("set-feat", ["--feat", "MasterHunter", "--to", "yes"], "safety check failed")
            self.refused("unlock-feats", [], "safety check failed")

    def test_proof_catches_an_omitted_counter_put_back_in_the_wrong_place(self) -> None:
        save = codec.decode_save(self.original)
        del record(save, HEART)["m_ItemConsumedCount"]
        self.source.write_bytes(codec.encode_save(save))
        encode = codec.encode_save

        def misplaced(value: DecodedSave) -> bytes:
            held = record(value, HEART)
            if "m_ItemConsumedCount" in held:
                held["m_ItemConsumedCount"] = held.pop("m_ItemConsumedCount")
            return encode(value)

        with mock.patch.object(codec, "encode_save", misplaced):
            self.refused("unlock-feats", [], "safety check failed")
