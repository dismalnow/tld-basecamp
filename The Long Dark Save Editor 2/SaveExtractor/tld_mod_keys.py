"""List the keys stored by mods and compare them with a survival settings file."""

import sys

# Running this reader must leave the source folder alone, including Python's bytecode cache.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

import argparse
import json
import os
import re
import stat
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import DefaultDict, Dict, FrozenSet, Iterator, List, Optional, Sequence, Tuple

from tld_keys import KEY_CODES
from tld_save_codec import Number
from tld_save_edit import EditError
from tld_settings import Binding, controls_by_key, format_table, natural_order, read_key_bindings


# Unity's KeyCode names add five keyboard keys and four aliases to the game's own list. Its numbered
# mouse and joystick names are case-sensitive too. The pairing of mouse buttons follows the names of
# elements 3 through 7 in the game's mouse map. This pairing has not been tried in the game.
EXTRA_KEYS: FrozenSet[str] = frozenset(("Percent", "LeftCurlyBracket", "Pipe", "RightCurlyBracket", "Tilde"))
ALIASES: Dict[str, str] = {"LeftApple": "LeftCommand", "LeftMeta": "LeftCommand",
                           "RightApple": "RightCommand", "RightMeta": "RightCommand"}
MOUSE_KEYS: FrozenSet[str] = frozenset(f"Mouse{i}" for i in range(7))
MOUSE_BUTTONS: Dict[int, str] = {i + 3: f"Mouse{i}" for i in range(5)}
PAD_KEYS: FrozenSet[str] = frozenset(f"Joystick{pad}Button{button}" for pad in ("", *map(str, range(1, 9)))
                                     for button in range(20))
KEY_NAMES: FrozenSet[str] = (frozenset(KEY_CODES.values()) - {"None"} | EXTRA_KEYS | frozenset(ALIASES)
                             | MOUSE_KEYS | PAD_KEYS)
GAME_EXAMPLE = r"C:\Program Files (x86)\Steam\steamapps\common\TheLongDark"
HOTKEY_FILE = "tld_hotkeys.json"


@dataclass(frozen=True)
class Dll:
    name: str
    turned_off: bool

    @property
    def shown(self) -> str:
        return self.name + ", turned off" if self.turned_off else self.name


NO_DLL = Dll("none of this name", False)


@dataclass(frozen=True)
class ModKey:
    mod: str
    setting: str
    key: str
    dll: Dll


@dataclass
class ModListing:
    summary: str
    rows: List[ModKey]
    unread: List[str]


def _name_order(name: str) -> Tuple[Tuple[Tuple[int, str], ...], str, str]:
    # File names can also have leading zeros. Break ties consistently on case-sensitive file systems.
    unpadded = re.sub(r"(?<![0-9])0+(?=[0-9])", "", name)
    return natural_order(unpadded), name.casefold(), name


def _key_order(name: str) -> Tuple[int, Tuple[Tuple[int, str], ...]]:
    kind = 2 if name in PAD_KEYS else 1 if name in MOUSE_KEYS else 0
    return kind, natural_order(name)


def _letters_and_digits(name: str) -> str:
    return "".join(ch for ch in name if ch.isalnum()).casefold()


def _dll_names(files: Sequence[Path]) -> Dict[str, Dll]:
    found: Dict[str, Dll] = {}
    for path in files:  # already in natural name order
        match = re.fullmatch(r"(.*)\.dll(.*)", path.name, re.IGNORECASE | re.DOTALL)
        if match:
            name = _letters_and_digits(match[1])
            off = bool(match[2])
            if name not in found or (found[name].turned_off and not off):
                found[name] = Dll(path.name, off)
    return found


def _is_file(path: Path) -> bool:
    try:
        return stat.S_ISREG(path.stat().st_mode)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        # Try to read an inaccessible JSON file so its system error appears under Not read.
        return path.name.casefold().endswith(".json")


