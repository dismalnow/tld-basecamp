#!/usr/bin/env python3
r"""
tld_save_apply.py: put an edited save in place of the live one after a checked backup, or
put a backup back.

Usage:
    python tld_save_apply.py apply SAVE --from EDITED_FILE [--backup-dir FOLDER] [--dry-run] [--allow-undo]
    python tld_save_apply.py restore SAVE --from BACKUP_FILE [--backup-dir FOLDER] [--dry-run]
    python tld_save_apply.py backups SAVE [--backup-dir FOLDER]

SAVE is the live save file in the game's save folder, for example
...\Hinterland\TheLongDark\Survival\sandbox1. EDITED_FILE is a file that tld_save_edit.py
wrote. A survival profile can also be put in place. Its edited file comes from tld_profile.py.
An edited survival settings file comes from tld_settings.py.
This is the only tool in this folder that replaces a live file.

apply refuses unless all of this holds:
    1. The game is not running.
    2. SAVE and EDITED_FILE both pass the exact rebuild check (tld_save_codec.py verify).
    3. EDITED_FILE was made from SAVE as it is now: the same save, not written by the game
       since. Otherwise putting it in place would undo what the game saved later.
    4. EDITED_FILE holds the same entries as SAVE (boot, global, and one per scene), in the
       same order.
    5. EDITED_FILE keeps the last change that apply or restore made to SAVE. The newest
       backup of SAVE in the backup folder shows what that change was, as long as the game
       has not written SAVE since. Without such a backup this check does not run. With
       --allow-undo the file is put in place all the same, and the output says what goes.
It then lists what differs between SAVE and EDITED_FILE: the inventory entries that went or
came, and every other value. After that it works in this order and stops at the first step
that fails:
    6. Copy SAVE into the backup folder under a new name, and read the copy back.
    7. Put the edited content in place of SAVE in one step, and read SAVE back.

restore puts a backup back the same way. Whatever SAVE holds at that moment is backed up
first, so a restore can be undone too. backups lists the backups of one save, newest first.

Backups go to FOLDER. Without --backup-dir that is TLD-save-backups in your home folder.
It must be outside the game's save folder, because Steam Cloud syncs everything in there.
--dry-run runs every check, prints what would happen, and changes nothing.

Exit codes: 0 done, 1 refused or stopped (the reason is printed), 2 a file was not found
or an option was wrong.

For a profile, apply compares every field and permits only changes to feat progress.
Restore identifies a profile backup by the build number in its file name.
For settings, only editable options and the two numbers in a keyboard binding may change.
Restore identifies a settings backup by the build number in its file name.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import tld_profile as profile
import tld_save_codec as codec
import tld_save_edit as edit
import tld_settings as settings
from tld_save_codec import DecodedSave
from tld_save_edit import Difference

GAME_PROCESS = "tld"                         # the game runs as tld.exe on Windows
DEFAULT_BACKUP_FOLDER = "TLD-save-backups"   # inside the home folder
BACKUP_MARK = ".backup-"                     # a backup of sandbox1 is sandbox1.backup-20260110-101500
SHOWN_CHANGES = 10
SWAP_ATTEMPTS = 5                            # see _swap_in
SWAP_PAUSE = 0.2                             # seconds between attempts


class ApplyError(ValueError):
    """The request was refused or stopped. The message says why and what state the files are in."""


# ---------------------------------------------------------------------------
# Is the game running?
# ---------------------------------------------------------------------------

def running_process_names() -> List[str]:
    """The names of all running programs, as the system lists them."""
    windows = sys.platform == "win32"
    command = ["tasklist", "/FO", "CSV", "/NH"] if windows else ["ps", "-A", "-o", "comm="]
    try:
        listing = subprocess.run(command, capture_output=True, check=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as error:
        raise ApplyError("could not check whether the game is running: "
                         f"{command[0]} failed ({error})") from error
    text = listing.stdout.decode("utf-8", errors="replace")
    if windows:
        names = [row[0] for row in csv.reader(text.splitlines()) if row]
    else:
        names = [line.strip() for line in text.splitlines() if line.strip()]
    if not names:
        raise ApplyError(f"could not check whether the game is running: {command[0]} listed no programs")
    return names


def game_is_running(names: Sequence[str]) -> bool:
    """True when one of the program names is the game: tld.exe, or tld with any other ending."""
    for name in names:
        base = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
        if base.split(".", 1)[0] == GAME_PROCESS:
            return True
    return False


def _require_game_closed() -> None:
    if game_is_running(running_process_names()):
        raise ApplyError("the game is running. Close it, then run this again")


# ---------------------------------------------------------------------------
# Reading and checking the files
# ---------------------------------------------------------------------------

def _read_file(path: Path, what: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise ApplyError(f"could not read {what} {path}: {error}") from error


def _decode_exact(data: bytes, name: str) -> DecodedSave:
    """Decode a save, once it is confirmed to pass the exact rebuild check."""
    check = codec.verify_save(data)
    if not check.identical:
        raise ApplyError(f"{name} does not pass the exact rebuild check: {check.detail}")
    return codec.decode_save(data)


def _saved_at(save: DecodedSave) -> str:
    """When the game last saved, as the save itself records it."""
    value = save.slot.get("m_Timestamp")
    return value if isinstance(value, str) else "an unknown time"


def _header(save: DecodedSave) -> List[Tuple[str, str]]:
    """Every field of a save outside its entry table, in order, as written."""
    return [(name, codec.render_json(value)) for name, value in save.slot.items() if name != codec.ENTRY_TABLE]


def _file_time(save: DecodedSave, kind: str) -> Optional[str]:
    if kind == "settings":
        return settings.settings_time(save.slot)
    return None if kind == "profile" else _saved_at(save)


def _require_save_name(live: Path) -> None:
    rules = (codec.SAVE_NAME, codec.PROFILE_NAME, codec.SETTINGS_NAME)
    if not any(rule.fullmatch(live.name) for rule in rules):
        raise ApplyError(f"{live.name} is not named like a save file (sandbox1, challenge3, ...) "
                         "or a survival profile or settings file (profile_survival. or settings_survival. "
                         "followed by digits)")


def _kind(live: Path) -> str:
    if codec.SETTINGS_NAME.fullmatch(live.name):
        return "settings"
    return "profile" if codec.PROFILE_NAME.fullmatch(live.name) else "save"


def _require_kind(data: DecodedSave, name: str, live: Path) -> None:
    kind = _kind(live)
    if kind == "settings" or (not data.entries and settings.KEYBOARD in data.slot):
        try:
            settings.settings_fields(data)
        except edit.EditError as error:
            raise ApplyError(f"{name}: {error}. {live.name} requires survival settings") from error
        if kind != "settings":
            raise ApplyError(f"{name} holds survival settings. {live.name} requires a {kind}")
        return
    try:
        profile.profile_fields(data)
    except edit.EditError as error:
        if _kind(live) == "profile":
            detail = "holds a save" if data.entries else str(error)
            raise ApplyError(f"{name}: {detail}. {live.name} requires a survival profile") from error
    else:
        if _kind(live) == "save":
            raise ApplyError(f"{name} holds a profile. {live.name} requires a save")


def _build_backup_name(name: str, live_name: str) -> bool:
    prefix = re.escape(live_name + BACKUP_MARK)
    return re.fullmatch(prefix + r"[0-9]{8}-[0-9]{6}(?:-(?:[2-9]|[1-9][0-9]+))?", name) is not None


def _require_backup_folder_outside(backup_dir: Path, live: Path) -> None:
    folder = backup_dir.resolve()
    save_folder = live.resolve().parent
    if folder == save_folder or save_folder in folder.parents:
        if _kind(live) == "settings":
            raise ApplyError(f"the backup folder {backup_dir} is inside the settings folder. "
                             "Choose a backup folder outside it")
        raise ApplyError(f"the backup folder {backup_dir} is inside the game's save folder. Steam Cloud syncs "
                         "everything in there, so choose a backup folder outside it")


def _require_copy_of(source: DecodedSave, source_name: str, live: Path) -> None:
    """A file is only put in place of the save it came from."""
    name = source.slot.get("m_InternalName")
    if name != live.name:
        shown = name if isinstance(name, str) else "a save with no name"
        raise ApplyError(f"{source_name} is a copy of {shown}, not of {live.name}. A file is only put in "
                         "place of the save it came from")


def _require_same_game_save(current: DecodedSave, edited: DecodedSave, live: Path, edited_name: str) -> None:
    """The edited file must come from the live save as it is now.

    The game stamps the time on a save whenever it writes it, and tld_save_edit.py changes
    nothing outside the entry table. So equal fields outside the entry table mean that the
    game has not written the live save since the edit was made.
    """
    before, after = _header(current), _header(edited)
    if before == after:
        return
    if _saved_at(current) != _saved_at(edited):
        raise ApplyError(f"the game last saved {live.name} at {_saved_at(current)}, but {edited_name} was "
                         f"made from the save of {_saved_at(edited)}. Putting it in place would undo "
                         "everything the game saved since. Make the edit again from the current save")
    changed = sorted({name for name, _ in set(before) ^ set(after)})
    raise ApplyError(f"{edited_name} was not made from {live.name} as it is now. These fields differ: "
                     + (", ".join(changed) or "the order of the fields"))


def _require_same_entries(current: DecodedSave, edited: DecodedSave, live: Path, edited_name: str) -> None:
    """The edited file must hold the entries of the live save, by name and in the same order.

    A file that passes the rebuild check can still hold an empty entry table, or lack a scene.
    """
    before, after = current.entries, edited.entries
    if list(before) == list(after):
        return
    missing = [name for name in before if name not in after]
    extra = [name for name in after if name not in before]
    details = ["it lacks " + ", ".join(missing)] if missing else []
    if extra:
        details.append(("It" if details else "it") + " has extra entries " + ", ".join(extra))
    detail = ". ".join(details) or "the order differs"
    raise ApplyError(f"{edited_name} does not hold the entries that {live.name} holds: {detail}. "
                     "tld_save_edit.py never adds, removes or moves an entry, so this file did not come "
                     "from it")


# ---------------------------------------------------------------------------
# Working out what to do. Nothing in this section changes a file.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Plan:
    """What apply or restore is about to do."""
    live: Path
    source: Path                     # the edited file, or the backup that is put back
    new_data: bytes                  # what the live save will hold afterward
    new_saved_at: Optional[str]      # the game's own time stamp in that content. A profile has none
    old_data: Optional[bytes]        # what the live save holds now. None when it does not exist
    old_saved_at: Optional[str]      # None when the live save does not exist or cannot be read as a save
    backup: Optional[Path]           # where old_data is copied first. None when there is nothing to copy
    # apply: every value that differs, apart from inventory entries that came or went. Empty for restore
    changes: Tuple[Difference, ...]
    # apply: the inventory entries the edited file no longer holds, as (entry number in the live save,
    # item), and the ones only the edited file holds, as (entry number in the edited file, item)
    removed: Tuple[Tuple[int, str], ...] = ()
    added: Tuple[Tuple[int, str], ...] = ()
    # apply: the backup that showed what the last change to the save was. None when that check did not run
    last_change_backup: Optional[Path] = None
    # apply: the first part of that change which the edited file takes back. None when it keeps all of it
    undone: Optional[str] = None


def _backup_path(backup_dir: Path, live: Path, now: Optional[datetime]) -> Path:
    """A name for a new backup: the save's name, then the date and time.

    When that name is taken, which takes two backups within one second, a counter is added:
    sandbox1.backup-20260110-101500, then sandbox1.backup-20260110-101500-2.
    """
    stamp = (now if now is not None else datetime.now()).strftime("%Y%m%d-%H%M%S")
    first = backup_dir / f"{live.name}{BACKUP_MARK}{stamp}"
    candidate, number = first, 1
    while candidate.exists():
        number += 1
        candidate = first.with_name(f"{first.name}-{number}")
    return candidate


def _last_change_check(current: DecodedSave, proposed: DecodedSave, live: Path, backup_dir: Path,
                       changes: Sequence[Difference]) -> Tuple[Optional[Path], Optional[str]]:
    """Whether an edited file would undo the last change apply or restore made to the live save.

    Returns the backup the check used and the first part of the last change that the edited
    file takes back: (None, None) when the check could not run, and (backup, None) when the
    file keeps all of it.

    tld_save_edit.py leaves the header of a save alone, so two edited files made from one
    save both pass _require_same_game_save, and the second would undo the first. The newest
    backup of the save shows what the last change was, as long as its header is the one the
    live save has now: the game has then not written the save since. No backup, a newest
    backup that cannot be read, or one with another header means that nothing can be said.
    """
    try:
        backups = list_backups(live.name, backup_dir)
        if not backups:
            return None, None
        newest = backups[0].path
        before = _decode_exact(newest.read_bytes(), newest.name)
    except (OSError, ApplyError):
        return None, None
    if _kind(live) == "settings":
        try:
            previous = settings.settings_changes(before, current, history=True)
        except edit.EditError:
            return None, None
        # One map can hold several independent edits. Check each action, just as we check each option.
        new_values = {path: value for path, _, value in changes}
        for path, old, new in previous:
            if new_values.get(path) == old:
                return newest, f"{path} would lose the change from {old} to {new}"
        return newest, None
    if _kind(live) == "profile":
        try:
            if profile.first_other_change(before, current, history=True) is not None:
                return None, None
        except edit.EditError:
            return None, None
    elif before.slot.get("m_InternalName") != live.name or _header(before) != _header(current):
        return None, None
    return newest, edit.first_undone_change(before, current, proposed)


def plan_apply(live: Path, edited: Path, backup_dir: Path, now: Optional[datetime] = None,
               allow_undo: bool = False) -> Plan:
    """Run every check for putting an edited file in place of the live save.

    Raises ApplyError when a check fails. Changes nothing. With allow_undo, a file that takes
    back the last change to the save, or a part of it, is not refused for that: the plan says
    what it takes back.
    """
    _require_game_closed()
    _require_save_name(live)
    _require_backup_folder_outside(backup_dir, live)
    kind = _kind(live)
    if edited.resolve() == live.resolve():
        tool = {"profile": "tld_profile.py", "settings": "tld_settings.py", "save": "tld_save_edit.py"}[kind]
        raise ApplyError(f"{edited} is the live {kind} itself. Name the edited file that {tool} wrote")
    old_data = _read_file(live, f"the live {kind}")
    new_data = _read_file(edited, "the edited file")
    current = _decode_exact(old_data, live.name)
    proposed = _decode_exact(new_data, edited.name)
    _require_kind(current, live.name, live)
    _require_kind(proposed, edited.name, live)
    if kind == "settings":
        try:
            found = edit.SaveComparison((), (), settings.settings_changes(current, proposed))
        except edit.EditError as error:
            raise ApplyError(f"{edited.name}: {error}. "
                             "Make the edit again from the settings as they are now") from error
    elif kind == "profile":
        try:
            other = profile.first_other_change(current, proposed)
        except edit.EditError as error:
            raise ApplyError(str(error)) from error
        if other is not None:
            path, old, new = other
            raise ApplyError(f"{edited.name} differs at {path} ({old} -> {new}). "
                             "Make the edit again from the profile as it is now")
    else:
        _require_copy_of(proposed, edited.name, live)
        _require_same_game_save(current, proposed, live, edited.name)
        _require_same_entries(current, proposed, live, edited.name)
    if kind != "settings":
        found = edit.compare_saves(current, proposed)
    if not (found.changes or found.removed or found.added):
        raise ApplyError(f"{edited.name} holds exactly what {live.name} already holds. Nothing to put in place")
    checked_backup, undone = _last_change_check(current, proposed, live, backup_dir, found.changes)
    if checked_backup is not None and undone is not None and not allow_undo:
        raise ApplyError(f"{edited.name} does not keep the last change made to {live.name}, so putting it in "
                         f"place would undo that change: {undone}. The backup {checked_backup.name} holds "
                         f"the {kind} as {'they were' if kind == 'settings' else 'it was'} before that change. "
                         "If the edited file was made before it, "
                         f"make the edit again from {live.name} as it is now. To take the whole change "
                         "back, put that backup back with restore. To put this file in place as it is, "
                         "add --allow-undo")
    return Plan(live, edited, new_data, _file_time(proposed, kind), old_data, _file_time(current, kind),
                _backup_path(backup_dir, live, now), found.changes, found.removed, found.added,
                checked_backup, undone)


def plan_restore(live: Path, backup: Path, backup_dir: Path, now: Optional[datetime] = None) -> Plan:
    """Run every check for putting a backup back in place of the live save.

    The live save may be missing or damaged: that is when a backup is needed most. Raises
    ApplyError when a check fails. Changes nothing.
    """
    _require_game_closed()
    _require_save_name(live)
    _require_backup_folder_outside(backup_dir, live)
    if not live.parent.is_dir():
        raise ApplyError(f"the save folder {live.parent} does not exist")
    if backup.resolve() == live.resolve():
        raise ApplyError(f"{backup} is the live save itself. Name the backup to put back")
    new_data = _read_file(backup, "the backup")
    kept = _decode_exact(new_data, backup.name)
    _require_kind(kept, backup.name, live)
    kind = _kind(live)
    if kind != "save":
        if not _build_backup_name(backup.name, live.name):
            raise ApplyError(f"this tool cannot tell which build {backup.name} belongs to. "
                             f"Choose a backup listed for {live.name}")
    else:
        _require_copy_of(kept, backup.name, live)
    saved_at = _file_time(kept, kind)
    if not live.exists():
        return Plan(live, backup, new_data, saved_at, None, None, None, ())
    old_data = _read_file(live, f"the live {_kind(live)}")
    if old_data == new_data:
        raise ApplyError(f"{live.name} already holds exactly what {backup.name} holds. Nothing to put back")
    old_saved_at: Optional[str] = None
    if kind != "save":
        current = _decode_exact(old_data, live.name)
        _require_kind(current, live.name, live)
        old_saved_at = _file_time(current, kind)
    else:
        try:
            current = codec.decode_save(old_data)
        except codec.SaveFormatError:
            pass   # a backup may replace a damaged save
        else:
            _require_kind(current, live.name, live)
            old_saved_at = _saved_at(current)
    return Plan(live, backup, new_data, saved_at, old_data, old_saved_at,
                _backup_path(backup_dir, live, now), ())


# ---------------------------------------------------------------------------
# Changing the live save. carry_out is the only way in.
# ---------------------------------------------------------------------------

def carry_out(plan: Plan) -> None:
    """Back up what the live save holds, then put the new content in its place.

    Stops at the first step that fails. The ApplyError says what state the files are in.
    """
    if plan.old_data is None or plan.backup is None:
        if plan.live.exists():
            raise ApplyError(f"{plan.live.name} appeared while this was running, so it was left alone")
    else:
        _write_backup(plan.backup, plan.old_data)
        if _read_file(plan.live, "the live save") != plan.old_data:
            raise ApplyError(f"{plan.live.name} changed while this was running, so it was left alone. "
                             f"The backup {plan.backup} holds what it held a moment ago")
    _replace(plan.live, plan.new_data, plan.backup)


def _write_backup(path: Path, data: bytes) -> None:
    """Create the backup as a new file and read it back. Never overwrites anything."""
    if path.exists():
        raise ApplyError(f"a file named {path.name} appeared in {path.parent} while this was running. "
                         "Run this again. Nothing was changed")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        edit.write_new_file(path, data)
    except OSError as error:
        raise ApplyError(f"could not create the backup folder {path.parent}: {error}. "
                         "Nothing was changed") from error
    except edit.EditError as error:
        raise ApplyError(f"the backup was not made, so nothing was changed: {error}") from error


def _replace(live: Path, data: bytes, backup: Optional[Path]) -> None:
    """Put data in place of the live save in one step, then read the save back."""
    kept = f" The backup is {backup}" if backup is not None else ""
    before = "It holds what it held before." if live.exists() else "It still does not exist."
    temporary: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(dir=live.parent, prefix=live.name + ".", suffix=".tmp",
                                         delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if live.exists():
            shutil.copymode(live, temporary)
        _swap_in(temporary, live)
    except OSError as error:
        if temporary is not None:
            _remove_quietly(temporary)
        raise ApplyError(f"could not replace {live.name}: {error}. {before}{kept}") from error
    if _read_file(live, "the live save") != data:
        undo = f" To put the backup back: {_restore_command(live, backup)}" if backup is not None else ""
        raise ApplyError(f"{live.name} was replaced, but it did not read back as written.{undo}")


def _swap_in(temporary: Path, live: Path) -> None:
    """Move the finished file over the live save in one step.

    Windows refuses the move while another program has the new file open, and a virus
    scanner opens every new file for a moment. So a refusal is tried again a few times.
    """
    for attempt in range(1, SWAP_ATTEMPTS + 1):
        try:
            os.replace(temporary, live)
            return
        except PermissionError:
            if attempt == SWAP_ATTEMPTS:
                raise
            time.sleep(SWAP_PAUSE)


def _remove_quietly(path: Path) -> None:
    try:
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE)   # Windows does not delete a read-only file
        path.unlink()
    except OSError:
        pass


def default_backup_dir() -> Path:
    return Path.home() / DEFAULT_BACKUP_FOLDER


def _restore_command(live: Path, backup: Path) -> str:
    """The command that puts a backup back. It keeps using the folder that the backup is in."""
    command = f'python tld_save_apply.py restore "{live}" --from "{backup}"'
    try:
        usual = backup.parent == default_backup_dir()
    except RuntimeError:
        usual = False
    return command if usual else f'{command} --backup-dir "{backup.parent}"'


# ---------------------------------------------------------------------------
# Listing backups
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Backup:
    path: Path
    size: int
    saved_at: Optional[str]   # the game's own time stamp in the file. None when it cannot be read


def _saved_at_in_file(path: Path, kind: str) -> Optional[str]:
    if kind == "profile":
        return None
    try:
        data = path.read_bytes()
        if kind == "settings":
            return settings.settings_time(settings.settings_fields(codec.decode_save(data)))
        slot = json.loads(codec.lzf_decompress(data))
    except (OSError, ValueError):
        return None
    value = slot.get("m_Timestamp") if isinstance(slot, dict) else None
    return value if isinstance(value, str) else None


def _backup_order(ending: str) -> Tuple[str, int]:
    """Sort key for the part of a backup name after the mark: 20260110-101500 or 20260110-101500-2."""
    parts = ending.split("-")
    if len(parts) == 3 and parts[2].isdigit():
        return "-".join(parts[:2]), int(parts[2])
    return ending, 1


def list_backups(save_name: str, backup_dir: Path) -> List[Backup]:
    """The backups of one save in a folder, newest first. The time in the name gives the order."""
    if not backup_dir.is_dir():
        return []
    prefix = save_name + BACKUP_MARK
    found = [path for path in backup_dir.iterdir() if path.is_file() and path.name.startswith(prefix)]
    kind = _kind(Path(save_name))
    if kind != "save":
        found = [path for path in found if _build_backup_name(path.name, save_name)]
    found.sort(key=lambda path: _backup_order(path.name[len(prefix):]), reverse=True)
    backups: List[Backup] = []
    for path in found:
        try:
            size = path.stat().st_size
        except OSError:
            continue
        backups.append(Backup(path, size, _saved_at_in_file(path, kind)))
    return backups


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

def _print_entries(label: str, entries: Sequence[Tuple[int, str]], numbered: str) -> None:
    """The inventory entries that an edited file adds or takes away. Prints nothing when there are none."""
    count = len(entries)
    if not count:
        return
    print(f"{label:<12}{count} inventory entr{'y' if count == 1 else 'ies'} (entry numbers as in {numbered})")
    for entry, prefab in entries[:SHOWN_CHANGES]:
        print(f"              entry {entry}, {prefab}")
    if count > SHOWN_CHANGES:
        print(f"              and {count - SHOWN_CHANGES} more")


def _print_plan(plan: Plan, command: str) -> None:
    kind = _kind(plan.live)
    label = kind.capitalize() + ":"
    if plan.old_data is None:
        print(f"{label:<12}{plan.live.name} does not exist now")
    else:
        when = (f"last saved by the game at {plan.old_saved_at}" if plan.old_saved_at is not None
                else "not readable as a save")
        if kind == "profile":
            when = "a profile does not record when the game last saved"
        elif kind == "settings":
            when = f"settings as of {plan.old_saved_at}"
        print(f"{label:<12}{plan.live.name}, {len(plan.old_data):,} bytes, {when}")
    if command == "apply":
        print(f"Edited:     {plan.source}, {len(plan.new_data):,} bytes")
        _print_entries("Removed:", plan.removed, "the save")
        _print_entries("Added:", plan.added, "the edited file")
        count = len(plan.changes)
        if not (plan.removed or plan.added):
            print(f"Changes:    {count} value{'' if count == 1 else 's'} differ{'s' if count == 1 else ''}")
        elif count:
            print(f"Changes:    {count} other value{'' if count == 1 else 's'} differ"
                  f"{'s' if count == 1 else ''} (entry numbers as in the save)")
        else:
            print("Changes:    no other value differs")
        shown = plan.changes[:SHOWN_CHANGES] if kind == "save" else plan.changes
        for path, old, new in shown:
            print(f"              {path}: {old} -> {new}")
        if count > len(shown):
            print(f"              and {count - len(shown)} more")
        print("Checked:    the game is not running")
        print("Checked:    both files pass the exact rebuild check")
        if kind == "profile":
            print("Checked:    only editable feat values differ from the live profile")
        elif kind == "settings":
            print("Checked:    only editable options and keyboard bindings differ from the live settings")
        else:
            print("Checked:    the edited file was made from the save as it is now")
        if plan.last_change_backup is not None and plan.undone is not None:
            print(f"Undoes:     the last change made to the {kind}, or a part of it, as --allow-undo allows "
                  f"(backup {plan.last_change_backup.name}): {plan.undone}")
        elif plan.last_change_backup is not None:
            print(f"Checked:    the edited file keeps the last change made to the {kind} "
                  f"(backup {plan.last_change_backup.name})")
    else:
        if kind == "profile":
            print(f"Restoring:  {plan.source}, {len(plan.new_data):,} bytes")
            if plan.old_data is None:
                print("Time:       a profile does not record when the game last saved")
        else:
            print(f"Restoring:  {plan.source}, {len(plan.new_data):,} bytes, "
                  f"{'settings' if kind == 'settings' else 'the save'} as of {plan.new_saved_at}")
        print("Checked:    the game is not running")
        print(f"Checked:    that file passes the exact rebuild check and is a copy of {plan.live.name}")
    if kind == "settings":
        print("Untested:   putting settings in place is not tested in game.")


def _run_change(command: str, live: Path, source: Path, backup_dir: Path, dry_run: bool,
                allow_undo: bool = False) -> int:
    if command == "apply" and not live.is_file():
        print(f"Not found: {live}", file=sys.stderr)
        return 2
    if not source.is_file():
        print(f"Not found: {source}", file=sys.stderr)
        return 2
    try:
        plan = (plan_apply(live, source, backup_dir, allow_undo=allow_undo) if command == "apply"
                else plan_restore(live, source, backup_dir))
    except (ApplyError, codec.SaveFormatError) as error:
        print(f"Refused: {error}", file=sys.stderr)
        print("Nothing was changed.", file=sys.stderr)
        return 1
    _print_plan(plan, command)
    if dry_run:
        if _kind(live) != "save":
            if plan.backup is not None:
                print(f"Would copy: {plan.backup}")
            print(f"Dry run:    nothing was changed. {live.name} would be written from the checked file.")
            return 0
        if plan.backup is None:
            would = "created from the backup"
        else:
            would = f"copied to {plan.backup} and then replaced"
        print(f"Dry run:    nothing was changed. Without --dry-run, {live.name} would be {would}.")
        return 0
    try:
        carry_out(plan)
    except ApplyError as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    if plan.backup is not None:
        print(f"Backup:     {plan.backup}, read back and identical")
    content = ("the edited " if command == "apply" else "the restored ") + _kind(live)
    print(f"Replaced:   {live.name} now holds {content}, read back and identical")
    if plan.backup is not None and _kind(live) != "save":
        kind = _kind(live)
        print("To undo in PowerShell:")
        print(f"  ${kind}File = '" + str(live).replace("'", "''") + "'")
        print(f"  ${kind}Backup = '" + str(plan.backup).replace("'", "''") + "'")
        print("  $backupDir = '" + str(plan.backup.parent).replace("'", "''") + "'")
        print(f"  python tld_save_apply.py restore ${kind}File --from ${kind}Backup --backup-dir $backupDir")
    elif plan.backup is not None:
        print(f"To undo:    {_restore_command(live, plan.backup)}")
    return 0


def _run_backups(live: Path, backup_dir: Path) -> int:
    try:
        _require_save_name(live)
    except ApplyError as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1
    found = list_backups(live.name, backup_dir)
    if not found:
        print(f"No backups of {live.name} in {backup_dir}.")
        return 0
    width = max(len(backup.path.name) for backup in found)
    kind = _kind(live)
    is_profile = kind == "profile"
    heading = f"{'backup':<{width}}  {'bytes':>11}"
    time_heading = "settings as of" if kind == "settings" else "the save as of"
    print(heading if is_profile else heading + "  " + time_heading)
    for backup in found:
        row = f"{backup.path.name:<{width}}  {backup.size:>11,}"
        unreadable = "not readable as settings" if kind == "settings" else "not readable as a save"
        when = backup.saved_at if backup.saved_at is not None else unreadable
        print(row if is_profile else row + "  " + when)
    if is_profile:
        print("A profile does not record when the game last saved.")
    print(f"{len(found)} backup{'' if len(found) == 1 else 's'} of {live.name} in {backup_dir}, newest first.")
    if kind != "save":
        print(f"To put one back, give restore the {kind} name and --from with the path of its backup.")
    else:
        print(f"To put one back: {_restore_command(live, backup_dir / 'BACKUP_NAME')}")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Put an edited TLD save, survival profile or settings file in place after a checked "
                    "backup, or put a backup back.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tld_save_apply.py apply sandbox1 --from sandbox1.edited
  python tld_save_apply.py backups sandbox1
  python tld_save_apply.py restore sandbox1 --from sandbox1.backup-20260110-101500

Exit codes: 0 done, 1 refused or stopped (the reason is printed), 2 a file was not found
or an option was wrong.
        """,
    )
    usual = f"Default: {DEFAULT_BACKUP_FOLDER} in your home folder"
    folder_help = f"where backups go. It must be outside the game's save folder. {usual}"
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name, text, metavar, source_help in (
            ("apply", "put an edited file in place of the live save, after a backup", "EDITED_FILE",
             "the file that tld_save_edit.py, tld_profile.py or tld_settings.py wrote"),
            ("restore", "put a backup back in place of the live save", "BACKUP_FILE",
             "the backup to put back, as backups lists it")):
        change = commands.add_parser(name, help=text)
        change.add_argument("save", type=Path, metavar="FILE",
                            help="the live save, survival profile or settings file")
        change.add_argument("--from", dest="source", required=True, type=Path, metavar=metavar,
                            help=source_help)
        change.add_argument("--backup-dir", type=Path, metavar="FOLDER", help=folder_help)
        change.add_argument("--dry-run", action="store_true",
                            help="run every check, print what would happen, and change nothing")
        if name == "apply":
            change.add_argument("--allow-undo", action="store_true",
                                help="put the file in place even when it takes back the last change that "
                                     "apply or restore made to the save, or a part of it")
    listing = commands.add_parser("backups", help="list the backups of one save, newest first")
    listing.add_argument("save", type=Path, metavar="FILE", help="the live save, profile or settings file")
    listing.add_argument("--backup-dir", type=Path, metavar="FOLDER", help=f"where the backups are. {usual}")
    args = parser.parse_args(argv)
    backup_dir = args.backup_dir
    if backup_dir is None:
        try:
            backup_dir = default_backup_dir()
        except RuntimeError:
            print("Could not find your home folder. Say where backups go with --backup-dir.", file=sys.stderr)
            return 2
    if args.command == "backups":
        return _run_backups(args.save, backup_dir)
    return _run_change(args.command, args.save, args.source, backup_dir, args.dry_run,
                       getattr(args, "allow_undo", False))


if __name__ == "__main__":
    sys.exit(main())
