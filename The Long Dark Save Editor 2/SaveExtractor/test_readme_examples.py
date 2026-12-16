r"""Tests that README.md shows what the tools print.

Run from this folder:
    python -m unittest test_readme_examples -v

GUIDE lists the commands in README.md for the invented files and the game's own pad maps.
The tests run them in guide order in a temporary folder that plays the home folder. They compare
what each command prints with the output README.md shows for it. So every output in the guide is what
the tools print for the example files or pad maps, and none comes from a save of a game that somebody played.

When a test here fails after a change to what a tool prints, its message holds the new output.
Put that into README.md in place of the old one.
"""

from __future__ import annotations

import contextlib
import difflib
import io
import os
import shlex
import shutil
import tempfile
import unittest
from datetime import datetime, tzinfo
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple
from unittest import mock

import tld_example_save as example
import tld_mod_keys as mod_keys
import tld_pad as pad
import tld_profile as profile
import tld_save_apply as apply
import tld_save_codec as codec
import tld_save_edit as edit
import tld_settings as settings
import tld_steam_layout as steam_layout
import tld_trader as trader

README = Path(__file__).with_name("README.md")
SHOWN_HOME = "C:\\Users\\you"       # how README.md writes the home folder
PATH_ENDS = '", '                   # where a path ends in a line that a tool prints
NO_GAME = ["explorer.exe", "python.exe"]
TOOLS: Dict[str, Callable[[Sequence[str]], int]] = {
    "tld_example_save.py": example.main,
    "tld_mod_keys.py": mod_keys.main,
    "tld_pad.py": pad.main,
    "tld_profile.py": profile.main,
    "tld_save_codec.py": codec.main,
    "tld_save_edit.py": edit.main,
    "tld_settings.py": settings.main,
    "tld_steam_layout.py": steam_layout.main,
    "tld_trader.py": trader.main,
    "tld_save_apply.py": apply.main,
}
# One output comes from running tld_game_names.py against the game's files, outside these steps.
FROM_THE_GAME = "Game version: 2.60 189457 S. Parts read: base, DLC01, DLC02."

ALL = "all"             # README.md shows everything the command prints
PART = "part"           # README.md shows some of the lines
LEFT_OUT = "Left out of this file"  # options --all repeats the stored values before this heading
TALKS = "Talks had:"    # report --talks repeats the full report before the talk names
NOTHING = "nothing"     # README.md shows the command without its output


class Step(NamedTuple):
    command: str                        # the line as README.md has it
    shows: str                          # how much of the output README.md shows
    clock: Optional[datetime] = None    # for apply and restore: the time that names the backup
    exit_code: int = 0


