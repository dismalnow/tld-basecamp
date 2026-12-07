"""Put edits and backups of invented survival settings in place in a temporary folder."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple
from unittest import mock

import tld_example_save as example
import tld_save_apply as apply
import tld_save_codec as codec
import tld_settings as settings
from test_tld_settings import KEYBOARD, MOUSE, NAME, QUALITY
from tld_save_codec import NestedJson, Number


NOW = datetime(2032, 4, 15, 9, 15)
STAMP = "2031-07-19 14:37 UTC"


class ApplySettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.live = self.root / "survival" / NAME
        self.live.parent.mkdir()
        self.original = example.example_settings()
        self.live.write_bytes(self.original)
        self.edited = self.root / "settings.edited"
        self.backups = self.root / "backups"
        closed = mock.patch.object(apply, "running_process_names", return_value=["other.exe"])
        self.processes = closed.start()
        self.addCleanup(closed.stop)
        self.edited.write_bytes(self.change(self.original, "m_Units", "Metric"))

    def change(self, data: bytes, name: str, value: str, key: bool = False) -> bytes:
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            source, dest = Path(tmp, NAME), Path(tmp, "output.edited")
            source.write_bytes(data)
            args = ["set-key", str(source), "--action", name, "--key", value] if key else [
                "set-option", str(source), "--option", name, "--to", value]
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = settings.main([*args, "--out", str(dest)])
            self.assertEqual(code, 0, out.getvalue())
            return dest.read_bytes()

    def command(self, cmd: str, *args: str) -> Tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = apply.main([cmd, str(self.live), *args, "--backup-dir", str(self.backups)])
        return code, out.getvalue()

    def contents(self) -> Dict[Path, bytes]:
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def preview(self) -> str:
        before = self.contents()
        code, out = self.command("apply", "--from", str(self.edited), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertEqual(before, self.contents())
        self.assertIn("Dry run:", out)
        self.assertIn(STAMP, out)
        self.assertNotIn("Untested", out)
        return out

    def refuse(self, cmd: str, source: Path, *words: str) -> str:
        before = self.contents()
        code, out = self.command(cmd, "--from", str(source))
        self.assertEqual(code, 1, out)
        self.assertIn("Refused:", out)
        for word in words:
            self.assertIn(word.casefold(), out.casefold())
        self.assertEqual(before, self.contents())
        return out

    def test_plans_for_option_new_option_key_and_chained_edits(self) -> None:
        self.assertIn("m_Units: Imperial -> Metric", self.preview())
        first = self.change(self.original, "m_HudType", "Contextual")
        self.edited.write_bytes(first)
        note = "m_HudType: (live file leaves it out) -> Contextual"
        self.assertIn(note, self.preview())
        self.edited.write_bytes(self.change(self.original, "Journal", "Tab", key=True))
        self.assertIn("Journal: J -> Tab", self.preview())
        self.edited.write_bytes(self.change(first, "Journal", "Tab", key=True))
        out = self.preview()
        self.assertIn(note, out)
        self.assertIn("Journal: J -> Tab", out)
        self.assertIn("2 values differ", out)
        self.assertNotIn("<KeyboardMap", out)
        self.assertFalse(self.backups.exists())

    def test_all_changed_options_and_bindings_are_listed(self) -> None:
        data = self.original
        switches = ("m_ShowFrametime m_InvertY m_InvertX m_LockMouseToScreen m_EnableGamepad "
                    "m_WolfMeterEnabled m_ShowStoryPlayerPosition m_ReduceCameraMotion m_LargeSubtitles "
                    "m_SwearFilterEnabled m_MisophoniaFilterEnabled").split()
        for name in reversed(switches):
            data = self.change(data, name, "yes")
        data = self.change(data, "m_SSAO", "Ultra")
        data = self.change(data, "Journal", "Tab", key=True)
        data = self.change(data, "Inventory", "F12", key=True)
        self.edited.write_bytes(data)
        out = self.preview()
        self.assertIn("14 values differ", out)
        for name in switches:
            self.assertIn(f"{name}: (live file leaves it out) -> yes", out)
        self.assertIn(QUALITY + " > m_QualityCustom > m_SSAO: Low -> Ultra", out)
        self.assertIn("Inventory: Tab -> F12", out)
        self.assertIn("Journal: J -> Tab", out)

    def test_apply_backups_restore_and_missing_live_file(self) -> None:
        self.preview()
        code, out = self.command("apply", "--from", str(self.edited))
        self.assertEqual(code, 0, out)
        # The game loaded settings that apply had put in place, so neither command carries a warning.
        self.assertNotIn("Untested", out)
        backups = apply.list_backups(NAME, self.backups)
        self.assertEqual(len(backups), 1)
        backup = backups[0].path
        self.assertEqual(backups[0].saved_at, STAMP)
        self.assertRegex(backup.name, r"^settings_survival\.189457\.backup-[0-9]{8}-[0-9]{6}$")
        self.assertEqual(backup.read_bytes(), self.original)
        self.assertEqual(self.live.read_bytes(), self.edited.read_bytes())
        self.assertEqual(list(self.live.parent.iterdir()), [self.live])
        self.assertEqual(self.command("backups")[0], 0)
        listing = self.command("backups")[1]
        self.assertIn(backup.name, listing)
        self.assertIn(STAMP, listing)
        before = self.contents()
        code, out = self.command("restore", "--from", str(backup), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertNotIn("Untested", out)
        self.assertEqual(self.contents(), before)
        code, out = self.command("restore", "--from", str(backup))
        self.assertEqual(code, 0, out)
        self.assertNotIn("Untested", out)
        self.assertEqual(self.live.read_bytes(), self.original)
        self.assertEqual([b.path.read_bytes() for b in apply.list_backups(NAME, self.backups)],
                         [self.edited.read_bytes(), self.original])
        self.live.unlink()
        code, out = self.command("restore", "--from", str(backup))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.live.read_bytes(), self.original)
        self.assertEqual(len(apply.list_backups(NAME, self.backups)), 2)

    def test_three_name_forms_and_mixed_file_kinds(self) -> None:
        game = example.example_saves()["sandbox1"]
        profile = example.example_profile()
        for name, right, wrong, actual, required in (
                (NAME, self.original, game, "is a save with entries", "requires survival settings"),
                (NAME, self.original, profile, "is a survival profile", "requires survival settings"),
                ("sandbox1", game, self.original, "holds survival settings", "requires a save"),
                ("profile_survival.71", profile, self.original,
                 "holds survival settings", "requires a profile")):
            self.live = self.live.with_name(name)
            backup = self.root / (name + ".backup-20320415-091500")
            for current, proposed in ((right, wrong), (wrong, right)):
                self.live.write_bytes(current)
                self.edited.write_bytes(proposed)
                backup.write_bytes(proposed)
                for cmd, source in (("apply", self.edited), ("restore", backup)):
                    with self.subTest(name=name, cmd=cmd, wrong_live=current == wrong):
                        self.refuse(cmd, source, actual, required)
        self.live = self.live.with_name("settings.edited")
        self.live.write_bytes(self.original)
        for cmd in ("apply", "restore", "backups"):
            args = ("--from", str(self.edited)) if cmd != "backups" else ()
            code, out = self.command(cmd, *args)
            self.assertEqual(code, 1)
            for form in ("sandbox1", "profile_survival.", "settings_survival."):
                self.assertIn(form, out)

    def test_forbidden_field_changes_and_token_privacy(self) -> None:
        base = codec.decode_save(self.original)
        secret = "invented-token-fern"
        base.slot["m_SteamCloudToken"] = secret
        base.slot["m_OlderOption"] = Number("64.5")
        self.live.write_bytes(codec.encode_save(base))
        for field, value in (("m_LastValidUtcTicks", Number("640999990000000000")),
                             ("CompressedSizeBytes", Number("2417")), ("m_Language", "Invented language"),
                             ("m_OlderOption", Number("32.25")), ("m_SteamCloudToken", secret + "-other"),
                             ("m_HudSize", Number("9")), ("m_Units", "Furlongs"),
                             ("m_FieldOfView", Number("82.700")), ("m_Version", Number("18")),
                             ("m_Resolution > width", Number("732"))):
            with self.subTest(field=field):
                proposed = codec.decode_save(self.live.read_bytes())
                proposed.slot[field] = value
                self.edited.write_bytes(codec.encode_save(proposed))
                out = self.refuse("apply", self.edited, field, "make the edit again")
                self.assertNotIn(secret, out)
        self.edited.write_bytes(self.change(self.live.read_bytes(), "m_MasterVolume", "0.63"))
        self.assertNotIn(secret, self.preview())

    def test_removed_fields_wrong_order_and_whole_new_records(self) -> None:
        for field, fault in (("m_Units", "removed"), ("m_Units", "moved"), ("m_HudType", "misplaced"),
                             ("m_Resolution", "whole record"), (QUALITY, "whole record")):
            with self.subTest(field=field, fault=fault):
                live = codec.decode_save(self.original)
                other = codec.decode_save(self.original)
                if fault == "removed":
                    del other.slot[field]
                elif fault == "moved":
                    other.slot[field] = other.slot.pop(field)
                elif fault == "misplaced":
                    other.slot[field] = "Contextual"
                else:
                    del live.slot[field]
                self.live.write_bytes(codec.encode_save(live))
                self.edited.write_bytes(codec.encode_save(other))
                self.refuse("apply", self.edited, field, "make the edit again")
        before = codec.decode_save(self.original)
        before.slot["old"] = NestedJson({"note": '{"a": 6}'})
        self.live.write_bytes(codec.encode_save(before))
        before.slot["m_Units"] = "Metric"
        self.edited.write_bytes(codec.encode_save(before))
        self.refuse("apply", self.edited, "old > note", "make the edit again")

    def test_mouse_and_keyboard_differences_outside_a_real_key_change(self) -> None:
        base = codec.decode_save(self.original)
        xml = base.slot[KEYBOARD][0]
        row = xml[xml.index("<ActionElementMap>"):xml.index("</ActionElementMap>") + len("</ActionElementMap>")]
        for field, text, detail in (
                (MOUSE, base.slot[MOUSE][0].replace("<name>", "<name> "), MOUSE),
                (KEYBOARD, xml.replace(">false</invert>", ">true</invert>", 1), "invert"),
                (KEYBOARD, xml.replace("</buttonMaps>", row + "</buttonMaps>"), "binding"),
                (KEYBOARD, xml.replace("<buttonMaps>", "<buttonMaps>\n"), "text"),
                (KEYBOARD, xml.replace("<actionId>52<", "<actionId>53<"), "actionId"),
                (KEYBOARD, xml.replace(">119</keyboardKeyCode>", ">98</keyboardKeyCode>"), "key"),
                (KEYBOARD, xml.replace(">23</elementIdentifierId>", ">2</elementIdentifierId>"), "key"),
                (KEYBOARD, xml.replace("<layoutId>1<", "<layoutId>4<"), "map")):
            with self.subTest(detail=detail):
                proposed = codec.decode_save(self.original)
                proposed.slot[field] = [text]
                self.edited.write_bytes(codec.encode_save(proposed))
                self.refuse("apply", self.edited, field, detail, "make the edit again")

    def test_restore_name_same_content_rebuild_and_backup_directory(self) -> None:
        for name in ("settings.edited", "settings_survival.8.backup-20320415-091500", NAME + ".backup-other"):
            wrong = self.root / name
            wrong.write_bytes(self.edited.read_bytes())
            self.refuse("restore", wrong, "choose a backup", NAME)
        backup = self.root / (NAME + ".backup-20320415-091500")
        backup.write_bytes(self.original)
        self.refuse("restore", backup, "already holds exactly")
        self.edited.write_bytes(self.original)
        self.refuse("apply", self.edited, "holds exactly")
        content = codec.lzf_decompress(self.original)
        literals = b"".join(bytes([len(content[i:i + 32]) - 1]) + content[i:i + 32]
                            for i in range(0, len(content), 32))
        for cmd, source in (("restore", backup), ("apply", self.edited)):
            source.write_bytes(literals)
            self.refuse(cmd, source, "exact rebuild")
            source.write_bytes(self.change(self.original, "m_FieldOfView", "73.25"))
            self.live.write_bytes(literals)
            self.refuse(cmd, source, "exact rebuild")
            self.live.write_bytes(self.original)
        self.backups = self.live.parent / "inside"
        for cmd, source in (("restore", backup), ("apply", self.edited)):
            self.refuse(cmd, source, "backup folder", "inside")

    def test_game_running_and_failed_backup_readback(self) -> None:
        for cmd in ("restore", "apply"):
            self.processes.return_value = ["tld.exe"]
            self.refuse(cmd, self.edited, "game is running")
        self.processes.return_value = ["other.exe"]
        plan = apply.plan_apply(self.live, self.edited, self.backups, now=NOW)
        read = Path.read_bytes

        def damaged(path: Path) -> bytes:
            return b"short copy" if path == plan.backup else read(path)

        with mock.patch.object(Path, "read_bytes", damaged), self.assertRaisesRegex(apply.ApplyError, "backup"):
            apply.carry_out(plan)
        self.assertEqual(self.live.read_bytes(), self.original)
        self.assertEqual(list(self.backups.iterdir()), [])

    def test_last_apply_or_restore_and_a_new_game_write(self) -> None:
        changed = self.change(self.original, "m_SendTelemetryData", "no")
        self.edited.write_bytes(changed)
        first = apply.plan_apply(self.live, self.edited, self.backups, now=NOW)
        apply.carry_out(first)
        assert first.backup is not None
        undo = apply.plan_restore(self.live, first.backup, self.backups, now=NOW)
        apply.carry_out(undo)
        self.refuse("apply", self.edited, "last change", "m_SendTelemetryData", "--allow-undo")
        allowed = apply.plan_apply(self.live, self.edited, self.backups, allow_undo=True)
        self.assertEqual(allowed.last_change_backup, undo.backup)
        self.assertIn("m_SendTelemetryData", allowed.undone or "")
        self.edited.write_bytes(self.change(self.original, "width", "1792"))
        kept = apply.plan_apply(self.live, self.edited, self.backups)
        self.assertEqual(kept.last_change_backup, undo.backup)
        self.assertIsNone(kept.undone)
        fresh = codec.decode_save(self.original)
        fresh.slot["m_LastValidUtcTicks"] = Number("640999880000000000")
        self.live.write_bytes(codec.encode_save(fresh))
        self.edited.write_bytes(self.change(self.live.read_bytes(), "width", "1792"))
        self.assertIsNone(apply.plan_apply(self.live, self.edited, self.backups).last_change_backup)

    def test_partial_undo_among_different_bindings_in_one_map(self) -> None:
        first = self.change(self.original, "Journal", "Tab", key=True)
        second = self.change(first, "Inventory", "F12", key=True)
        self.edited.write_bytes(second)
        apply.carry_out(apply.plan_apply(self.live, self.edited, self.backups, now=NOW))
        self.edited.write_bytes(self.change(first, "Sprint", "F3", key=True))
        self.refuse("apply", self.edited, "last change", "Inventory", "--allow-undo")
        allowed = apply.plan_apply(self.live, self.edited, self.backups, allow_undo=True)
        self.assertIn("Inventory", allowed.undone or "")
        self.edited.write_bytes(self.change(second, "Inventory", "A", key=True))
        self.assertIsNone(apply.plan_apply(self.live, self.edited, self.backups).undone)


if __name__ == "__main__":
    unittest.main()