def _top_files(game: Path) -> List[Path]:
    mods = game / "Mods"
    guide = (f"Name the game's folder, the one that holds Mods, for example {GAME_EXAMPLE}. "
             "MelonLoader makes Mods when it is installed")
    try:
        if not game.exists():
            raise EditError(f"{game} is not there. {guide}")
        if not game.is_dir():
            raise EditError(f"{game} is a file. {guide}")
        if not mods.is_dir():
            if Path(os.path.abspath(game)).name.casefold() == "mods":
                raise EditError(f"{game} is the Mods folder itself. Name the folder above it, "
                                "the game's folder")
            raise EditError(f"{game} holds no Mods folder. {guide}")
        return sorted((p for p in mods.iterdir() if _is_file(p)), key=lambda p: _name_order(p.name))
    except OSError as error:
        raise EditError(f"could not list the Mods folder: {error}. Check that it can be read") from error


def _invalid_constant(text: str) -> None:
    raise ValueError(f"{text} is not a JSON value")


def _read_object(path: Path) -> Dict[str, object]:
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except OSError as error:
        raise ValueError(f"cannot be opened: {error.strerror or error}") from error
    except UnicodeDecodeError as error:
        raise ValueError("not UTF-8") from error
    try:
        document = json.loads(text, parse_int=Number, parse_float=Number, parse_constant=_invalid_constant)
    except (ValueError, RecursionError) as error:
        raise ValueError(f"not JSON: {error}") from error
    if not isinstance(document, dict):
        kinds = {list: "a list", str: "text", Number: "a number", bool: "true or false", type(None): "null"}
        raise ValueError(f"it holds {kinds[type(document)]}, not an object")
    return document


def _mod_keys(document: Dict[str, object]) -> Iterator[Tuple[str, str]]:
    pending = list(reversed(document.items()))
    while pending:
        path, value = pending.pop()
        if isinstance(value, str) and value in KEY_NAMES:
            yield path, value
        elif isinstance(value, dict):
            pending.extend((f"{path} > {k}", v) for k, v in reversed(value.items()))
        elif isinstance(value, list):
            pending.extend((f"{path}[{i}]", value[i]) for i in reversed(range(len(value))))


def _hotkeys(document: Dict[str, object], label: str, unread: List[str]) -> Iterator[Tuple[str, str]]:
    for key, items in document.items():
        if key not in KEY_NAMES:
            unread.append(f"{label}: the field {key} is not the name of a key")
        elif not isinstance(items, list) or not all(isinstance(item, str) for item in items):
            unread.append(f"{label}: the field {key} does not hold a list of item names")
        else:
            yield f"hotkey for {len(items)} item{'' if len(items) == 1 else 's'}", key


def read_mod_keys(game: Path) -> ModListing:
    """Read only top-level mod JSON and the HotkeyMod file. Match DLLs by their names alone."""
    files = _top_files(game)
    dlls = _dll_names(files)
    sources = [p for p in files if p.name.casefold().endswith(".json")]
    hotkeys = game / "UserData" / HOTKEY_FILE
    summary = f"Settings files: {len(sources)} in Mods"
    if _is_file(hotkeys):
        summary += f", and {HOTKEY_FILE} in UserData."
        sources.append(hotkeys)
    else:
        summary += f". UserData holds no {HOTKEY_FILE}."
    rows: List[ModKey] = []
    unread: List[str] = []
    for path in sources:
        label = f"{path.parent.name}\\{path.name}"
        try:
            document = _read_object(path)
        except ValueError as error:
            unread.append(f"{label}: {error}")
            continue
        mod = "HotkeyMod" if path == hotkeys else path.name[:-5]
        dll = dlls.get(_letters_and_digits(mod), NO_DLL)
        pairs = _hotkeys(document, label, unread) if path == hotkeys else _mod_keys(document)
        rows.extend(ModKey(mod, setting, key, dll) for setting, key in pairs)
    rows.sort(key=lambda row: _name_order(row.mod))
    return ModListing(summary, rows, unread)