EDITED = '--out "$env:TEMP\\sandbox1.edited"'
PROFILE_OUT = '--out "$env:TEMP\\profile.edited"'
GUIDE: Tuple[Step, ...] = (
    # An example save to try the tools on
    Step('python tld_example_save.py "$env:TEMP\\tld-example"', ALL),
    Step("python tld_save_edit.py items $save", ALL),
    # Read a save, carried weight
    Step("python tld_save_edit.py weights $save", ALL),
    # Check that a save can be rebuilt exactly
    Step('python tld_save_codec.py verify "$env:TEMP\\tld-example"', ALL),
    Step("python tld_save_codec.py verify $save", NOTHING),
    # Change one value in the inventory
    Step("python tld_save_edit.py stacks $save", NOTHING),
    Step(f"python tld_save_edit.py set-count $save --item GEAR_WoodMatches --count 40 {EDITED}", ALL),
    Step(f"python tld_save_edit.py set-condition $save --item GEAR_WoolSweater --condition 100 {EDITED}", ALL),
    Step("python tld_save_edit.py liquids $save", ALL),
    Step(f"python tld_save_edit.py set-liters $save --item GEAR_WaterSupplyPotable --liters 2.5 {EDITED}", ALL),
    Step("python tld_save_edit.py foods $save", ALL),
    Step(f"python tld_save_edit.py set-calories $save --item GEAR_Crackers --calories 300 {EDITED}", ALL),
    Step("python tld_save_edit.py weapons $save", ALL),
    Step(f"python tld_save_edit.py set-rounds $save --item GEAR_Rifle --rounds 10 {EDITED}", ALL),
    Step(f"python tld_save_edit.py set-rounds $save --item GEAR_Camera --rounds 6 {EDITED}", NOTHING),
    Step("python tld_save_edit.py photos $save", ALL),
    Step(f"python tld_save_edit.py repair-all $save {EDITED}", ALL),
    Step(f"python tld_save_edit.py remove-item $save --item GEAR_Crackers {EDITED}", ALL),
    Step(f"python tld_save_edit.py copy-item $save --item GEAR_Crackers {EDITED}", ALL),
    Step("python tld_save_edit.py catalog --find lantern", ALL),
    Step(f'python tld_save_edit.py add-item $save --item "Storm Lantern" {EDITED}', ALL),
    Step("python tld_save_edit.py items $donor", ALL),
    Step(f'python tld_save_edit.py add-item $save --item "Storm Lantern" --from $donor {EDITED}', PART),
    Step("python tld_save_edit.py catalog", NOTHING),
    Step("python tld_save_edit.py catalog --find film", NOTHING),
    Step('python tld_save_edit.py build-records $save $donor --out "$env:TEMP\\my_records.jsonl"', ALL),
    Step('python tld_save_edit.py catalog --records "$env:TEMP\\my_records.jsonl"', NOTHING),
    # Change the player's condition and needs
    Step("python tld_save_edit.py player $save", ALL),
    Step("python tld_save_edit.py set-player $save --condition 100 --calories 2500 --hydration 100 --rest 100 "
         f"{EDITED}", ALL),
    Step(f"python tld_save_edit.py set-player $save --warmth 60 {EDITED}", PART),
    # Change the points of a skill
    Step("python tld_save_edit.py skills $save", ALL),
    Step(f"python tld_save_edit.py set-skill $save --skill cooking --points 150 {EDITED}", ALL),
    Step(f"python tld_save_edit.py set-skill $save --skill archery --points 40 {EDITED}", PART),
    # Cure afflictions
    Step("python tld_save_edit.py afflictions $save", ALL),
    Step(f"python tld_save_edit.py cure $save {EDITED}", ALL),
    # Move the character
    Step("python tld_save_edit.py position $save", ALL),
    Step(f"python tld_save_edit.py set-position $save --x 3.5 --y 0.0274658 --z -1.25 {EDITED}", ALL),
    # The Trader
    Step("python tld_trader.py report $donor", ALL),
    Step("python tld_trader.py report $donor --talks", TALKS),
    Step("python tld_trader.py report $save", ALL, exit_code=1),
    Step('python tld_save_edit.py set-trust $donor --trust 150 --out "$env:TEMP\\sandbox2.edited"', ALL),
    # Feats in the profile
    Step("python tld_profile.py feats $profileFile", ALL),
    Step(f"python tld_profile.py set-feat $profileFile --feat FireMaster --to 73 {PROFILE_OUT}", ALL),
    Step(f"python tld_profile.py set-feat $profileFile --feat MasterHunter --to yes {PROFILE_OUT}", ALL),
    Step(f"python tld_profile.py unlock-feats $profileFile {PROFILE_OUT}", ALL),
    # The feats a game uses
    Step("python tld_save_edit.py feats $save", ALL),
    Step("python tld_save_edit.py feats $donor", ALL),
    Step(f"python tld_save_edit.py set-feats $save --feats freerunner NightWalker {EDITED}", ALL),
    Step(f"python tld_save_edit.py set-feats $save --none {EDITED}", ALL),
    # The game's settings
    Step("python tld_settings.py options $settingsFile", ALL),
    Step("python tld_settings.py options $settingsFile --all", LEFT_OUT),
    Step("python tld_settings.py keys $settingsFile", ALL),
    Step("python tld_settings.py keys $settingsFile --by-key", ALL),
    Step("python tld_settings.py keys $settingsFile --all", NOTHING),
    Step("python tld_settings.py keys $settingsFile --raw", NOTHING),
    Step('python tld_settings.py set-option $settingsFile --option m_HudType --to AlwaysOn '
         '--out "$env:TEMP\\option.edited"', ALL),
    Step('python tld_settings.py set-key $settingsFile --action Journal --key Tab '
         '--out "$env:TEMP\\key.edited"', ALL),
    # The mods' keys
    Step('python tld_mod_keys.py keys "$env:TEMP\\tld-example\\TheLongDark"', ALL),
    Step('python tld_mod_keys.py keys "$env:TEMP\\tld-example\\TheLongDark" --settings $settingsFile', ALL),
    Step('python tld_mod_keys.py layout "$env:TEMP\\tld-example\\keypad.json" '
         '"$env:TEMP\\tld-example\\TheLongDark" --settings $settingsFile', ALL),
    # The game's own layout for a pad
    Step("python tld_pad.py layout", ALL),
    Step("python tld_pad.py layout xbox --by-action", NOTHING),
    # The layouts that Steam keeps
    Step('python tld_steam_layout.py show "$env:TEMP\\tld-example\\steam-layout.vdf"', ALL),
    Step('python tld_steam_layout.py show "$env:TEMP\\tld-example\\steam-layout.vdf" '
         '--set Menu --by-action', ALL),
    Step('python tld_steam_layout.py find "$env:TEMP\\tld-example\\Steam"', ALL),
    # Put an edited save in place, or put a backup back
    Step(f"python tld_save_edit.py set-count $save --item GEAR_WoodMatches --count 50 {EDITED}", NOTHING),
    Step('python tld_save_apply.py apply $save --from "$env:TEMP\\sandbox1.edited"', ALL,
         datetime(2026, 1, 10, 10, 15, 0)),
    Step("python tld_save_edit.py set-condition $save --item GEAR_Hatchet --condition 100 "
         '--out "$env:TEMP\\sandbox1.second"', NOTHING),
    Step('python tld_save_apply.py apply $save --from "$env:TEMP\\sandbox1.second" --dry-run', PART,
         datetime(2026, 1, 10, 10, 17, 0)),
    Step("python tld_save_edit.py set-count $save --item GEAR_WoodMatches --count 23 "
         '--out "$env:TEMP\\sandbox1.undo"', NOTHING),
    Step('python tld_save_apply.py apply $save --from "$env:TEMP\\sandbox1.undo" --dry-run --allow-undo', PART,
         datetime(2026, 1, 10, 10, 18, 0)),
    Step("python tld_save_apply.py backups $save", ALL),
    Step("python tld_save_apply.py restore $save "
         '--from "$HOME\\TLD-save-backups\\sandbox1.backup-20260110-101500"', ALL,
         datetime(2026, 1, 10, 10, 20, 0)),
    # Put an edited survival profile in place
    Step('python tld_save_apply.py apply $profileFile --from "$env:TEMP\\profile.edited" --dry-run', ALL,
         datetime(2031, 4, 8, 11, 23, 42)),
    Step('python tld_save_apply.py apply $profileFile --from "$env:TEMP\\profile.edited"', NOTHING,
         datetime(2031, 4, 8, 11, 23, 42)),
    Step("python tld_save_apply.py backups $profileFile", NOTHING),
    Step("python tld_save_apply.py restore $profileFile --from $profileBackup", NOTHING,
         datetime(2031, 4, 8, 11, 25, 10)),
    # Put edited survival settings in place
    Step('python tld_save_apply.py apply $settingsFile --from "$env:TEMP\\key.edited" --dry-run', ALL,
         datetime(2032, 4, 15, 9, 15)),
    Step('python tld_save_apply.py apply $settingsFile --from "$env:TEMP\\key.edited"', NOTHING,
         datetime(2032, 4, 15, 9, 15)),
    Step("python tld_save_apply.py backups $settingsFile", NOTHING),
    Step("python tld_save_apply.py restore $settingsFile --from $settingsBackup", NOTHING,
         datetime(2032, 4, 15, 9, 20)),
    # Several edits, then one apply
    Step("python tld_save_edit.py set-liters $save --item GEAR_WaterSupplyPotable --liters 2.5 "
         '--out "$env:TEMP\\sandbox1.step1"', NOTHING),
    Step('python tld_save_edit.py copy-item "$env:TEMP\\sandbox1.step1" --item GEAR_Crackers '
         '--out "$env:TEMP\\sandbox1.step2"', NOTHING),
    Step('python tld_save_edit.py remove-item "$env:TEMP\\sandbox1.step2" --item GEAR_BirchbarkTea '
         '--out "$env:TEMP\\sandbox1.step3"', NOTHING),
    Step('python tld_save_apply.py apply $save --from "$env:TEMP\\sandbox1.step3" --dry-run', ALL,
         datetime(2026, 1, 10, 10, 30, 0)),
)


