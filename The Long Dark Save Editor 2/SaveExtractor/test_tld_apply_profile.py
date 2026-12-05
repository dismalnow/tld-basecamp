"""Putting an invented profile in place inside a temporary example folder."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from typing import Tuple
from unittest import mock

import tld_example_save as example
import tld_profile as profile
import tld_save_apply as apply
import tld_save_codec as codec
from test_tld_profile import BOOK, FLAG, HEART, PROFILE, ROOT, fields, record
from tld_save_codec import DecodedSave, NestedJson, Number
from tld_save_edit import differences

NOW = datetime(2031, 4, 8, 11, 23, 42)


class ApplyProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.live = self.root / "survival" / PROFILE
        self.live.parent.mkdir()
        self.edited = self.root / "profile.edited"
        self.backups = self.root / "backups"
        self.original = example.example_profile()
        self.live.write_bytes(self.original)
        self.changed = profile.set_feat(self.original, "MasterHunter", "yes").data
        self.edited.write_bytes(self.changed)
        self.processes = mock.patch.object(apply, "running_process_names", return_value=["other.exe"]).start()
        self.addCleanup(mock.patch.stopall)

    def run_command(self, command: str, *args: str) -> Tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = apply.main([command, str(self.live), "--backup-dir", str(self.backups), *args])
        return code, out.getvalue(), err.getvalue()

    def test_name_and_dry_run_with_a_different_build_number_inside(self) -> None:
        self.assertIsNotNone(codec.PROFILE_NAME.fullmatch(self.live.name))
        self.assertNotEqual(codec.decode_save(self.original).slot["m_Changelist"], Number("189457"))
        for bad in ("profile_survival", "profile_survival.12x", "profile_survival.", "profile_survivalx24"):
            self.assertIsNone(codec.PROFILE_NAME.fullmatch(bad))
        code, out, err = self.run_command("apply", "--from", str(self.edited), "--dry-run")
        self.assertEqual((code, err), (0, ""), err)
        self.assertIn("a profile does not record", out)
        self.assertIn(f'{ROOT} > {FLAG}: "false" -> "true"', out)
        self.assertNotIn("inventory", out)
        self.assertNotIn("last saved by the game at", out)
        self.assertIn("Dry run:", out)
        self.assertEqual(self.live.read_bytes(), self.original)
        self.assertFalse(self.backups.exists())
        self.live = self.live.with_name("profile.txt")
        for command in ("apply", "restore", "backups"):
            self.live.write_bytes(self.original)
            args = ("--from", str(self.edited)) if command != "backups" else ()
            code, _, err = self.run_command(command, *args)
            self.assertEqual(code, 1)
            self.assertIn("sandbox1", err)
            self.assertIn("profile_survival.", err)

    def test_plan_lists_all_twelve_paths_including_a_counter_put_in(self) -> None:
        save = codec.decode_save(self.original)
        record(save, "m_Feat_ColdFusionSerialized")["m_ElapsedDays"] = Number("1.25")
        record(save, "m_Feat_ExpertTrappererialized")["m_RabbitSnaredCount"] = Number("4")
        del record(save, HEART)["m_ItemConsumedCount"]
        self.live.write_bytes(codec.encode_save(save))
        data = profile.unlock_feats(self.live.read_bytes()).data
        self.edited.write_bytes(data)
        plan = apply.plan_apply(self.live, self.edited, self.backups)
        wanted = tuple(differences(save.slot, codec.decode_save(data).slot, each_field=True))
        self.assertEqual((plan.removed, plan.added, plan.changes), ((), (), wanted))
        self.assertEqual(len(wanted), 12)
        code, out, err = self.run_command("apply", "--from", str(self.edited), "--dry-run")
        self.assertEqual((code, err), (0, ""), err)
        for path, old, new in wanted:
            self.assertIn(f"{path}: {old} -> {new}", out)
        self.assertIn("m_ItemConsumedCount: (left out) -> 250", out)

    def test_apply_list_restore_and_restore_missing_profile(self) -> None:
        code, out, err = self.run_command("apply", "--from", str(self.edited))
        self.assertEqual((code, err), (0, ""), err)
        self.assertIn("the edited profile", out)
        backups = apply.list_backups(PROFILE, self.backups)
        self.assertEqual(len(backups), 1)
        first = backups[0]
        self.assertIsNone(first.saved_at)
        self.assertEqual(first.path.read_bytes(), self.original)
        self.assertEqual(self.live.read_bytes(), self.changed)
        self.assertEqual(list(self.live.parent.iterdir()), [self.live])
        code, out, err = self.run_command("backups")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(first.path.name, out)
        self.assertIn("profile does not record", out)
        self.assertNotIn("not readable", out)
        for dry in (True, False):
            args = ["--from", str(first.path)] + (["--dry-run"] if dry else [])
            code, out, err = self.run_command("restore", *args)
            self.assertEqual((code, err), (0, ""), err)
            self.assertIn("profile does not record", out)
            self.assertEqual(self.live.read_bytes(), self.changed if dry else self.original)
        backups = apply.list_backups(PROFILE, self.backups)
        self.assertEqual([entry.path.read_bytes() for entry in backups], [self.changed, self.original])
        self.live.unlink()
        code, _, err = self.run_command("restore", "--from", str(first.path))
        self.assertEqual((code, err), (0, ""), err)
        self.assertEqual(self.live.read_bytes(), self.original)
        self.assertEqual(len(apply.list_backups(PROFILE, self.backups)), 2)

    def test_refuse_mixed_contents_under_either_name(self) -> None:
        game = codec.encode_save(DecodedSave({"m_InternalName": "sandbox4", "m_Dict": {"global": {}}}))
        backup = self.root / (PROFILE + ".backup-20310408-112342")
        for name, live, proposed, reason in (
                (PROFILE, self.original, game, "holds a save"),
                (PROFILE, game, self.changed, "holds a save"),
                ("sandbox4", game, self.changed, "holds a profile"),
                ("sandbox4", self.original, game, "holds a profile")):
            with self.subTest(name=name, reason=reason):
                self.live = self.live.with_name(name)
                self.live.write_bytes(live)
                self.edited.write_bytes(proposed)
                backup.write_bytes(proposed)
                for source, plan in ((self.edited, apply.plan_apply), (backup, apply.plan_restore)):
                    with self.assertRaisesRegex(apply.ApplyError, reason):
                        plan(self.live, source, self.backups)
                    self.assertEqual(self.live.read_bytes(), live)
                    self.assertFalse(self.backups.exists())

    def test_unrelated_and_impossible_changes_name_the_field(self) -> None:
        for where in ("m_ItemConsumedAccumulator", "CompressedSizeBytes", "m_NumGamesPlayed",
                      "FeatSettingsData", "m_ViewedNotifications", "m_HoursResearch", FLAG):
            with self.subTest(field=where):
                save = codec.decode_save(self.changed)
                if where == "m_ItemConsumedAccumulator":
                    record(save, HEART)[where] = Number("0.017")
                elif where == "FeatSettingsData":
                    fields(save)[where] = NestedJson({})
                elif where == "m_ViewedNotifications":
                    save.slot[where] = ["AnotherNotice"]
                elif where == "m_HoursResearch":
                    record(save, BOOK)[where] = Number("251")
                elif where == FLAG:
                    fields(save)[FLAG] = True
                else:
                    save.slot[where] = Number("331")
                self.edited.write_bytes(codec.encode_save(save))
                code, _, err = self.run_command("apply", "--from", str(self.edited))
                self.assertEqual(code, 1)
                self.assertIn(where, err)
                self.assertIn("Make the edit again", err)
                self.assertEqual(self.live.read_bytes(), self.original)
                self.assertFalse(self.backups.exists())

    def test_refuse_counter_removal_misplaced_insertion_and_a_field_with_a_similar_path(self) -> None:
        counter = "m_ItemConsumedCount"
        save = codec.decode_save(self.original)
        del record(save, HEART)[counter]
        missing = codec.encode_save(save)
        record(save, HEART)[counter] = Number("31")
        misplaced = codec.encode_save(save)
        save = codec.decode_save(self.original)
        deceptive = f"{ROOT} > {BOOK} > m_HoursResearch"
        save.slot[deceptive] = Number("27")
        for live, proposed, path in ((self.original, missing, counter), (missing, misplaced, HEART),
                                     (self.original, codec.encode_save(save), deceptive)):
            with self.subTest(path=path):
                self.live.write_bytes(live)
                self.edited.write_bytes(proposed)
                with self.assertRaisesRegex(apply.ApplyError, path):
                    apply.plan_apply(self.live, self.edited, self.backups)
                self.assertFalse(self.backups.exists())

    def test_backup_identity_same_content_game_running_and_folder_rules(self) -> None:
        for name in ("profile.edited", "profile_survival.710.backup-20310408-112342",
                     PROFILE + ".backup-other", PROFILE + ".backup-20310408-112342.extra"):
            backup = self.root / name
            backup.write_bytes(self.changed)
            with self.subTest(backup=name), self.assertRaisesRegex(apply.ApplyError, "which build"):
                apply.plan_restore(self.live, backup, self.backups)
        backup = self.root / (PROFILE + ".backup-20310408-112342-2")
        backup.write_bytes(self.original)
        with self.assertRaisesRegex(apply.ApplyError, "already holds exactly"):
            apply.plan_restore(self.live, backup, self.backups)
        self.edited.write_bytes(self.original)
        with self.assertRaisesRegex(apply.ApplyError, "holds exactly"):
            apply.plan_apply(self.live, self.edited, self.backups)
        self.edited.write_bytes(self.changed)
        with self.assertRaisesRegex(apply.ApplyError, "inside"):
            apply.plan_apply(self.live, self.edited, self.live.parent / "backups")
        self.processes.return_value = ["tld.exe"]
        for source, plan in ((self.edited, apply.plan_apply), (backup, apply.plan_restore)):
            with self.assertRaisesRegex(apply.ApplyError, "game is running"):
                plan(self.live, source, self.backups)
        self.assertEqual(self.live.read_bytes(), self.original)
        self.assertFalse(self.backups.exists())

    def test_no_replacement_when_rebuild_or_backup_verification_fails(self) -> None:
        backup = self.root / (PROFILE + ".backup-20310408-112342")
        text = codec.lzf_decompress(self.changed)
        other = b"".join(bytes([len(text[i:i + 32]) - 1]) + text[i:i + 32] for i in range(0, len(text), 32))
        for source, plan in ((self.edited, apply.plan_apply), (backup, apply.plan_restore)):
            source.write_bytes(other)
            with self.assertRaisesRegex(apply.ApplyError, "exact rebuild"):
                plan(self.live, source, self.backups)
        self.edited.write_bytes(self.changed)
        plan = apply.plan_apply(self.live, self.edited, self.backups, now=NOW)
        read = Path.read_bytes

        def corrupt(path: Path) -> bytes:
            return b"short backup" if path == plan.backup else read(path)

        with mock.patch.object(Path, "read_bytes", corrupt), self.assertRaisesRegex(apply.ApplyError, "backup"):
            apply.carry_out(plan)
        self.assertEqual(self.live.read_bytes(), self.original)
        self.assertEqual(list(self.backups.iterdir()), [])

    def test_last_apply_and_restore_protect_a_profile_but_a_game_write_starts_again(self) -> None:
        first = apply.plan_apply(self.live, self.edited, self.backups, now=NOW)
        apply.carry_out(first)
        stale = profile.set_feat(self.original, "BookSmarts", "42").data
        self.edited.write_bytes(stale)
        with self.assertRaisesRegex(apply.ApplyError, "last change"):
            apply.plan_apply(self.live, self.edited, self.backups)
        allowed = apply.plan_apply(self.live, self.edited, self.backups, allow_undo=True)
        self.assertIn(FLAG, allowed.undone or "")
        self.assertEqual(allowed.last_change_backup, first.backup)
        self.edited.write_bytes(profile.set_feat(self.changed, "BookSmarts", "42").data)
        kept = apply.plan_apply(self.live, self.edited, self.backups)
        self.assertEqual(kept.last_change_backup, first.backup)
        assert first.backup is not None
        apply.carry_out(apply.plan_restore(self.live, first.backup, self.backups, now=NOW))
        self.edited.write_bytes(self.changed)
        with self.assertRaisesRegex(apply.ApplyError, "last change"):
            apply.plan_apply(self.live, self.edited, self.backups)
        newer = codec.decode_save(self.original)
        record(newer, HEART)["m_ItemConsumedAccumulator"] = Number("0.628")
        self.live.write_bytes(codec.encode_save(newer))
        self.edited.write_bytes(profile.set_feat(self.live.read_bytes(), "MasterHunter", "yes").data)
        self.assertIsNone(apply.plan_apply(self.live, self.edited, self.backups).last_change_backup)
