"""The feats enabled in one game, using invented saves."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Sequence, Tuple, cast
from unittest import mock

import tld_example_save as example
import tld_save_codec as codec
import tld_save_edit as edit
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number

MANAGER = "m_FeatsEnabledSerialized"
ENABLED = "m_FeatsEnabledThisSandbox"
LIST_PATH = f"m_Dict > global > {MANAGER} > {ENABLED}"
NAMES = ("BookSmarts", "ColdFusion", "EfficientMachine", "FireMaster", "FreeRunner", "SnowWalker",
         "ExpertTrapper", "StraightToHeart", "BlizzardWalker", "MasterHunter", "SettledMind",
         "CelestialNavigator", "NightWalker")


def global_fields(save: DecodedSave) -> Dict[str, JsonValue]:
    return cast(Dict[str, JsonValue], save.entries["global"])


def enable(save: DecodedSave, names: Sequence[str]) -> None:
    global_fields(save)[MANAGER] = NestedJson({ENABLED: list(names)})


class GameFeatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.saves = example.example_saves()

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name, "sandbox1")
        self.out = Path(temp.name, "changed")
        self.source.write_bytes(self.saves["sandbox1"])

    def command(self, command: str, *args: str) -> Tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = edit.main([command, str(self.source), *args])
            except SystemExit as error:
                code = int(error.code)
        return code, out.getvalue(), err.getvalue()

    def test_list_the_two_examples_and_a_name_the_tool_does_not_know(self) -> None:
        for name, rows in (("sandbox1", ["Cold Fusion (ColdFusion)", "Expert Trapper (ExpertTrapper)",
                                         "2 feats in use in sandbox1."]),
                           ("sandbox2", ["This game uses no feats.", "0 feats in use in sandbox2."])):
            with self.subTest(save=name):
                self.source = self.source.with_name(name)
                self.source.write_bytes(self.saves[name])
                code, out, err = self.command("feats")
                self.assertEqual((code, err), (0, ""), err)
                self.assertEqual(out.splitlines(), rows)
        save = codec.decode_save(self.saves["sandbox2"])
        enable(save, ["NightWalker", "TrailEcho", "MasterHunter"])
        self.source.write_bytes(codec.encode_save(save))
        code, out, err = self.command("feats")
        self.assertEqual((code, err), (0, ""), err)
        self.assertEqual(out.splitlines(), ["Night Walker (NightWalker)", "TrailEcho (not known to this tool)",
                                            "Master Hunter (MasterHunter)", "3 feats in use in sandbox2."])

    def assert_edit(self, args: List[str], wanted: Sequence[str]) -> None:
        original = self.source.read_bytes()
        code, out, err = self.command("set-feats", *args, "--out", str(self.out))
        self.assertEqual((code, err), (0, ""), err)
        self.assertIn("Untested: no save changed by set-feats", out)
        self.assertIn("difficulty", out)
        self.assertIn("profile decides which feats are unlocked", out.lower())
        data = self.out.read_bytes()
        self.out.unlink()
        self.assertTrue(codec.verify_save(data).identical)
        before, after = codec.decode_save(original), codec.decode_save(data)
        doc = cast(NestedJson, global_fields(before)[MANAGER])
        held = cast(Dict[str, JsonValue], doc.value)
        self.assertEqual(list(edit.differences(before.slot, after.slot)),
                         list(edit.differences(held[ENABLED], list(wanted), LIST_PATH)))
        # Replacing just that one field in the original must reproduce the entire edited file.
        held[ENABLED] = list(wanted)
        self.assertEqual(codec.encode_save(before), data)
        left = json.loads(codec.lzf_decompress(original))["m_Dict"]
        right = json.loads(codec.lzf_decompress(data))["m_Dict"]
        self.assertEqual(list(left), list(right))
        self.assertEqual([key for key in left if left[key] != right[key]], ["global"])
        self.assertEqual(self.source.read_bytes(), original)

    def test_mixed_case_reorder_clear_and_all_thirteen_names(self) -> None:
        self.assert_edit(["--feats", "EXPERTtrapper", "coldfusion"], ["ExpertTrapper", "ColdFusion"])
        self.assert_edit(["--none"], [])
        self.source.write_bytes(self.saves["sandbox2"])
        self.assert_edit(["--feats", *(name.lower() for name in NAMES)], NAMES)

    def test_refuse_unknown_duplicate_and_unchanged_lists(self) -> None:
        for names, why in ((["FreRunner"], "Did you mean FreeRunner?"),
                           (["FreRunner"], ", ".join(NAMES)),
                           (["coldfusion", "ColdFusion"], "twice"),
                           (["coldfusion", "experttrapper"], "Nothing to change")):
            with self.subTest(names=names, reason=why):
                code, _, err = self.command("set-feats", "--feats", *names, "--out", str(self.out))
                self.assertEqual(code, 1)
                self.assertIn(why, err)
                self.assertFalse(self.out.exists())
        self.source.write_bytes(self.saves["sandbox2"])
        code, _, err = self.command("set-feats", "--none", "--out", str(self.out))
        self.assertEqual(code, 1)
        self.assertIn("Nothing to change", err)
        self.assertFalse(self.out.exists())

    def test_require_exactly_one_of_names_and_none(self) -> None:
        for args, why in (([], "required"), (["--feats", "BookSmarts", "--none"], "not allowed"),
                          (["--feats"], "at least one")):
            with self.subTest(args=args):
                code, _, err = self.command("set-feats", *args, "--out", str(self.out))
                self.assertEqual(code, 2)
                self.assertIn(why, err)
                self.assertIn("--feats", err)
                self.assertFalse(self.out.exists())

    def test_refuse_unexpected_list_storage(self) -> None:
        for value in (None, {ENABLED: []}, "words", NestedJson([]), NestedJson({}),
                      NestedJson({ENABLED: "ColdFusion"}), NestedJson({ENABLED: [Number("7")]})):
            with self.subTest(held=value):
                save = codec.decode_save(self.saves["sandbox1"])
                if value is None:
                    global_fields(save).pop(MANAGER, None)
                else:
                    global_fields(save)[MANAGER] = value
                self.source.write_bytes(codec.encode_save(save))
                for command, args in (("feats", []), ("set-feats", ["--none", "--out", str(self.out)])):
                    code, _, err = self.command(command, *args)
                    self.assertEqual(code, 1)
                    self.assertIn(ENABLED, err)
                    self.assertFalse(self.out.exists())

    def test_verify_exact_names_even_when_the_length_changes_and_detect_an_extra_edit(self) -> None:
        original = self.saves["sandbox2"]
        save = codec.decode_save(original)
        enable(save, [])
        self.source.write_bytes(codec.encode_save(save))
        encode = codec.encode_save
        for damage in ("different name", "another entry"):
            def broken(decoded: DecodedSave) -> bytes:
                doc = cast(NestedJson, global_fields(decoded)[MANAGER])
                held = cast(Dict[str, JsonValue], doc.value)
                if held[ENABLED] == ["BookSmarts"]:
                    if damage == "different name":
                        held[ENABLED] = ["NightWalker"]
                    else:
                        decoded.entries["boot"] = {"example": "changed"}
                return encode(decoded)

            with self.subTest(damage=damage), mock.patch.object(codec, "encode_save", broken):
                code, _, err = self.command("set-feats", "--feats", "BookSmarts", "--out", str(self.out))
                self.assertEqual(code, 1)
                self.assertIn("safety check failed", err)
                self.assertFalse(self.out.exists())