class StandingClock(datetime):
    """A clock that shows the time a step names, so that a backup gets the name README.md shows."""

    moment = datetime(2026, 1, 10, 10, 0, 0)

    @classmethod
    def now(cls, tz: Optional[tzinfo] = None) -> datetime:
        return cls.moment


def fenced_blocks(text: str, language: str) -> List[List[str]]:
    """The blocks of a Markdown text that open with a fence of this language, each without its indent."""
    blocks: List[List[str]] = []
    current: Optional[List[str]] = None
    indent = 0
    for line in text.splitlines():
        if current is None:
            if line.strip() == "```" + language:
                current, indent = [], len(line) - len(line.lstrip())
        elif line.strip() == "```":
            blocks.append(current)
            current = None
        else:
            current.append((line[indent:] if not line[:indent].strip() else line).rstrip())
    return blocks


class GuideExamples(unittest.TestCase):
    maxDiff = None
    home: Path
    variables: Dict[str, str]
    results: List[Tuple[Step, object, List[str]]]
    readme: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.readme = README.read_text(encoding="utf-8")
        cls.home = Path(tempfile.mkdtemp()).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.home, ignore_errors=True)
        temp = cls.home / "AppData" / "Local" / "Temp"
        temp.mkdir(parents=True)
        cls.variables = {
            "$env:TEMP": str(temp),
            "$HOME": str(cls.home),
            "$save": str(temp / "tld-example" / "sandbox1"),
            "$donor": str(temp / "tld-example" / "sandbox2"),
            "$profileFile": str(temp / "tld-example" / "profile_survival.189457"),
            "$settingsFile": str(temp / "tld-example" / "settings_survival.189457"),
            "$settingsBackup": str(cls.home / apply.DEFAULT_BACKUP_FOLDER /
                                   "settings_survival.189457.backup-20320415-091500"),
            "$profileBackup": str(cls.home / apply.DEFAULT_BACKUP_FOLDER /
                                  "profile_survival.189457.backup-20310408-112342"),
        }
        patches = (
            mock.patch.dict(os.environ, {"HOME": str(cls.home), "USERPROFILE": str(cls.home)}),
            mock.patch.object(apply, "running_process_names", return_value=list(NO_GAME)),
            mock.patch.object(apply, "datetime", StandingClock),
        )
        for patch in patches:
            patch.start()
            cls.addClassCleanup(patch.stop)
        cls.results = [(step, *cls.run_step(step)) for step in GUIDE]

    @classmethod
    def arguments(cls, command: str) -> Tuple[Callable[[Sequence[str]], int], List[str]]:
        """The tool and the arguments of a command line of README.md, with its variables filled in."""
        words = shlex.split(command.replace("\\", "/"))
        if len(words) < 2 or words[0] != "python" or words[1] not in TOOLS:
            raise AssertionError(f"not a command of one of the tools: {command}")
        made: List[str] = []
        for word in words[2:]:
            if "$" in word:
                for name, value in cls.variables.items():
                    word = word.replace(name, value)
                word = str(Path(word))
            made.append(word)
        return TOOLS[words[1]], made

    @classmethod
    def run_step(cls, step: Step) -> Tuple[object, List[str]]:
        """The exit code of a command of the guide, and what it prints the way README.md writes it."""
        tool, arguments = cls.arguments(step.command)
        if "--out" in arguments:
            # README.md says it: an edit never writes over a file, so the file of the example before goes first.
            target = Path(arguments[arguments.index("--out") + 1])
            if target.exists():
                target.unlink()
        if step.clock is not None:
            StandingClock.moment = step.clock
        console = io.StringIO()
        with contextlib.redirect_stdout(console), contextlib.redirect_stderr(console):
            try:
                code: object = tool(arguments)
            except SystemExit as stop:
                code = stop.code
        lines = cls.shown(console.getvalue())
        if step.shows == LEFT_OUT and LEFT_OUT in lines:
            lines = lines[lines.index(LEFT_OUT):]
        if step.shows == TALKS:
            lines = lines[next((i for i, line in enumerate(lines) if line.startswith(TALKS)), len(lines)):]
        return code, lines

    @classmethod
    def shown(cls, printed: str) -> List[str]:
        """Write example paths as the guide shows them on Windows."""
        home = str(cls.home)
        steam = str(Path(cls.variables["$env:TEMP"], "tld-example", "Steam"))
        lines: List[str] = []
        for line in printed.splitlines():
            before, match, after = line.partition(steam)
            if match:
                line = before + r"%LOCALAPPDATA%\Temp\tld-example\Steam" + after.replace("/", "\\")
            line = line.replace("controller_base/templates", r"controller_base\templates")
            start = line.find(home)
            while start != -1:
                end = start + len(home)
                while end < len(line) and line[end] not in PATH_ENDS:
                    end += 1
                path = SHOWN_HOME + line[start + len(home):end].replace("/", "\\")
                line = line[:start] + path + line[end:]
                start = line.find(home, start + len(path))
            lines.append(line.rstrip())
        return lines

    def test_every_command_is_in_the_guide_and_the_guide_has_no_other_for_the_example(self) -> None:
        in_guide = {line.strip() for block in fenced_blocks(self.readme, "powershell") for line in block}
        for step in GUIDE:
            with self.subTest(command=step.command):
                self.assertIn(step.command, in_guide)
        # A command of these tools that names no save of the game works on the example, so it is run here.
        on_the_example = {line for line in in_guide
                          if line.split()[:1] == ["python"] and line.split()[1:2] and line.split()[1] in TOOLS
                          and "$env:LOCALAPPDATA" not in line}
        self.assertEqual(sorted(on_the_example - {step.command for step in GUIDE}), [])

    def test_every_command_returns_its_expected_exit_code(self) -> None:
        for step, code, lines in self.results:
            with self.subTest(command=step.command):
                self.assertEqual(code, step.exit_code, "\n".join(lines))

    def test_the_one_json_block_is_the_invented_layout_line_for_line(self) -> None:
        self.assertEqual(len(fenced_blocks(self.readme, "json")), 1)
        self.assertIn("\n```json\n" + example.example_layout().decode("utf-8") + "```\n", self.readme)

    def test_the_guide_shows_what_each_command_prints(self) -> None:
        blocks = fenced_blocks(self.readme, "text")
        for step, _, lines in self.results:
            with self.subTest(command=step.command):
                if step.shows in (ALL, LEFT_OUT, TALKS) and lines not in blocks:
                    closest = max(blocks, key=lambda block: difflib.SequenceMatcher(a=block, b=lines).ratio())
                    self.assertEqual("\n".join(closest), "\n".join(lines),
                                     "README.md does not show what this command prints. The second text is "
                                     "what it prints now")
                elif step.shows == PART:
                    self.assertTrue(any(all(line in lines for line in block) for block in blocks),
                                    "README.md shows no line of what this command prints:\n" + "\n".join(lines))

    def test_every_output_in_the_guide_is_one_of_the_example_saves(self) -> None:
        whole = [lines for step, _, lines in self.results if step.shows in (ALL, LEFT_OUT, TALKS)]
        parts = [lines for step, _, lines in self.results if step.shows == PART]
        other = [block[0] for block in fenced_blocks(self.readme, "text")
                 if block not in whole and not any(all(line in lines for line in block) for lines in parts)]
        self.assertEqual(other, [FROM_THE_GAME])

    def test_the_example_saves_are_left_as_the_guide_says(self) -> None:
        # The guide puts one edit in place and puts the backup back: the first save is the invented one again.
        saves = example.example_saves()
        for name in ("sandbox1", "sandbox2"):
            with self.subTest(save=name):
                self.assertEqual(Path(self.variables["$save"]).with_name(name).read_bytes(), saves[name])
        backups = sorted(path.name for path in (self.home / apply.DEFAULT_BACKUP_FOLDER).iterdir())
        self.assertEqual(Path(self.variables["$profileFile"]).read_bytes(), example.example_profile())
        self.assertEqual(Path(self.variables["$settingsFile"]).read_bytes(), example.example_settings())
        self.assertEqual(backups, ["profile_survival.189457.backup-20310408-112342",
                                   "profile_survival.189457.backup-20310408-112510",
                                   "sandbox1.backup-20260110-101500", "sandbox1.backup-20260110-102000",
                                   "settings_survival.189457.backup-20320415-091500",
                                   "settings_survival.189457.backup-20320415-092000"])


if __name__ == "__main__":
    unittest.main()