def _game_overlaps(groups: Dict[str, List[str]], bindings: Sequence[Binding]) -> List[str]:
    controls: DefaultDict[str, List[str]] = defaultdict(list)
    for control, actions in controls_by_key(bindings):
        key = MOUSE_BUTTONS.get(control.code) if control.mouse else KEY_CODES.get(control.code)
        if key is not None and key in groups:
            controls[key].append(f"{control.name} for {actions}")
    matches = [f"{key}: {', '.join(uses)}; the game: " + "; ".join(controls[key])
               for key, uses in groups.items() if key in controls]
    if matches:
        return ["Also on a key or button of the game", *matches]
    return ["No key of a mod is on a key or button of the game."]


def _uncompared(keys: Sequence[str]) -> Iterator[str]:
    pads = sum(k in PAD_KEYS for k in keys)
    if pads == 1:
        yield ("1 key is a button of a game pad. A settings file holds no pad map, "
               "so it is not compared with the game.")
    elif pads:
        yield (f"{pads} keys are buttons of a game pad. A settings file holds no pad map, "
               "so they are not compared with the game.")
    extra = sum(k in ("Mouse5", "Mouse6") for k in keys)
    if extra == 1:
        yield ("1 key is a mouse button that the game's mouse map has no element for, "
               "so it is not compared with the game.")
    elif extra:
        yield (f"{extra} keys are mouse buttons that the game's mouse map has no element for, "
               "so they are not compared with the game.")


def _listing(mods: ModListing, game_keys: Optional[Tuple[List[Binding], List[str]]]) -> List[str]:
    lines = [mods.summary]
    if mods.rows:
        lines.extend(format_table(("Mod", "Setting", "Key", "DLL"),
                                  [(r.mod, r.setting, r.key, r.dll.shown) for r in mods.rows]))
    else:
        lines.append("No settings file of a mod holds a key.")
    counted: DefaultDict[str, List[str]] = defaultdict(list)
    off = 0
    for row in mods.rows:
        if row.dll.turned_off:
            off += 1
        else:
            counted[ALIASES.get(row.key, row.key)].append(f"{row.mod} {row.setting}")
    groups = {key: counted[key] for key in sorted(counted, key=_key_order)}
    shared = [f"{key}: {', '.join(uses)}" for key, uses in groups.items() if len(uses) > 1]
    lines.extend(["On more than one setting", *shared] if shared else ["No key is on more than one setting."])
    if game_keys is None:
        lines.append("Use --settings SETTINGS to compare the keys with a settings file of the game.")
    else:
        bindings, notes = game_keys
        lines.extend(_game_overlaps(groups, bindings))
        lines.extend(notes)
    if off == 1:
        lines.append("1 setting of a mod that is turned off is listed, and no check counts it.")
    elif off:
        lines.append(f"{off} settings of a mod that is turned off are listed, and no check counts them.")
    if game_keys is not None:
        lines.extend(_uncompared(list(groups)))
    if mods.unread:
        lines.extend(("Not read", *mods.unread, "The keys of what was not read are missing above."))
    lines.append("Keys that a mod sets in its own code are not shown. No settings file holds them.")
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    keys = commands.add_parser("keys", help="list the keys stored by mods")
    keys.add_argument("game", type=Path, metavar="GAME_FOLDER",
                      help="the game's folder, the one that holds Mods")
    keys.add_argument("--settings", type=Path, metavar="SETTINGS", help="compare with these survival settings")
    args = parser.parse_args(argv)
    try:
        mods = read_mod_keys(args.game)
        game_keys = None
        if args.settings is not None:
            try:
                data = args.settings.read_bytes()
            except OSError as error:
                print(f"Could not read {args.settings}: {error}", file=sys.stderr)
                return 2
            game_keys = read_key_bindings(data)
    except EditError as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1
    for line in _listing(mods, game_keys):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
